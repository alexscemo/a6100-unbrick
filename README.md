# Sony A6100 recovery

How one bricked Sony ILCE-6100 was recovered through the BootROM and fastboot, with the tools used
to dump it, repair it offline and check the result.

> **Warning: this can permanently brick your camera.** The recovery was done on **one** ILCE-6100
> with firmware 1.00. Nothing here is tested on other bodies or versions. The shell scripts were
> generalised for this release, and **these edited versions have not been run on a camera**. Read
> every script before using it. You do this at your own risk, with no warranty.

This project is not affiliated with or endorsed by Sony. It contains no Sony firmware, libraries
or dumps, and cannot supply them. You need your own backup of the damaged file.
**Please don't post firmware files, dumps or service-manual pages in issues or pull requests.**

## What's here

| Path | What it does | Touches the camera? |
|---|---|---|
| `docs/RECOVERY.md` | What broke, what fixed it, and the lessons | no |
| `docs/CXD90045-FEATURE-MATRIX.md` | Feature table for Sony bodies on this chip family | no |
| `tools/fwdump/` | Windows app that dumps every partition | reads flash; loads code into RAM |
| `tools/gate1.sh` | Starts the loader and waits for fastboot, then runs gate 2 | loads code into RAM |
| `tools/gate2-read.sh` | Dumps `/usr` and the warm-boot snapshot | reads flash; loads code into RAM |
| `tools/splice-file.sh` | Puts a stock file back into a dumped `/usr` image | no |
| `tools/check-block-layout.py` | Checks that the file is back in its original blocks | no |
| `tools/gate3-flash.sh` | Writes the repaired `/usr`, then reads it back | **writes to flash** |

## Start here

1. Read `docs/RECOVERY.md` in full.
2. Copy `tools/config.example.sh` to `tools/config.sh` and fill in values from your own camera.
3. Get a complete, verified, read-only dump before you consider any write.

Run the tests, which need no camera, with `python -m pytest tests`.

## Credits

- [dino2048/zv-e10-toolkit](https://github.com/dino2048/zv-e10-toolkit) (MIT): the BootROM loader
  and fastboot payloads. A copy of the files `fwdump` needs is in `tools/fwdump/vendor/`.
- [DavidBuchanan314/ILCE-7M4-RE](https://github.com/DavidBuchanan314/ILCE-7M4-RE): earlier BootROM
  serial work on another Sony body.
- The Sony-PMCA-RE and OpenMemories communities.

## Licence

MIT, see `LICENSE`. The files in `tools/fwdump/vendor/zv-e10-toolkit/` have their own MIT licence.
