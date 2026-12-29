#!/usr/bin/env sh
# Splice a stock file back into a fetched /usr image, OFFLINE (docs/RECOVERY.md).
# Portable (Linux/WSL/macOS, no root): uses debugfs + e2fsck from e2fsprogs only.
# Usage: sh splice-file.sh [--loop] usr_broken.img stock_file [usr_fixed.img]
#   --loop (Linux/WSL, root): copy the file in through a loop mount instead of debugfs rm+write.
#   It overwrites the file in place (same inode, mode, owner), which kept the factory block
#   layout when the freed blocks were still free. All gates and verifies below are the same.
#   Linux/WSL: e2fsprogs is preinstalled.  macOS: `brew install e2fsprogs`, then put its sbin on PATH.
# Does NOT touch the camera. Output is the image you then `fastboot flash nflasha15 <out>`.
set -eu

CFG=${CONFIG:-$(cd "$(dirname "$0")" && pwd)/config.sh}
[ -f "$CFG" ] || { echo "Missing $CFG: copy config.example.sh to config.sh and fill it in."; exit 1; }
. "$CFG"
# STOCK_MD5: md5 of your own known-good copy. BROKEN_SIZE: size of the damaged file in the dump.
# TARGET: path inside the image. The image root is /usr, so /usr/lib/x.so is /lib/x.so here.
: "${STOCK_MD5:?}" "${BROKEN_SIZE:?}" "${TARGET:?}"
case "$TARGET" in /*) : ;; *) echo "ERROR: TARGET must start with /"; exit 1;; esac
case "$TARGET" in *[[:space:]]*) echo "ERROR: TARGET contains whitespace; debugfs -R cannot take it"; exit 1;; esac

METHOD=debugfs
if [ "${1:-}" = "--loop" ]; then METHOD=loop; shift; fi
IMG=${1:?usage: sh $0 [--loop] usr_broken.img stock_file [usr_fixed.img]}
STOCK=${2:?usage: sh $0 [--loop] usr_broken.img stock_file [usr_fixed.img]}
OUT=${3:-usr_fixed.img}

command -v debugfs >/dev/null 2>&1 || { echo "ERROR: debugfs not found (install e2fsprogs)"; exit 1; }
command -v e2fsck  >/dev/null 2>&1 || { echo "ERROR: e2fsck not found (install e2fsprogs)"; exit 1; }
[ -f "$IMG" ]   || { echo "ERROR: image not found: $IMG"; exit 1; }
[ -f "$STOCK" ] || { echo "ERROR: stock file not found: $STOCK"; exit 1; }
if [ "$METHOD" = loop ]; then
  [ "$(id -u)" = 0 ] || { echo "ERROR: --loop needs root (WSL: wsl -d Ubuntu -u root)"; exit 1; }
  command -v mountpoint >/dev/null 2>&1 || { echo "ERROR: --loop needs mountpoint (util-linux)"; exit 1; }
fi
if [ -e "$OUT" ] || [ -h "$OUT" ]; then echo "ERROR: $OUT already exists (or is a symlink), refusing to overwrite"; exit 1; fi
# STOCK goes inside a debugfs -R command string, so whitespace splits it into extra arguments.
# That is a silent no-op: debugfs rejects the arity, writes no file, and still exits 0, so the run
# only fails later at verify 1 with a misleading md5 mismatch. This gate turns that late confusing
# failure into an immediate error. Every other debugfs path input is gated the same way.
case "$STOCK" in *[[:space:]]*) echo "ERROR: $STOCK contains whitespace; debugfs -R cannot take it — move the file and retry"; exit 1;; esac

md5of() { if command -v md5sum >/dev/null 2>&1; then md5sum "$1" | cut -d' ' -f1; else md5 -q "$1"; fi; }

got=$(md5of "$STOCK")
[ "$got" = "$STOCK_MD5" ] || { echo "ERROR: $STOCK md5 $got != stock $STOCK_MD5 — wrong/corrupt backup, refusing"; exit 1; }

# GATE: confirm we are splicing into the actually-bricked file, not creating one in the wrong image.
# debugfs returns 0 even when a command fails, so parse stat output instead of trusting exit codes.
stat=$(debugfs -R "stat $TARGET" "$IMG" 2>/dev/null)
echo "$stat" | grep -q "File not found" && { echo "ERROR: $TARGET absent in $IMG — wrong partition or wrong root (want /usr), refusing"; exit 1; }
echo "$stat" | grep -q "Type: regular" || { echo "ERROR: $TARGET is not a regular file in $IMG (symlink?), refusing"; exit 1; }
cursize=$(echo "$stat" | sed -n 's/.*Size: \([0-9]*\).*/\1/p' | head -n1)
[ "$cursize" = "$BROKEN_SIZE" ] || { echo "ERROR: $TARGET size $cursize != truncated $BROKEN_SIZE — image is not the bricked state, refusing"; exit 1; }
# preserve the file's own mode/uid/gid rather than assuming 0644 root.
# debugfs prints the permission bits as 4 octal digits (e.g. 0644); sif mode wants the full
# value incl. the S_IFREG type bits, so prepend 010 -> 0100644 (Type: regular already gated).
perm=$(echo "$stat" | sed -n 's/.*Mode: *0*\([0-7]*\).*/\1/p' | head -n1)
[ -n "$perm" ] || { echo "ERROR: could not parse Mode from debugfs stat of $TARGET — refusing"; exit 1; }
mode=010$(printf %04d "$perm")          # 644 -> 0100644
# Fail closed on an implausible parse: sif rejects a bad mode but still exits 0, which used to
# leave the file at whatever mode `debugfs write` inherited while line "OK" reported success.
# A setuid/sticky mode (e.g. 0104755/0101755) is deliberately refused by the gate below; that is
# intended, not a bug to be "fixed" into accepting it.
case "$mode" in
  010[0-7][0-7][0-7][0-7]) : ;;
  *) echo "ERROR: built mode '$mode' from debugfs Mode '$perm' (want 0100xxx) — refusing"; exit 1 ;;
esac
uid=$(echo "$stat"  | sed -n 's/.*User: *\([0-9]*\).*/\1/p' | head -n1)
[ -n "$uid" ] || { echo "ERROR: could not parse User from debugfs stat of $TARGET — refusing"; exit 1; }
gid=$(echo "$stat"  | sed -n 's/.*Group: *\([0-9]*\).*/\1/p' | head -n1)
[ -n "$gid" ] || { echo "ERROR: could not parse Group from debugfs stat of $TARGET — refusing"; exit 1; }

# baseline fs consistency BEFORE touching anything.
# A truncated regular file is a consistent metadata state, so a correctly-fetched
# /usr should be CLEAN (base_fsck=0). A dirty baseline means either the fetch is damaged
# or something beyond the one file was hit — investigate before trusting the output.
base_fsck=0; e2fsck -fn "$IMG" >/dev/null 2>&1 || base_fsck=$?
[ "$base_fsck" -eq 0 ] || echo "WARNING: input image $IMG is NOT a clean ext2 (e2fsck rc=$base_fsck). Expected clean; the fetch may be damaged or more than one file was affected. Inspect before flashing the output." >&2

ok=0; chk=; mnt=; mounted=0
# one cleanup trap only: a failed run must never leave a flashable near-correct $OUT behind,
# and must never leave $OUT loop-mounted (unmount first, then delete).
cleanup() {
  rc=$?; set +e
  if [ "$mounted" = 1 ]; then
    umount "$mnt" || umount -l "$mnt" || echo "WARNING: could not unmount $mnt; run: umount $mnt" >&2
  fi
  [ -n "$mnt" ] && rmdir "$mnt" 2>/dev/null
  rm -f "${chk:-/nonexistent}"
  [ "$ok" = 1 ] || rm -f "$OUT"
  exit $rc
}
trap cleanup EXIT
trap 'exit 130' INT TERM HUP             # dash skips the EXIT trap on signals unless we exit here
cp "$IMG" "$OUT"
if [ "$METHOD" = loop ]; then
  mnt=$(mktemp -d)                       # private, empty mount point: never a host path
  mount -o loop,rw "$OUT" "$mnt"; mounted=1
  mountpoint -q "$mnt" || { echo "ERROR: $mnt is not a mount point after mount — refusing"; exit 1; }
  [ -f "$mnt$TARGET" ] && [ ! -h "$mnt$TARGET" ] || { echo "ERROR: $TARGET not a regular file in the mounted image — refusing"; exit 1; }
  cp "$STOCK" "$mnt$TARGET"              # in place: same inode, keeps mode/uid/gid; ENOSPC fails via set -e
  sync
  umount "$mnt"; mounted=0
else
  debugfs -w -R "rm $TARGET"               "$OUT"
  debugfs -w -R "write $STOCK $TARGET"     "$OUT"
  debugfs -w -R "sif $TARGET mode $mode" "$OUT"
  debugfs -w -R "sif $TARGET uid $uid"     "$OUT"
  debugfs -w -R "sif $TARGET gid $gid"     "$OUT"
fi

# verify 1: dump the spliced file back out and compare md5 to stock
chk=$(mktemp)
case "$TARGET$chk" in *[[:space:]]*) echo "ERROR: whitespace in a debugfs path ($chk) — set TMPDIR to a space-free path"; exit 1;; esac
debugfs -R "dump $TARGET $chk" "$OUT" 2>/dev/null
out=$(md5of "$chk")
[ "$out" = "$STOCK_MD5" ] || { echo "FAIL: spliced $TARGET md5 $out != $STOCK_MD5 — do NOT flash $OUT"; exit 1; }

# verify 2: the result must be a CLEAN ext2 — e2fsck rc is a bitmask, not a magnitude, so
# "no worse than baseline" would let rc=4 (uncorrected errors) pass
out_fsck=0; e2fsck -fn "$OUT" >/dev/null 2>&1 || out_fsck=$?
[ "$out_fsck" -eq 0 ] || { echo "FAIL: e2fsck on $OUT rc=$out_fsck (input baseline rc=$base_fsck) — result is not a clean filesystem; do NOT flash $OUT"; exit 1; }

# verify 3: the mode/uid/gid we asked for are actually in the image.
# debugfs write inherits the host file's mode (0755 for a bench copy, not the stock 0644),
# so sif is the only thing setting it — and sif fails silently with exit 0. Re-stat and compare
# the same fields we parsed out (stat prints permission bits, e.g. 0644, not 0100644).
after=$(debugfs -R "stat $TARGET" "$OUT" 2>/dev/null)
a_perm=$(echo "$after" | sed -n 's/.*Mode: *0*\([0-7]*\).*/\1/p' | head -n1)
a_uid=$(echo "$after"  | sed -n 's/.*User: *\([0-9]*\).*/\1/p'  | head -n1)
a_gid=$(echo "$after"  | sed -n 's/.*Group: *\([0-9]*\).*/\1/p' | head -n1)
[ "$a_perm" = "$perm" ] && [ "$a_uid" = "$uid" ] && [ "$a_gid" = "$gid" ] || {
  echo "FAIL: $TARGET is mode ${a_perm:-?} ${a_uid:-?}:${a_gid:-?}, wanted $perm $uid:$gid (sif did not take) — do NOT flash $OUT"; exit 1; }

ok=1
echo "OK ($METHOD): $OUT has $TARGET @ md5 $STOCK_MD5, mode $mode $uid:$gid, fs consistent"
echo "Next: check-block-layout.py must pass before you consider flashing $OUT"
