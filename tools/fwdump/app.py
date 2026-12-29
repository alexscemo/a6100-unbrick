"""A6100 read-only firmware dump: Windows GUI for the BootROM -> stage1 -> stage2 -> fetch flow.

    py -3.13 tools\\fwdump\\app.py [--dumps PATH] [--reference-map FILE]

Read-only by construction: the only commands ever sent after stage2 are getvar / oem partition /
fetch (see fbread.py). Stage1 injection and the stage2 load reuse the zv-e10-toolkit unchanged.
Needs: pyserial, pyusb, libusb-package (tools/fwdump/requirements.txt) and a WinUSB driver
bound to 18D1:4EE0 (the app can install it). Dumps go outside the git repo (they are Sony binaries).
"""
import argparse
import contextlib
import hashlib
import importlib
import importlib.metadata
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fbread  # noqa: E402
import session  # noqa: E402
import usbdriver  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
VENDOR = Path(__file__).resolve().parent / 'vendor' / 'zv-e10-toolkit' / 'fastboot'   # see vendor/.../VENDORED.md
DEFAULT_DUMPS = Path.home() / 'a6100-dumps'
REQUIREMENTS = Path(__file__).resolve().parent / 'requirements.txt'
USB_BINDABLE = ('winusb', 'libusbk')       # Windows driver services that libusb can open
PINNED = {'stage1.bin': '8573b5d1a1e18b0b71269d3f163f9fec56ecbbd9544693a5b73687968bab9f19',
          'stage2-flash.bin': '902ed1050f49c84e024f83045ccd512592da66d3c2f5b93578db6f38572fff56'}
STAGE2_SERIAL, STAGE2_VERSION = 'ZVE10-stage2', 'stage2-flash-20261026'
VID, PID = 0x18D1, 0x4EE0
PICO_VID = 0x2E8A
HEAD = 'nflasha_head'                      # first 64 KiB of the user area (the partition-table region)
BUTTONS = [('ready', 'Ready (battery OUT, plug seated, Pico in PC)'),
           ('battery_inserted', 'Battery inserted'), ('long_flash', 'Long flash seen'),
           ('error_code', 'Error code / nothing'), ('swap_done', 'Swap + replug done'),
           ('replugged', 'Replugged at camera end once'), ('driver_done', 'Driver installed (WinUSB)'),
           ('battery_pulled', 'Battery pulled'),
           ('next_session', 'Start next session'), ('done', 'Done')]


def missing_requirements(req_file, version=importlib.metadata.version):
    """Names from requirements.txt that are not installed in this interpreter (any version counts)."""
    missing = []
    for line in Path(req_file).read_text().splitlines():
        name = re.split('[=<>!~; ]', line.strip(), maxsplit=1)[0]
        if name and not name.startswith('#'):
            try:
                version(name)
            except importlib.metadata.PackageNotFoundError:
                missing.append(name)
    return missing


def driver_state(run=subprocess.run):
    """(present, service): does Windows see 18D1:4EE0 right now, and which driver service owns it?"""
    ps = ("Get-CimInstance Win32_PnPEntity | Where-Object { $_.PNPDeviceID -like 'USB\\VID_18D1&PID_4EE0*' } "
          "| ForEach-Object { 'PRESENT:' + $_.Service }")
    try:
        out = run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False, None
    for line in out.splitlines():
        if line.startswith('PRESENT:'):
            return True, line[len('PRESENT:'):].strip() or None
    return False, None


def driver_problem(present, service):
    """The message to show when Windows sees the camera but libusb cannot use its driver, else None."""
    if not present or (service or '').lower() in USB_BINDABLE:
        return None
    return (f'Windows sees 18D1:4EE0 but its driver is {service or "none"}, not WinUSB, so the app cannot talk to it. '
            'The "Install USB driver" button fixes this.')


def num(name):
    return int(name[len('nflasha'):] or 0) if name[7:].isdigit() else 0


class Abort(Exception):
    pass


class Runner(threading.Thread):
    def __init__(self, ui_q, args, opts):
        super().__init__(daemon=True)
        self.q, self.args, self.opts = ui_q, args, opts
        self.clicks = queue.Queue()
        self.stop_ev = threading.Event()
        self.inject_stop = threading.Event()
        self.t0 = None
        self.audit = []
        self.logfile, self.pending = None, []       # app.log opens once the dump folder exists

    # ---- UI plumbing -------------------------------------------------------------
    def to_file(self, line):
        """Keep everything the operator saw in <dump dir>/app.log (the window is gone after a failure)."""
        line = f'{datetime.now():%H:%M:%S} {line}\n'
        if self.logfile is None:
            self.pending.append(line)
        else:
            self.logfile.write(line)
            self.logfile.flush()

    def open_logfile(self, path):
        self.logfile = open(path, 'a', encoding='utf-8')
        for line in self.pending:
            self.logfile.write(line)
        self.logfile.flush()
        self.pending = []

    def log(self, text):
        self.q.put(('log', text))
        self.to_file(text)

    def state(self, name):
        self.q.put(('state', name))
        self.to_file(f'[state] {name}')

    def banner(self, text):
        self.q.put(('banner', text))
        self.to_file(f'[banner] {text}')

    def wait(self, buttons, timeout=None):
        """Enable `buttons`, block until one is clicked (returns its name) or the timeout passes."""
        while not self.clicks.empty():
            self.clicks.get_nowait()
        self.q.put(('enable', list(buttons)))
        end = None if timeout is None else time.monotonic() + timeout
        while not self.stop_ev.is_set():
            try:
                got = self.clicks.get(timeout=0.2)
            except queue.Empty:
                if end is not None and time.monotonic() > end:
                    break
                continue
            if got in buttons:
                self.q.put(('enable', []))
                return got
        self.q.put(('enable', []))
        if self.stop_ev.is_set():
            raise Abort('stopped by operator. Pull the battery if it is in (nothing was written).')
        return None                                  # timeout

    # ---- main flow ---------------------------------------------------------------
    def run(self):
        try:
            self.campaign()
        except Abort as e:
            self.banner(f'STOPPED: {e}')
            self.log(f'ABORT: {e}')
        except Exception as e:                      # surface everything, never die silently
            self.banner(f'ERROR: {e!r}. Pull the battery now (nothing was written).')
            self.log(f'ERROR: {e!r}')
        if self.logfile:
            self.logfile.close()
        self.q.put(('finished',))

    def campaign(self):
        self.state('PREFLIGHT')
        self.preflight()
        if self.args.resume:
            self.dump_dir = session.guard_dump_dir(self.args.resume, REPO)
            if not (self.dump_dir / 'manifest.json').exists():
                raise Abort(f'--resume: no manifest.json in {self.dump_dir}')
        else:
            self.dump_dir = session.guard_dump_dir(Path(self.args.dumps) / datetime.now().strftime('%Y%m%d-%H%M%S'), REPO)
            self.dump_dir.mkdir(parents=True)
        self.manifest = session.Manifest(self.dump_dir / 'manifest.json')
        self.open_logfile(self.dump_dir / 'app.log')
        self.log(f'dump dir: {self.dump_dir}' + (' (resumed)' if self.args.resume else ''))
        self.ref_map = self.load_reference()
        # A resumed run stays in the saved epoch so its reads pair with the earlier ones. Tick "booted normally"
        # at the setup prompt if the camera was powered on normally since (a wrong pairing only shows as FLAKY).
        self.epoch = self.manifest.data.get('epoch', 1)
        self.session_no = self.manifest.last_session()
        while not self.stop_ev.is_set():
            self.session_no += 1
            self.one_session()
            self.end_prompt()
            names = self.fetch_names()
            if all(self.manifest.settled(n) for n in names):
                self.state('DONE')
                bad = [n for n in names if self.manifest.status(n) == 'UNSTABLE']
                self.banner('ALL PARTITIONS VERIFIED. Power the camera on normally and check MENU + a photo.' if not bad
                            else f'Finished, but UNSTABLE (3 different reads): {", ".join(bad)}')
                return
            if self.wait(['next_session', 'done']) != 'next_session':
                return

    def preflight(self):
        problems = []
        for fname, prefix in PINNED.items():
            p = VENDOR / 'prebuilt' / fname
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != prefix:
                problems.append(f'{fname}: missing or SHA256 != {prefix[:8]}...')
        for mod in ('serial', 'usb.core'):
            try:
                __import__(mod)
            except ImportError:
                problems.append(f'python module {mod} missing (pip install -r tools/fwdump/requirements.txt)')
        ref = self.args.reference_map
        if ref and not (Path(ref).is_file() and fbread.parse_map(Path(ref).read_text())):
            problems.append(f'reference map missing or empty: {ref}')
        if shutil.disk_usage(session.nearest_existing(self.args.dumps)).free < 4 * 2**30:
            problems.append('less than 4 GB free')
        env = self.child_env()
        ok = env and subprocess.run([sys.executable, '-c', 'import sys, usb.backend.libusb1 as b; sys.exit(not b.get_backend())'],
                                    env=env).returncode == 0
        if not ok:
            problems.append('libusb not found for bootstrap.py (pip install libusb-package)')
        hits = session.check_sources(Path(__file__).resolve().parent.glob('*.py'))
        if hits:
            problems.append(f'write-capable tokens in app sources: {hits}')
        if problems:
            raise Abort('preflight failed: ' + '; '.join(problems))
        self.log('preflight OK (pinned stage images, modules, disk, read-only source check)')

    def one_session(self):
        fb = VENDOR
        sdir = self.dump_dir / 'sessions' / f's{self.session_no:02d}'
        sdir.mkdir(parents=True, exist_ok=True)      # a killed run may have left the folder
        self.audit, reason = [], 'abort'
        try:
            self.state('SETUP')
            self.banner('Battery OUT, Multi plug seated, Pico in the PC. Tick the box if the camera booted normally since the last session.')
            self.wait(['ready'])
            if self.session_no > 1 and self.opts['booted']:      # Linux ran in between: reads can no longer pair
                self.epoch += 1
                self.opts['booted'] = False
                self.q.put(('uncheck',))
            self.q.put(('t0', None))
            self.inject(fb, sdir)
            self.state('SWAP')
            self.banner('Within ~30 s of the long flash, do this. Multi plug STRAIGHT out (no rocking), micro-USB cable into the camera, '
                        'wait ~3 s, cable OUT, wait 2 s, cable back IN. Battery stays in. Then press the button and keep hands off.')
            self.wait(['swap_done'])
            self.swap_t = time.monotonic()
            link = self.fastboot_up(fb, sdir)
            try:
                reason = self.read_phase(link)
            finally:
                link.link.close()
        finally:
            self.write_outputs(reason)          # also after an Abort: keeps the manifest, sums and snippet current

    def inject(self, fb, sdir):
        import serial.tools.list_ports
        ports = [p.device for p in serial.tools.list_ports.comports() if p.vid == PICO_VID]
        if not ports:
            raise Abort('Pico not found (USB 2E8A). Plug it into the PC.')
        sys.path.insert(0, str(fb / 'pico'))
        import inject_payload
        import pico_link
        stop = self.inject_stop
        stop.clear()

        class StoppableLink(pico_link.Link):
            def exchange(self, command, data=b''):
                if command == 4 and stop.is_set():          # only the record sends are interrupted
                    raise InterruptedError('stopped by operator')
                return super().exchange(command, data)

        inject_payload.Link = StoppableLink
        payload = (fb / 'prebuilt' / 'stage1.bin').read_bytes()
        started, outcome = threading.Event(), {}

        class LogWriter:
            def write(w, text):
                if text.strip():
                    self.log('inject: ' + text.strip())
                if 'group' in text:
                    started.set()
                return len(text)

            def flush(w):
                pass

        def work():
            try:
                with contextlib.redirect_stdout(LogWriter()):
                    inject_payload.run(ports[0], payload, 'stage1.bin', duration=75, record_gap=0.002, reset=False)
            except InterruptedError:
                pass
            except Exception as e:
                outcome['err'] = repr(e)

        self.state('INJECT')
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        while not started.wait(0.2):
            if not thread.is_alive():
                raise Abort(f'inject did not start: {outcome.get("err")}')
        self.banner('INSERT THE BATTERY NOW, then press "Battery inserted" and watch the LED.')
        got = self.wait(['battery_inserted', 'error_code'], timeout=60)
        if got != 'battery_inserted':
            stop.set()
            thread.join(5)
            raise Abort('no battery press. ' + ('Carrier stopped: pull the battery if it is in, then the plug and the Pico.'
                        if not thread.is_alive() else 'INJECT STILL RUNNING: pull the battery NOW, then the plug, then the Pico.'))
        if not thread.is_alive():
            raise Abort('the waveform ended (75 s) before the battery press: pull the battery and start again')
        self.t0 = time.monotonic()
        self.q.put(('t0', self.t0))
        self.banner('One long flash = success. Press "Long flash seen". 1 long + 2/3/4 short or 13 short = a code. '
                    'Nothing within 20 s: the app stops the inject.')
        got = self.wait(['long_flash', 'error_code'], timeout=20)
        stop.set()
        thread.join(10)
        if thread.is_alive() or 'err' in outcome:
            raise Abort(f'INJECT FAILED ({outcome.get("err", "did not stop")}): the carrier may still be on. Pull the battery NOW, '
                        'then the plug, then unplug the Pico.')
        if got != 'long_flash':
            raise Abort('no long flash seen (or stopped). Carrier is off: pull the battery, note the LED pattern, do not continue')
        self.log('inject stopped, long flash confirmed')

    def fastboot_up(self, fb, sdir):
        import usb.core
        self.state('WAIT_FASTBOOT')
        backend = None
        try:
            import libusb_package
            backend = libusb_package.get_libusb1_backend()
        except ImportError:
            pass
        find = lambda: usb.core.find(idVendor=VID, idProduct=PID, backend=backend)  # noqa: E731
        deadline, hinted, last_check = time.monotonic() + 120, False, 0.0
        while find() is None:
            now = time.monotonic()
            if now > deadline or self.stop_ev.is_set():
                raise Abort('fastboot device 18d1:4ee0 never appeared (or stopped). The long flash was seen, so check the '
                            'USB driver and the cable before pulling the battery; the stage1 clock is ~240 s from T0.')
            if now - self.swap_t > 4 and now - last_check >= 3:      # keep asking Windows: the device may arrive late
                last_check = now
                problem = driver_problem(*driver_state())
                if problem:                          # libusb can never open this device: wait for a driver, do not time out
                    self.pause_for_driver(problem)
                    deadline = time.monotonic() + 60
                    continue
            if not hinted and now - self.swap_t > 12:
                hinted = True
                self.q.put(('enable', ['replugged']))
                self.log('still nothing: re-plug the cable at the camera end once, then press "Replugged"')
            time.sleep(0.5)
        self.state('STAGE2')
        self.log('loading stage2 via bootstrap.py (checks stage1 first, fails closed)')
        cmd = [sys.executable, str(fb / 'host' / 'bootstrap.py'), '--file', str(fb / 'prebuilt' / 'stage2-flash.bin'),
               '--seconds', '20', '--log', str(sdir / 'bootstrap.log')]
        proc = subprocess.Popen(cmd, cwd=fb, env=self.child_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            self.log('bootstrap: ' + line.rstrip())
        if proc.wait() != 0:
            raise Abort('bootstrap.py failed (see log). Nothing was written to the camera.')
        for _ in range(40):                                 # stage2 may re-enumerate
            if find() is not None:
                break
            time.sleep(0.5)
        dev = find()
        if dev is None:
            raise Abort('stage2 device did not come back')
        link = fbread.ReadOnlyLink(fbread.UsbLink(dev))
        ident = (link.getvar('serialno'), link.getvar('version-bootloader'))
        if ident != (STAGE2_SERIAL, STAGE2_VERSION):
            link.link.close()
            raise Abort(f'stage2 identity check failed: {ident}')
        self.log(f'stage2 identity OK: {ident}')
        # This stage2 build is write-capable (there is no read-only build); the host allowlist is the only barrier.
        self.log(f'stage2 read-only flag: {link.getvar("read-only")!r}')
        return link

    def pause_for_driver(self, problem):
        """Stage1 stays alive while the operator installs WinUSB, but only until its ~240 s clock runs out."""
        left = 235 - (time.monotonic() - self.t0)
        if left <= 20:
            raise Abort(problem + ' The stage1 clock has run out. Pull the battery now (nothing was written), '
                        'install the driver, then start again.')
        self.banner(problem + f' Press "Install USB driver" (one UAC prompt), replug the cable at the camera end, then press "Driver installed". '
                    f'About {left:.0f} s of stage1 time are left.')
        if self.wait(['driver_done'], timeout=left - 15) is None:
            raise Abort('Timed out waiting for the driver. Pull the battery now (nothing was written).')
        self.log('driver step confirmed by the operator, checking again')

    @staticmethod
    def child_env():
        """Environment for bootstrap.py: the libusb DLL shipped by libusb-package on PATH, or None if not found."""
        try:
            import libusb_package
            return dict(os.environ, PATH=str(Path(libusb_package.get_library_path()).parent) + os.pathsep + os.environ['PATH'])
        except Exception:
            return None

    def load_reference(self):
        """Expected partition map: --reference-map, else the resumed dump's own map, else None (first session)."""
        own = self.dump_dir / 'partitions.txt'
        src = self.args.reference_map or (own if self.args.resume and own.exists() else None)
        return (fbread.parse_map(Path(src).read_text()) or None) if src else None

    def fetch_names(self):
        names = [HEAD] + sorted((n for n in (self.ref_map or {}) if n not in ('nflasha', 'nflashaB0', 'nflashaB1')), key=num)
        return names + (['nflashaB0', 'nflashaB1'] if self.opts['boot'] else [])

    def read_phase(self, link):
        import usb.core
        self.state('MAP')
        text, parts = link.oem_partition()
        if len(parts) < 3 or 'nflasha' not in parts:
            raise Abort('stage2 returned no usable partition map')
        first = self.ref_map is None
        if first:                                    # nothing to compare with yet: later sessions must match this one
            self.ref_map = parts
        diffs = session.same_map(parts, self.ref_map)
        if diffs or not session.contiguous(parts):
            raise Abort(f'partition map differs from the reference or is not contiguous: {diffs}')
        (self.dump_dir / 'partitions.txt').write_text(text + '\n')
        for n, (_, size, _) in parts.items():
            if int(link.getvar(f'partition-size:{n}'), 0) != size:
                raise Abort(f'partition-size:{n} disagrees with oem partition')
        self.log(f'partition map OK ({len(parts)} entries, contiguous, sizes agree, '
                 + ('first session: saved as the reference)' if first else 'matches the reference)'))
        self.state('FETCH')
        self.banner('Reading. Pulling the battery is safe at any time: nothing is written.')
        self.q.put(('rows', [(n, (0x10000 if n == HEAD else parts[n][1])) for n in self.fetch_names()]))
        rate, reason, kept_alive = 7.2e6, 'complete', False
        probe = self.opts['probe'] and self.session_no == 1
        try:
            for name, pass_no in self.manifest.next_work(self.fetch_names(), self.epoch):
                real = 'nflasha' if name == HEAD else name
                size = 0x10000 if name == HEAD else parts[name][1]
                elapsed = time.monotonic() - self.t0
                if not probe and not session.fits(elapsed, size, rate):
                    reason = 'budget'
                    self.log(f'{name} pass {pass_no} does not fit the remaining window; ending this session')
                    break
                if elapsed > 300 and probe and not kept_alive:
                    kept_alive = True
                    self.log('KEEPALIVE: session survived past 300 s')
                rate = self.fetch_one(link, name, real, size, pass_no) or rate
                if self.stop_ev.is_set():
                    reason = 'abort'
                    break
        except usb.core.USBError as e:
            self.epoch += 1
            raise Abort(f'USB link lost ({e}); reads from this epoch can no longer pair. Pull the battery and re-inject.')
        except fbread.SlowBus as e:
            reason = 'slow_bus'
            if 'nflashaB' in str(e):
                raise Abort(f'{e}. Boot-area reads re-initialise the card after every chunk and are slower than this limit. '
                            'Pull the battery, untick boot areas and stop here.')
            raise Abort(f'{e}. Fast mode did not take; end the session and re-inject.')
        finally:
            self.audit.append(link.audit_summary())
        return reason

    def fetch_one(self, link, name, real, size, pass_no):
        base = self.dump_dir / name
        tag = f'{name}.s{self.session_no}p{pass_no}'
        part = base.with_name(f'{tag}.part')
        h, t = session.Hashes(), time.monotonic()
        done = [0]

        def sink(chunk):
            f.write(chunk)
            h.update(chunk)
            done[0] += len(chunk)
            self.q.put(('progress', name, pass_no, done[0] / size))
            elapsed = time.monotonic() - t
            self.q.put(('rate', done[0] / elapsed if elapsed else 0))

        try:
            with open(part, 'wb') as f:
                link.fetch(real, 0, size, sink, stop=self.stop_ev.is_set)
        except fbread.Stopped:
            return None
        except fbread.FetchError as e:
            if isinstance(e, fbread.SlowBus):
                raise
            self.manifest.data['partitions'].setdefault(name, {'passes': []})['error'] = str(e)
            self.manifest.save()
            # A failed fetch can leave the card on a boot area; later reads would be mislabelled.
            raise Abort(f'fetch of {name} failed ({e}). Pull the battery and re-inject; do not continue this session.')
        sec = max(time.monotonic() - t, 1e-3)       # coarse timers (Python < 3.13) can report 0 for a 64 KiB read
        os.replace(part, base.with_name(f'{tag}.img'))
        self.manifest.add_pass(name, self.session_no, self.epoch, h.size, h.sha.hexdigest(), h.md5.hexdigest(), sec)
        status = self.manifest.status(name)
        self.q.put(('status', name, status))
        self.log(f'{name} pass {pass_no}: {h.size} B in {sec:.1f} s ({h.size / sec / 1e6:.1f} MB/s) sha256 {h.sha.hexdigest()[:16]} {status}')
        if real.startswith('nflashaB'):
            self.check_user_area(link)
        if status == 'VERIFIED':
            final = base.with_name(f'{name}.img')
            os.replace(base.with_name(f'{tag}.img'), final)
            for other in base.parent.glob(f'{name}.s*p*.img'):
                other.unlink()
            os.chmod(final, 0o444)
        return h.size / sec

    def check_user_area(self, link):
        """After a boot-area read, re-read the first 64 KiB of the user area and compare it with the verified
        head. A mismatch means stage2 is still on the boot area, so later reads would be mislabelled."""
        known = self.manifest.passes(HEAD)
        if not known:
            raise Abort('boot-area read before the head was read: no reference to check against. Pull the battery.')
        try:
            head = link.fetch_chunk('nflasha', 0, 0x10000)
        except fbread.FetchError as e:               # e.g. "emmc": the card could not be re-initialised
            raise Abort(f'could not re-read the user-area head after a boot-area read ({e}). '
                        'Pull the battery and re-inject; untick boot areas.')
        if hashlib.sha256(head).hexdigest() != known[-1]['sha256']:
            raise Abort('user-area head changed after a boot-area read: the card may still be on the boot area. '
                        'Pull the battery and re-inject.')

    def write_outputs(self, reason):
        self.manifest.data['epoch'] = self.epoch
        self.manifest.data['sessions'].append({'session': self.session_no, 'epoch': self.epoch, 'reason': reason,
                                               'audit': self.audit[-1] if self.audit else ''})
        self.manifest.save()
        files = {n: f'{n}.img' for n in self.fetch_names()}
        self.manifest.write_sums(self.dump_dir, files)
        lines = [f'### Dump session {self.session_no} ({datetime.now():%Y-%m-%d %H:%M}), end: {reason}',
                 f'- commands sent after stage2: {self.audit[-1] if self.audit else "n/a"}; nothing else.',
                 '- partitions: ' + ', '.join(f'{n} {self.manifest.status(n)}' for n in files)]
        (self.dump_dir / 'session-notes.md').write_text('\n'.join(lines) + '\n')
        self.log('manifest, SHA256SUMS, MD5SUMS and session-notes.md written')

    def end_prompt(self):
        self.state('SESSION_END')
        self.banner('Pull the battery now (safe). Session notes are in the dump folder.')
        self.wait(['battery_pulled'])
        if self.t0 and time.monotonic() - self.t0 > 235:    # stage1 resets ~240 s: Linux may have booted
            self.epoch += 1
            self.log('battery pulled after 235 s: treating the camera as booted, new epoch')


class App:
    def __init__(self, root, args, startup_check=True):
        self.root, self.args = root, args
        self.q, self.runner, self.t0, self.bars, self.btns = queue.Queue(), None, None, {}, {}
        root.title('A6100 read-only firmware dump')
        root.geometry('1100x700')
        self.opts = {'booted': tk.BooleanVar(), 'boot': tk.BooleanVar(), 'probe': tk.BooleanVar()}
        left = ttk.Frame(root, padding=8)
        left.pack(side='left', fill='y')
        ttk.Label(left, text='READ-ONLY', foreground='green', font=('Segoe UI', 11, 'bold')).pack(anchor='w')
        self.state = ttk.Label(left, text='idle', font=('Segoe UI', 10, 'bold'))
        self.state.pack(anchor='w', pady=4)
        self.banner = tk.Label(left, text='Press Start.', wraplength=260, justify='left', bg='#fff3c4', padx=6, pady=6)
        self.banner.pack(fill='x', pady=6)
        self.install_btn = ttk.Button(left, text='Install requirements (pip)', command=self.install_requirements)
        self.install_btn.pack(fill='x', pady=(0, 4))
        self.driver_btn = ttk.Button(left, text='Install USB driver (WinUSB, one-time)', command=self.install_usb_driver)
        self.driver_btn.pack(fill='x', pady=(0, 4))
        ttk.Button(left, text='Start campaign', command=self.start).pack(fill='x')
        for key, label in BUTTONS:
            b = ttk.Button(left, text=label, state='disabled', command=lambda k=key: self.click(k))
            b.pack(fill='x', pady=1)
            self.btns[key] = b
        ttk.Button(left, text='STOP (safe: nothing is written)', command=self.stop).pack(fill='x', pady=8)
        for key, label in (('booted', 'Camera booted normally since last session'),
                           ('probe', 'Keepalive probe in session 1 (no time budget)'),
                           ('boot', 'Include boot areas B0/B1 (needs safety review first)')):
            ttk.Checkbutton(left, text=label, variable=self.opts[key], command=lambda k=key: self.set_opt(k)).pack(anchor='w')
        right = ttk.Frame(root, padding=8)
        right.pack(side='left', fill='both', expand=True)
        self.clock = ttk.Label(right, text='T0: -')
        self.clock.pack(anchor='w')
        self.budget = ttk.Progressbar(right, maximum=session.BUDGET_S)
        self.budget.pack(fill='x')
        self.grid = ttk.Frame(right)
        self.grid.pack(fill='x', pady=6)
        self.log = tk.Text(right, height=18, state='disabled', font=('Consolas', 9))
        self.log.pack(fill='both', expand=True)
        self.rate = ttk.Label(right, text='')
        self.rate.pack(anchor='w')
        root.after(50, self.pump)
        if startup_check:
            root.after(300, self.startup_checks)

    def start(self):
        if self.runner and self.runner.is_alive():
            return
        self.runner = Runner(self.q, self.args, {k: v.get() for k, v in self.opts.items()})
        self.runner.start()

    def set_opt(self, key):
        if self.runner:
            self.runner.opts[key] = self.opts[key].get()

    def click(self, key):
        if self.runner:
            self.runner.clicks.put(key)

    def run_tool(self, btn, label, cmd, ok_msg):
        """Run `cmd` off the UI thread, stream its output into the log, report in the banner, re-enable `btn`."""
        btn.config(state='disabled')
        self.q.put(('log', f'{label}: {" ".join(cmd)}'))

        def work():
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in proc.stdout:
                    self.q.put(('log', f'{label}: ' + line.rstrip()))
                rc = proc.wait()
            except OSError as e:
                rc = -1
                self.q.put(('log', f'{label} could not start: {e}'))
            importlib.invalidate_caches()           # make newly installed packages importable without a restart
            self.q.put(('banner', ok_msg if rc == 0 else f'{label} failed (exit {rc}); see the log.'))
            self.q.put(('enable_btn', btn))

        threading.Thread(target=work, daemon=True).start()

    def startup_checks(self):
        self.check_requirements()
        self.check_driver()

    def check_driver(self):
        """On start: offer the one-time WinUSB driver install when our package is not in the driver store."""
        if usbdriver.is_staged():
            return
        if messagebox.askyesno('USB driver', 'The USB driver for the camera (18D1:4EE0) is not installed. Windows has none '
                               'for it, so the app could not talk to the camera.\n\nInstall it now? Windows will ask for '
                               'administrator rights once.'):
            self.install_usb_driver()
        else:
            self.on_banner('USB driver not installed. Press "Install USB driver" before the first session.')

    def install_usb_driver(self):
        """One-time: stage a self-signed WinUSB package for 18D1:4EE0 (see usbdriver.py). UAC prompt, output in the log."""
        self.run_tool(self.driver_btn, 'driver', [sys.executable, str(Path(usbdriver.__file__)), 'install-elevated'],
                      'USB driver installed (one-time). If the camera is plugged in, replug the cable once.')

    def check_requirements(self):
        """On start: nothing to do when everything is installed, otherwise offer to install what is missing."""
        missing = missing_requirements(REQUIREMENTS)
        if not missing:
            return
        if messagebox.askyesno('Missing requirements', f'Not installed: {", ".join(missing)}.\n\nInstall them now with pip?'):
            self.install_requirements()
        else:
            self.on_banner(f'Missing: {", ".join(missing)}. Press "Install requirements (pip)" before starting.')

    def install_requirements(self):
        """pip install -r requirements.txt into the interpreter running this app."""
        self.run_tool(self.install_btn, 'pip', [sys.executable, '-m', 'pip', 'install', '-r', str(REQUIREMENTS)],
                      'Requirements installed. The USB driver is checked automatically at the swap step.')

    def on_enable_btn(self, btn):
        btn.config(state='normal')

    def stop(self):
        if self.runner:
            self.runner.stop_ev.set()
            self.runner.inject_stop.set()

    def pump(self):
        self.root.after(50, self.pump)           # re-arm first: a failing handler must not freeze the window
        try:
            while True:
                kind, *a = self.q.get_nowait()
                try:
                    getattr(self, 'on_' + kind)(*a)
                except Exception as e:
                    self.on_log(f'UI handler {kind!r} failed: {e!r}')
        except queue.Empty:
            pass
        if self.t0:
            e = time.monotonic() - self.t0
            self.clock.config(text=f'T0 + {e:5.0f} s   (stage1 reset clock ~240 s, planner budget {session.BUDGET_S} s)')
            self.budget['value'] = min(e, session.BUDGET_S)

    def on_log(self, text):
        self.log.config(state='normal')
        self.log.insert('end', f'[{datetime.now():%H:%M:%S}] {text}\n')
        self.log.see('end')
        self.log.config(state='disabled')

    def on_state(self, name):
        self.state.config(text=name)

    def on_banner(self, text):
        self.banner.config(text=text)

    def on_enable(self, names):
        for k, b in self.btns.items():
            b.config(state='normal' if k in names else 'disabled')

    def on_t0(self, t):
        self.t0 = t

    def on_uncheck(self):
        self.opts['booted'].set(False)

    def on_rate(self, r):
        self.rate.config(text=f'{r / 1e6:.1f} MB/s')

    def on_rows(self, rows):
        for w in self.grid.winfo_children():
            w.destroy()
        self.bars = {}
        for i, (name, size) in enumerate(rows):
            ttk.Label(self.grid, text=f'{name}  {size / 2**20:.2f} MiB', width=28).grid(row=i, column=0, sticky='w')
            bars = [ttk.Progressbar(self.grid, maximum=1, length=150) for _ in (1, 2, 3)]
            for j, b in enumerate(bars):
                b.grid(row=i, column=1 + j, padx=2)
            st = ttk.Label(self.grid, text='PENDING', width=10)
            st.grid(row=i, column=4)
            self.bars[name] = (bars, st)

    def on_progress(self, name, pass_no, frac):
        if name in self.bars:
            self.bars[name][0][pass_no - 1]['value'] = frac

    def on_status(self, name, status):
        if name in self.bars:
            self.bars[name][1].config(text=status)

    def on_finished(self):
        self.on_enable([])
        self.t0 = None                               # the session is over: stop the T0 clock and its bar
        self.clock.config(text='T0: stopped')
        self.budget['value'] = 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dumps', default=str(DEFAULT_DUMPS))
    ap.add_argument('--resume', metavar='DUMP_DIR', help='continue a campaign from its manifest.json')
    ap.add_argument('--reference-map', metavar='FILE', help='partitions.txt from an earlier dump of THIS camera')
    args = ap.parse_args()
    root = tk.Tk()
    App(root, args)
    root.mainloop()


if __name__ == '__main__':
    main()
