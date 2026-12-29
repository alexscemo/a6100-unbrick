"""Check that a rebuilt /usr image puts the restored file in its ORIGINAL blocks. Read-only.

The warm-boot snapshot (nflasha5) maps the file by block number, so a content-correct file in
other blocks still crashes after resume (on one A6100 a 1 KiB shift froze MENU). Every 1 KiB
block of the stock file is located by content in the broken dump (freed blocks keep their old
data), and the result is compared with the rebuilt image's block map.

    debugfs -R "stat /lib/YOUR_FILE.so" usr_fixed.img > /tmp/stat.txt
    python3 -I check-block-layout.py usr_broken.img stock_file /tmp/stat.txt

Pass = "unique elsewhere 0" and "ambiguous 0" (exit 0). Blocks whose old content was overwritten
show as "not found": read that count too, and explain every one before flashing.
"""
import collections
import hashlib
import re
import sys

img_path, stock_path, stat_path = sys.argv[1:4]
BS = 1024
img = open(img_path, 'rb').read()
stock = open(stock_path, 'rb').read()

fixed = {}
for a, b, x, y in re.findall(r'\((\d+)(?:-(\d+))?\):(\d+)(?:-(\d+))?', open(stat_path).read()):
    a, x = int(a), int(x)
    b = int(b) if b else a
    for k in range(b - a + 1):
        fixed[a + k] = x + k               # data blocks only; (IND)/(DIND) entries don't match
nfile = (len(stock) + BS - 1) // BS
assert len(fixed) == nfile, (len(fixed), nfile)

where = collections.defaultdict(list)
for blk in range(len(img) // BS):
    where[hashlib.md5(img[blk * BS:(blk + 1) * BS]).digest()].append(blk)

same = moved = absent = ambiguous = 0
diffs = []
for i in range(nfile):
    hits = where.get(hashlib.md5(stock[i * BS:(i + 1) * BS].ljust(BS, b'\0')).digest(), [])
    if fixed[i] in hits:
        same += 1
    elif not hits:
        absent += 1
        diffs.append((i, fixed[i], None))
    elif len(hits) == 1:
        moved += 1
        diffs.append((i, fixed[i], hits[0]))
    else:
        ambiguous += 1
        diffs.append((i, fixed[i], 'amb:%d' % len(hits)))

print(f'file blocks {nfile}: at original position {same}, unique elsewhere {moved}, '
      f'not found anywhere {absent}, ambiguous {ambiguous}')
run = None
for i, f, o in diffs + [(None, None, None)]:
    if run and i == run[1] + 1 and (o is None) == (run[3] is None):
        run[1] = i
        continue
    if run:
        print(f'  file blk {run[0]}-{run[1]}: image@{run[2]}.. original@{run[3]}')
    run = [i, i, f, o] if i is not None else None
sys.exit(0 if moved == 0 and ambiguous == 0 else 1)
