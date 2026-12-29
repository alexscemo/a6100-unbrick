# fwdump: read-only firmware dump for the A6100

A Windows app that reads every `nflasha*` partition twice and keeps only pairs that match. After
stage2 is running, it sends only `getvar`, `oem partition` and `fetch` (see `fbread.py`).

It was used for one full dump of one ILCE-6100 on firmware 1.00. This release changes the default
folder and the partition-map check, and **that edited version has not been run on a camera**.

    py -3.13 tools\fwdump\app.py [--dumps DIR] [--resume DUMP_DIR] [--reference-map FILE]

Dumps go to `a6100-dumps` in your user folder by default. The app refuses to save inside this repo.
Dumps contain Sony firmware and data from your camera, so don't share them.

## Before the first session

1. **Python packages:** the app checks for them and asks before installing.
2. **USB driver for `18D1:4EE0`:** the app offers to install it, with one administrator prompt. This
   changes your PC: it adds a driver package, and a self-signed certificate to the machine's Root and
   TrustedPublisher stores. The certificate's private key is deleted straight away. To remove it all:

       py tools\fwdump\usbdriver.py uninstall-elevated

3. **usbipd:** if you shared the Pico or `18d1:4ee0` with WSL, unbind them first.
4. **Wiring:** read `docs/RECOVERY.md`. Do a dry run with the Pico only, and no battery in the camera.

## How it works

- **First session:** the partition map is checked for gaps and saved. Resumed runs must match it. Use
  `--reference-map` to compare with an earlier `partitions.txt` from the same camera.
- **Pairs:** two reads count only if the camera didn't start normally in between. Pull the battery within
  about 235 seconds of inserting it, or tick "booted normally" next time.
- **Failed reads:** the session stops. Continue with `--resume`.
- **Boot areas:** reading `nflashaB0` and `nflashaB1` is optional and off by default. Read them last.
- **Logs:** `app.log` in the dump folder records everything the window showed.

The stage2 build itself **can** write to flash. This app's command list is what keeps it read-only, so
never add a write command here. A write to `nflashaB0` could leave the camera beyond recovery.

Tests: `python -m pytest tests/fwdump`
