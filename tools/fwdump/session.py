"""Pure session logic for the dump app: map check, budget planner, pairing, manifest, guards."""
import hashlib
import json
import os
from pathlib import Path

BUDGET_S = 215        # stage1 resets ~4 min after the battery goes in; leave margin
MARGIN = 1.25
FORBIDDEN = tuple(a + b for a, b in (            # split so this list does not match itself
    ('fl', 'ash:'), ('er', 'ase'), ('down', 'load:'), ('oem ', 'call'), ('oem ', 'load'), ('re', 'boot')))


def check_sources(paths):
    """Return [(path, token)] for every write-capable token found in the app's own sources."""
    hits = []
    for p in paths:
        text = Path(p).read_text(encoding='utf-8')
        hits += [(str(p), t) for t in FORBIDDEN if t in text]
    return hits


def guard_dump_dir(dump_dir, repo_root):
    """Dumps are Sony binaries: refuse any directory inside the git repo ."""
    d, r = Path(dump_dir).resolve(), Path(repo_root).resolve()
    if d == r or r in d.parents:
        raise ValueError(f'dump dir {d} is inside the repo {r}')
    return d


def nearest_existing(path):
    """The path itself or its closest existing parent (for disk-space checks of a folder not yet created)."""
    p = Path(path).resolve()
    while not p.exists():
        p = p.parent
    return p


def same_map(a, b):
    """Return a list of differences between two {name: (start, size, dev)} maps (empty = equal)."""
    diffs = [f'{n}: missing' for n in b.keys() - a.keys()] + [f'{n}: unexpected' for n in a.keys() - b.keys()]
    diffs += [f'{n}: {a[n]} != {b[n]}' for n in a.keys() & b.keys() if a[n] != b[n]]
    return sorted(diffs)


def contiguous(parts):
    """User-area partitions (dev 0, not the whole-disk node) must tile with no gap or overlap."""
    user = sorted((v[0], v[1], n) for n, v in parts.items() if v[2] == 0 and n != 'nflasha')
    return all(user[i][0] + user[i][1] == user[i + 1][0] for i in range(len(user) - 1))


def fits(elapsed, size, rate, budget=BUDGET_S, margin=MARGIN):
    """Can `size` bytes be read at `rate` B/s without crossing the session budget?"""
    return elapsed + size / rate * margin <= budget


class Hashes:
    def __init__(self):
        self.sha, self.md5, self.size = hashlib.sha256(), hashlib.md5(), 0

    def update(self, data):
        self.sha.update(data)
        self.md5.update(data)
        self.size += len(data)


class Manifest:
    """manifest.json: per-partition passes. Two passes count as a pair only inside one epoch
    (the camera has not booted Linux in between)."""

    def __init__(self, path):
        self.path = Path(path)
        self.data = {'partitions': {}, 'sessions': []}
        if self.path.exists():
            self.data = json.loads(self.path.read_text())
            self.data.setdefault('partitions', {})      # a foreign JSON file must not crash later
            self.data.setdefault('sessions', [])

    def save(self):
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.data, indent=2) + '\n')
        os.replace(tmp, self.path)

    def passes(self, name):
        return self.data['partitions'].setdefault(name, {'passes': []})['passes']

    def add_pass(self, name, session, epoch, size, sha256, md5, seconds):
        self.data['epoch'] = epoch                      # persisted with every pass, so a killed run still resumes right
        self.passes(name).append({'session': session, 'epoch': epoch, 'size': size,
                                  'sha256': sha256, 'md5': md5, 'seconds': round(seconds, 2)})
        self.save()

    def status(self, name):
        """VERIFIED: two equal reads in one epoch. FLAKY: two reads disagree (a third is scheduled).
        UNSTABLE: three reads in one epoch, no two equal (give up, report it)."""
        by_epoch = {}
        for p in self.passes(name):
            by_epoch.setdefault(p['epoch'], []).append(p['sha256'])
        state = 'PENDING'
        for hashes in by_epoch.values():
            if len(hashes) > len(set(hashes)):
                return 'VERIFIED'
            if len(hashes) >= 3:
                state = 'UNSTABLE'
            elif len(hashes) == 2 and state == 'PENDING':
                state = 'FLAKY'
        return state

    def settled(self, name):
        return self.status(name) in ('VERIFIED', 'UNSTABLE')

    def last_session(self):
        seen = [s['session'] for s in self.data['sessions']]
        seen += [p['session'] for v in self.data['partitions'].values() for p in v['passes']]
        return max(seen, default=0)

    def next_work(self, names, epoch):
        """(name, pass_no) still needed in this epoch: first passes, then second, then a third for FLAKY ones."""
        have = {n: sum(1 for p in self.passes(n) if p['epoch'] == epoch) for n in names}
        todo = [(n, 1) for n in names if have[n] == 0 and self.status(n) != 'VERIFIED']
        work = todo + [(n, 2) for n in names if have[n] == 1 and self.status(n) != 'VERIFIED']
        work += [(n, 3) for n in names if have[n] == 2 and self.status(n) == 'FLAKY']
        # Boot-area reads go last: after one, the card may stay on that area (stage2 fb.c leave_boot_area).
        return sorted(work, key=lambda w: w[0].startswith('nflashaB'))

    def write_sums(self, out_dir, files):
        """Write SHA256SUMS/MD5SUMS (`sha256sum -c` compatible) for verified partitions."""
        sha, md5 = [], []
        for name, fname in files.items():
            if self.status(name) == 'VERIFIED':
                p = self.passes(name)[-1]
                sha.append(f"{p['sha256']} *{fname}")
                md5.append(f"{p['md5']} *{fname}")
        Path(out_dir, 'SHA256SUMS').write_text('\n'.join(sha) + '\n')
        Path(out_dir, 'MD5SUMS').write_text('\n'.join(md5) + '\n')
