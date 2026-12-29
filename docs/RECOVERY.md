# How this A6100 was recovered

One ILCE-6100, firmware 1.00, recovered on 19 November 2026. This is a record of what worked on that
body, not a guaranteed procedure.

## What broke

`/usr` was remounted read-write on the running camera, and `dd` was used to change four bytes in a
UI library. The camera's `dd` has no `conv=notrunc`, so it cut the file from about 12 MB to 1.3 MB.
After a power cycle the camera crashed in a loop, and USB showed only its charging mode.

**Lesson: never edit `/usr` on a live camera.** Work on an image offline.

## What fixed it

1. A Raspberry Pi Pico sent a small loader (stage1) to the chip's BootROM over serial.
2. Stage1 brought up fastboot over USB, which loaded stage2 into RAM.
3. `/usr` and the warm-boot snapshot were dumped, read-only.
4. The stock file was put back into the `/usr` image on a PC.
5. The repaired image was written once, read back and compared byte for byte before rebooting.

The loader comes from [zv-e10-toolkit](https://github.com/dino2048/zv-e10-toolkit), built for another
camera with the same chip. Its prebuilt stage1 and stage2 ran unchanged on this body.

## The trap: block positions matter

The first repair was correct file by file, and the camera booted, but pressing MENU froze it.

The camera resumes from a saved snapshot in `nflasha5`, and the evidence points to that snapshot
finding the file by its **original block numbers**. An empty folder created during the failed edit had
taken one freed block, so most of the file landed 1 KiB late.

Removing that folder first, then restoring the file, put it back in its original blocks. After a
second write, MENU, settings, photos and USB all worked.

- `tools/check-block-layout.py` checks this. It must report `unique elsewhere 0` and `ambiguous 0`.
  `gate3-flash.sh` runs it too and refuses to write if it fails.
- The splice can put the file in different blocks, depending on the PC. A clean filesystem and a
  correct md5 don't prove the position is right.
- Look for any file or folder that wasn't there from the factory. It may hold a block you need.
- Never write or blank `nflasha5`.

## Hardware notes

You need a Raspberry Pi Pico (plain RP2040) with the toolkit's open-drain firmware, a Sony Multi
connector breakout, a micro-USB data cable and a charged battery.

Only two wires went to the camera: the Pico's GP28 to the serial input, and its GND to ground. Pad numbers
are left out on purpose, because they vary between breakouts and a wrong contact can do damage.

- Find ground by continuity with the battery out. On this body the tripod socket is ground.
- The serial input idled at 3.3 V here. Measure yours before connecting anything.
- Leave every other contact unconnected, and never feed the camera power from the Pico.

The breakout's USB contacts didn't seat reliably, so fastboot ran over a normal micro-USB cable,
swapped in after the loader started.

## The process

Each gate must pass before the next.

**Gate 1: start the loader (`gate1.sh`).** Runs in WSL with `usbipd-win`.

1. Start with the battery **out**. Start the signal, and only then insert the battery. Don't send it to
   a camera that is already running.
2. One long LED flash means stage1 is running. If there's none within about 20 seconds, stop the
   script first, then pull the battery.
3. Pull the plug straight out and connect the USB cable. If nothing appears, unplug it at the camera
   end, wait two seconds and plug it back in. That was needed here.

The loader can reset after about four minutes, so later steps are timed from battery insertion.

**Gate 2: dump, read-only (`gate2-read.sh`).** Gate 1 starts it automatically. It reads `/usr` twice,
compares the two, and makes a second copy. Keep both copies.

**Offline repair.** The camera isn't involved. As root on Linux or WSL, in the dump folder:

```sh
sh /path/to/tools/splice-file.sh --loop usr_broken.img stock_file usr_fixed.img
debugfs -R "stat /lib/YOUR_FILE.so" usr_fixed.img > stat.txt
python3 -I /path/to/tools/check-block-layout.py usr_broken.img stock_file stat.txt
```

If a leftover file or folder holds an original block, remove it from a **copy** of the dump with
`debugfs`, then run the splice on that copy.

**Gate 3: the only write (`gate3-flash.sh`).** Fill in `config.sh`, then run the checks that don't need
the camera:

```sh
PRECHECK_ONLY=1 bash tools/gate3-flash.sh
```

For the write itself, start a new session with `NEXT=gate3-flash.sh bash tools/gate1.sh`. The script
stops if the partition map or snapshot differs from the dump, or if too much time has passed. It
reboots only after the readback matches. On this body the write took 44 seconds.

## Never do this

- **Never write to `nflashaB0`, `nflashaB1` or bare `nflasha`.** The first two are the boot areas. The
  last covers the whole disk, including the partition table. Stage2 accepts all three.
- Never use an image, hash or file from another camera or firmware version.
- Never reboot after a failed readback.
- Never touch the camera or cable during a write.

## Not known

- Whether this works on any other A6100, firmware version or model.
- Whether a session can safely run past four minutes. Every session here was shorter.
