#!/usr/bin/env bash
# Gate 1 (docs/RECOVERY.md): cold-boot stage1 inject, then attach fastboot after the cable swap.
# Run from a Windows PowerShell (root, no sudo password needed):
#   wsl -d Ubuntu -u root -- bash /mnt/c/path/to/this/repo/tools/gate1.sh
# Writes nothing to the camera.
set -u
CFG=${CONFIG:-$(cd "$(dirname "$0")" && pwd)/config.sh}
[ -f "$CFG" ] || { echo "Missing $CFG: copy config.example.sh to config.sh and fill it in."; exit 1; }
. "$CFG"
: "${TK:?set TK in config.sh}"
D=$(cd "$(dirname "$0")" && pwd)   # before the cd below, so gate2-read.sh is found from any invocation
cd "$TK" || exit 1
[ -e /dev/ttyACM0 ] || { echo "Pico not in WSL: run 'usbipd attach --wsl --busid <Pico busid>' in PowerShell first."; exit 1; }
command -v usbipd.exe >/dev/null || { echo "usbipd.exe not on PATH in WSL (root)."; exit 1; }

cat <<'EOF'
Battery OUT, plug seated on the camera, Pico cable in the PC.
When "group 1" appears: INSERT THE BATTERY, then watch the LED:
  one long flash    -> SUCCESS (then 1 short, then 1 short every ~1-2 s = waiting for the swap):
                       Ctrl-C, pull the plug, move the cable Pico -> camera Multi port (< 30 s)
  1 long + 2/3/4 short, or 13 short (a code, no steady heartbeat)
                    -> Ctrl-C, pull the battery, note the pattern
  nothing in ~20 s  -> Ctrl-C FIRST, then pull the battery
If Ctrl-C does not stop it: pull the battery at once, then the plug, then unplug the Pico.
EOF
read -rp "Press Enter to start the inject... "

# A handler, not "ignore": python still gets Ctrl-C (its finally releases GP28) and this script carries on.
export T0=$(date +%s)   # ~battery insert (at "group 1"); gate2/gate3 time the stage1 window from it
echo "T0=$T0"           # a hand-run follow-up (if the inject branch misfires) must reuse this value
ci=0; trap 'ci=1' INT
.venv/bin/python pico/inject_payload.py --port /dev/ttyACM0 --file prebuilt/stage1.bin \
  --no-reset --duration "${DUR:-30}" --record-gap 0.002
rc=$?
trap - INT
# the usbip ttyACM0 node lingers >3 s after the Pico is unplugged
for _ in $(seq 20); do [ -e /dev/ttyACM0 ] || break; sleep 0.5; done
# Port gone = Pico unplugged during the swap: unpowered, so GP28 is released; carry on to the fastboot wait.
if [ "$rc" -ne 0 ] && [ "$ci" -eq 0 ] && [ -e /dev/ttyACM0 ]; then
  echo "INJECT FAILED (exit $rc): the carrier may still be on. Pull the battery NOW, then the plug, then unplug the Pico. Do not continue."
  exit 1
fi

# Polling only starts after the inject: a usbipd attach loop during it dropped the Pico link.
echo
echo "Inject stopped. Long flash: do the cable swap now. Otherwise pull the battery and press Ctrl-C to quit."
echo "Swap: Multi plug out, cable into the camera, wait ~3 s, cable OUT, wait 2 s, cable back IN (battery stays in)."
# Polling must not start mid-replug. Interactive: wait for Enter. Non-interactive (stdin at EOF): a fixed 15 s covers swap + 3 s + out 2 s + back in (~10 s).
read -rp "Swap + replug done, cable back in, hands off? Press Enter: " || { echo "(non-interactive: waiting 15 s for the swap + replug)"; sleep 15; }
echo "Waiting up to 120 s for the camera's fastboot device (18d1:4ee0)..."
for _ in $(seq 240); do
  usbipd.exe attach --wsl --hardware-id 18d1:4ee0 >/dev/null 2>&1 && break
  sleep 0.5
done
sleep 2
if lsusb | grep -qi 18d1:4ee0; then
  lsusb | grep -i 18d1:4ee0
  fastboot devices
  echo "GATE 1 PASS: stage1 fastboot is up. Starting ${NEXT:-gate2-read.sh} now: stage1 resets after ~4 min."
  exec bash "$D/${NEXT:-gate2-read.sh}"   # NEXT=gate3-flash.sh for the write
else
  echo "Not attached to WSL. If you saw a long flash, do NOT pull the battery: stage1 may be up."
  echo "Run 'usbipd list' in PowerShell and work out why before going on. Only if 18d1:4ee0 is absent there too and"
  echo "there was no long flash: pull the battery."
fi
