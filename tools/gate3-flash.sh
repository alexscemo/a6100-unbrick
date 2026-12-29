#!/usr/bin/env bash
# Gate 3 (docs/RECOVERY.md): the ONLY write. Flash usr_fixed.img to nflasha15, read it back, verify,
# and reboot only if every check passes.
#   PRECHECK_ONLY=1 bash gate3-flash.sh   -> host checks only, no camera needed (run this first)
#   NEXT=gate3-flash.sh bash gate1.sh     -> inject, swap, then this script runs on PASS
# Source-checked against stage2-flash-20261026: select_area keeps EXT_CSD[179] bits 7..3 (no CMD6 when already on the
# user area); stage2 never sets CACHE_CTRL, so the readback is a real eMMC read.
set -euo pipefail
CFG=${CONFIG:-$(cd "$(dirname "$0")" && pwd)/config.sh}
[ -f "$CFG" ] || { echo "Missing $CFG: copy config.example.sh to config.sh and fill it in."; exit 1; }
. "$CFG"
: "${TK:?}" "${BENCH:?}" "${BACKUP_DIR:?}" "${DUMP:?}" "${TARGET:?}" "${PART_SIZE:?}"
: "${FIXED_MD5:?}" "${BROKEN_MD5:?}" "${STOCK_MD5:?}" "${STOCK_FILE:?}" "${WBI_MD5:?}"
D=$(cd "$(dirname "$0")" && pwd)
[ "${I_ACCEPT_THE_RISK:-}" = yes ] || { echo "Read docs/RECOVERY.md, then set I_ACCEPT_THE_RISK=yes in config.sh."; exit 1; }
T0=${T0:-}   # battery-insert epoch from gate1.sh (printed there); never default to "now"
t() { echo "[+$(( $(date +%s) - T0 ))s since battery] $*"; }
gv() { fastboot getvar "$1" 2>&1 | sed -n "s/^$1: //p"; }
die() { echo "STOP: $*"; exit 1; }

BACKUP_COPY=${BACKUP_COPY:-$BACKUP_DIR/$(basename "$DUMP")/usr_broken.img}   # made by gate2-read.sh
WRITE_DEADLINE=110   # s after battery: a ~80 s flash must end well before the ~4-min reset

# Self-check: exactly one write verb in this file, and it targets nflasha15.
w=$(grep -cE '^[^#]*fastboot +(flash|erase|download)' "$0" || true)
[ "$w" = 1 ] && grep -qE '^[^#]*fastboot flash nflasha15 ' "$0" || die "self-check: write verbs in $0"

# ---- Host checks (no camera) ----
cd "$DUMP"
echo "$FIXED_MD5  usr_fixed.img"   | md5sum -c - >/dev/null || die "usr_fixed.img md5"
echo "$BROKEN_MD5  usr_broken.img" | md5sum -c - >/dev/null || die "usr_broken.img (backup) md5"
[ "$(stat -c %s usr_fixed.img)" = "$PART_SIZE" ] || die "usr_fixed.img size"
[ ! "$BACKUP_COPY" -ef usr_broken.img ] || die "BACKUP_COPY is the same file as usr_broken.img, not a second copy"
cmp -s usr_broken.img "$BACKUP_COPY" || die "second copy of the backup missing or different: $BACKUP_COPY"
e2fsck -fn usr_fixed.img >/dev/null 2>&1 || die "e2fsck usr_fixed.img"
rm -f /tmp/g3.so; debugfs -R "dump $TARGET /tmp/g3.so" usr_fixed.img >/dev/null 2>&1
echo "$STOCK_MD5  /tmp/g3.so" | md5sum -c - >/dev/null || die "$TARGET in usr_fixed.img is not the stock file"
echo "$STOCK_MD5  $STOCK_FILE" | md5sum -c - >/dev/null || die "STOCK_FILE md5"
# A correct file in the wrong blocks still breaks the warm-boot snapshot (docs/RECOVERY.md): refuse it.
st=$(mktemp); debugfs -R "stat $TARGET" usr_fixed.img >"$st" 2>/dev/null
python3 -I "$D/check-block-layout.py" usr_broken.img "$STOCK_FILE" "$st" || die "block layout check: the file is not back in its original blocks"
if [ ! -e usr_fixed_sparse.img ]; then
  (cd "$TK" && .venv/bin/python tools/make_sparse.py --raw "$DUMP/usr_fixed.img" --output "$DUMP/usr_fixed_sparse.img")
  chmod a-w usr_fixed_sparse.img
fi
# make_sparse = 28 B header + 12 B RAW chunk header + the raw bytes: the payload must equal usr_fixed.img.
tail -c +41 usr_fixed_sparse.img | cmp -s - usr_fixed.img || die "sparse payload != usr_fixed.img"
[ "$(stat -c %s usr_fixed_sparse.img)" = $(( PART_SIZE + 40 )) ] || die "sparse size"
echo "Host checks PASS (fixed $FIXED_MD5, backup $BROKEN_MD5 in two places, sparse verified)."
[ "${PRECHECK_ONLY:-0}" = 1 ] && exit 0
[ -n "$T0" ] || die "T0 (battery-insert epoch printed by gate1.sh) not set. Nothing written."

# ---- Device: stage2, identity, same partition map as Gate 2 ----
t "stage2 + FLASH + readback follow: HANDS OFF the camera and cable until GATE 3 DONE"
OUT=$BENCH/flash-$(date +%Y%m%d-%H%M%S); mkdir -p "$OUT"
(cd "$TK" && .venv/bin/python host/bootstrap.py --file prebuilt/stage2-flash.bin --log "$OUT/bootstrap.log") \
  || die "stage2 load failed. Nothing written."
for _ in $(seq 40); do
  [ -n "$(fastboot devices)" ] && break
  usbipd.exe attach --wsl --hardware-id 18d1:4ee0 >/dev/null 2>&1 || true; sleep 0.5
done
[ "$(gv serialno)" = ZVE10-stage2 ] || die "stage2 identity. Nothing written."
[ "$(gv version-bootloader)" = stage2-flash-20261026 ] || die "stage2 build. Nothing written."
fastboot oem partition 2>&1 | grep '^(bootloader) nflasha' > "$OUT/partitions.txt" || die "oem partition. Nothing written."
grep '^(bootloader) nflasha' "$DUMP/partitions.txt" | sed 's/ *$//' > "$OUT/partitions.gate2.txt" || die "Gate 2 partitions.txt"
sed -i 's/ *$//' "$OUT/partitions.txt"
cmp -s "$OUT/partitions.txt" "$OUT/partitions.gate2.txt" || die "partition map differs from Gate 2. Nothing written."
s=$(gv partition-size:nflasha15)
[[ $s =~ ^(0x[0-9a-fA-F]+|[0-9]+)$ ]] && [ "$((s))" = "$PART_SIZE" ] || die "nflasha15 size. Nothing written."
# Bus-speed + same-state probe: 60 MB must read fast (8-bit/HS) and match the Gate 2 snapshot.
timeout 20 fastboot fetch nflasha5 "$OUT/wbi_check.img" >/dev/null 2>&1 \
  && echo "$WBI_MD5  $OUT/wbi_check.img" | md5sum -c - >/dev/null \
  || die "nflasha5 probe slow or changed (bus not 8-bit/HS, or snapshot differs). Nothing written."
el=$(( $(date +%s) - T0 ))
[ "$el" -le "$WRITE_DEADLINE" ] || die "+${el}s: too late to start a 300 MB write before the ~4-min reset. Nothing written. Battery out; fresh session."

# ---- The write ----
t "FLASHING nflasha15"
fastboot flash nflasha15 "$DUMP/usr_fixed_sparse.img" \
  || die "flash failed. Hands off 10 s. If fastboot is gone or the camera restarted, battery out is safe; re-flash = fresh gate1 run with NEXT=gate3-flash.sh (backup is safe)."

# ---- Verify: whole-partition readback ----
t "flash OKAY; reading nflasha15 back"
cd "$OUT"
v="the flash had returned OKAY. If the camera restarted, verify in a fresh read-only session; no blind re-flash."
timeout 300 fastboot fetch nflasha15 usr_after.img || die "readback failed; $v"
[ "$(stat -c %s usr_after.img)" = "$PART_SIZE" ] || die "readback size; $v"
cmp -s usr_after.img "$DUMP/usr_fixed.img" || die "READBACK DIFFERS from usr_fixed.img. Do not reboot; keep the battery in; work out why first."
e2fsck -fn usr_after.img >/dev/null 2>&1 || die "e2fsck on readback. Do not reboot; work out why first."
rm -f /tmp/g3a.so; debugfs -R "dump $TARGET /tmp/g3a.so" usr_after.img >/dev/null 2>&1
echo "$STOCK_MD5  /tmp/g3a.so" | md5sum -c - >/dev/null || die "$TARGET md5 on readback. Do not reboot; work out why first."
md5sum usr_after.img | tee md5-after.txt
t "VERIFIED: nflasha15 == usr_fixed.img byte for byte. Rebooting the camera."
fastboot reboot || t "reboot verb failed; the flash is verified: pull and reinsert the battery."
t "GATE 3 DONE. Watch the camera boot. If it still crash-loops: STOP, no re-flash, do not touch nflasha5 (docs/RECOVERY.md)."
