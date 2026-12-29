# Vendored from dino2048/zv-e10-toolkit (MIT, see LICENSE)

Upstream commit `373bd48` (2026-11-12). Files are **unmodified copies**, kept at their upstream
relative paths because `bootstrap.py` and `check_abi.py` locate each other via `Path(__file__)`:

- `fastboot/host/bootstrap.py` (stage2 loader; its only download is stage2 into RAM)
- `fastboot/pico/inject_payload.py`, `pico_link.py` (BootROM serial injection via the Pico)
- `fastboot/tools/check_abi.py`
- `fastboot/prebuilt/stage1.bin`, `stage2-flash.bin`, `SHA256SUMS`, `manifest.json`

`app.py` checks both binaries against the SHA256 values in `SHA256SUMS` before every run.
To update: copy the new upstream files over these, review the diff, bump the hashes in `app.py`.
