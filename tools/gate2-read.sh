#!/usr/bin/env bash
# Gate 2 (docs/RECOVERY.md), READ-ONLY: load stage2, check identity + partitions, dump nflasha5 and
# nflasha15 (twice + cmp). Called by gate1.sh on PASS (stage1 has a ~4 min reset clock, so no
# manual gap). The only download is bootstrap.py placing stage2 in RAM; this file must never
# contain a fastboot write verb (self-check below).
set -euo pipefail
CFG=${CONFIG:-$(cd "$(dirname "$0")" && pwd)/config.sh}
[ -f "$CFG" ] || { echo "Missing $CFG: copy config.example.sh to config.sh and fill it in."; exit 1; }
. "$CFG"
: "${TK:?}" "${BENCH:?}" "${BACKUP_DIR:?}"
T0=${T0:-$(date +%s)}   # battery-insert time, exported by gate1.sh
t() { echo "[+$(( $(date +%s) - T0 ))s since battery] $*"; }
gv() { fastboot getvar "$1" 2>&1 | sed -n "s/^$1: //p"; }   # fastboot prints getvar on stderr
! grep -Eq 'fastboot +(flash|erase|download)' "$0" || { echo "self-check: write verb in $0"; exit 1; }

STAMP=$(date +%Y%m%d-%H%M%S)
OUT=$BENCH/$STAMP          # fresh dir per run: no dump can be overwritten
WIN=$BACKUP_DIR/$STAMP   # second copy, ideally on another disk
mkdir -p "$OUT"

t "loading stage2"
(cd "$TK" && .venv/bin/python host/bootstrap.py --file prebuilt/stage2-flash.bin --log "$OUT/bootstrap.log")
for _ in $(seq 40); do   # stage2 may re-enumerate: one attach per 0.5 s, max 20 s (inject is long over)
  [ -n "$(fastboot devices)" ] && break
  usbipd.exe attach --wsl --hardware-id 18d1:4ee0 >/dev/null 2>&1 || true; sleep 0.5
done
[ "$(gv serialno)" = ZVE10-stage2 ] || { echo "STOP: stage2 identity check failed"; exit 1; }
[ "$(gv version-bootloader)" = stage2-flash-20261026 ] || { echo "STOP: unexpected stage2 build"; exit 1; }
fastboot oem partition 2>&1 | tee "$OUT/partitions.txt"
grep nflasha15 "$OUT/partitions.txt" >/dev/null || { echo "STOP: oem partition does not list nflasha15"; exit 1; }
S5=$(( $(gv partition-size:nflasha5) )); S15=$(( $(gv partition-size:nflasha15) ))
t "nflasha5=$S5 B, nflasha15=$S15 B"
[ "$S5" -gt 0 ] && [ "$S15" -gt 100000000 ] || { echo "STOP: unexpected partition sizes"; exit 1; }

cd "$OUT"
# Speed probe: 8-bit/HS reads ~9.7 MB/s; the 1-bit fallback (12 KB/s) would never finish, so cap it.
t "fetching nflasha5 (60 MB, 120 s cap)"
timeout 120 fastboot fetch nflasha5 wbi_before.img || { echo "STOP: nflasha5 fetch failed or too slow (eMMC bus not switched?)"; exit 1; }
[ "$(stat -c %s wbi_before.img)" = "$S5" ] || { echo "STOP: nflasha5 dump size wrong"; exit 1; }
head -c 4 wbi_before.img | grep -q WBI1 || echo "WARN: nflasha5 does not start with WBI1 (no warm-boot snapshot, or a different layout)"

for n in 1 2; do
  t "fetching nflasha15 (/usr) pass $n"
  timeout 300 fastboot fetch nflasha15 "usr_broken_$n.img" || { echo "STOP: nflasha15 fetch $n failed"; exit 1; }
  [ "$(stat -c %s "usr_broken_$n.img")" = "$S15" ] || { echo "STOP: nflasha15 dump $n size wrong"; exit 1; }
  if [ "$n" = 1 ]; then   # secure pass 1 at once: a session reset during pass 2 must not lose it
    md5sum usr_broken_1.img wbi_before.img | tee md5-pass1.txt
    mkdir -p "$WIN" && cp -p usr_broken_1.img wbi_before.img md5-pass1.txt partitions.txt bootstrap.log "$WIN/"
  fi
done
cmp usr_broken_1.img usr_broken_2.img || { echo "STOP: the two /usr dumps differ (flaky read)"; exit 1; }
mv usr_broken_1.img usr_broken.img && rm usr_broken_2.img

md5sum usr_broken.img wbi_before.img | tee md5.txt
sha256sum usr_broken.img wbi_before.img | tee sha256.txt
chmod a-w usr_broken.img wbi_before.img
cp -p usr_broken.img md5.txt sha256.txt "$WIN/"
(cd "$WIN" && md5sum -c md5.txt) && rm -f "$WIN/usr_broken_1.img"   # verified final copy exists first

# Premise check, after the dumps are safe: is the damaged file in the state you expect?
# (no grep -q: under pipefail an early grep exit can SIGPIPE debugfs into a false STOP)
if [ -n "${TARGET:-}" ] && [ -n "${BROKEN_SIZE:-}" ]; then
  debugfs -R "stat $TARGET" usr_broken.img 2>/dev/null | grep -w "Size: $BROKEN_SIZE" >/dev/null \
    || { echo "STOP: $TARGET is not $BROKEN_SIZE B in the dump. Premise wrong, do not write."; exit 1; }
else
  echo "NOTE: TARGET/BROKEN_SIZE not set, so the damaged file was not checked. Do that before any write."
fi
t "GATE 2 PASS (read-only). Dumps: $OUT and $WIN. Pull the battery when ready; nothing was written."
