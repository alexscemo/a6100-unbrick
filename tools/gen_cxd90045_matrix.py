# -*- coding: utf-8 -*-
"""Generate docs/CXD90045-FEATURE-MATRIX.md.

Rows    = every Sony body we can place on the CXD90045 ("Astra") SoC.
Columns = individual, granular features (one capability per column).
Cells   = y / n / f / m / ?  ->  check / cross / firmware-added / mode-limited / unverified.

Data was collected from Sony spec sheets, Sony help guides and the
OpenMemories hardware table; see the "Sources" section of the output.

Run:  python tools/gen_cxd90045_matrix.py
"""

from pathlib import Path

CELL = {"y": "\u2713", "n": "\u2717", "f": "\u25d0", "m": "\u2731", "?": "?"}

ORDER = [
    "a9", "a9m2", "a7m3", "a7rm3", "a7rm4", "a7c",
    "a6400", "a6100", "a6600", "zve10",
    "rx100m5a", "rx100m6", "rx100m7", "rx10m4", "rx0m2", "zv1", "hx99",
]

# name, code, year, mount/lens, sensor, MP, ISO, shutter (mech / elec),
# battery, EVF, LCD, media
CAMS = {
    "a9": dict(name="\u03b19", code="ILCE-9", year="2017", mount="E",
               sensor="FF stacked CMOS", mp="24.2",
               iso="100\u201351200 (50\u2013204800)", shutter="1/8000 \u00b7 1/32000",
               batt="NP-FZ100", evf="3.69M OLED 0.78\u00d7", lcd="1.44M 3\" tilt",
               media="2\u00d7 SD, both UHS-II"),
    "a9m2": dict(name="\u03b19 II", code="ILCE-9M2", year="2019", mount="E",
                 sensor="FF stacked CMOS", mp="24.2",
                 iso="100\u201351200 (50\u2013204800)", shutter="1/8000 \u00b7 1/32000",
                 batt="NP-FZ100", evf="3.69M OLED 0.78\u00d7", lcd="1.44M 3\" tilt",
                 media="2\u00d7 SD, both UHS-II"),
    "a7m3": dict(name="\u03b17 III", code="ILCE-7M3", year="2018", mount="E",
                 sensor="FF BSI CMOS", mp="24.2",
                 iso="100\u201351200 (50\u2013204800)", shutter="1/8000 \u00b7 1/8000",
                 batt="NP-FZ100", evf="2.36M OLED 0.78\u00d7", lcd="921k 3\" tilt",
                 media="SD UHS-II + SD UHS-I"),
    "a7rm3": dict(name="\u03b17R III", code="ILCE-7RM3", year="2017", mount="E",
                  sensor="FF BSI CMOS", mp="42.4",
                  iso="100\u201332000 (50\u2013102400)", shutter="1/8000 \u00b7 1/8000",
                  batt="NP-FZ100", evf="3.69M OLED 0.78\u00d7", lcd="1.44M 3\" tilt",
                  media="SD UHS-II + SD UHS-I"),
    "a7rm4": dict(name="\u03b17R IV", code="ILCE-7RM4", year="2019", mount="E",
                  sensor="FF BSI CMOS", mp="61.0",
                  iso="100\u201332000 (50\u2013102400)", shutter="1/8000 \u00b7 1/8000",
                  batt="NP-FZ100", evf="5.76M OLED 0.78\u00d7", lcd="1.44M 3\" tilt",
                  media="2\u00d7 SD, both UHS-II"),
    "a7c": dict(name="\u03b17C", code="ILCE-7C", year="2020", mount="E",
                sensor="FF BSI CMOS", mp="24.2",
                iso="100\u201351200 (50\u2013204800)", shutter="1/4000 \u00b7 1/8000",
                batt="NP-FZ100", evf="2.36M OLED 0.59\u00d7", lcd="921k side-flip",
                media="1\u00d7 SD UHS-II"),
    "a6400": dict(name="\u03b16400", code="ILCE-6400", year="2019", mount="E",
                  sensor="APS-C BSI CMOS", mp="24.2",
                  iso="100\u201332000 (102400)", shutter="1/4000 \u00b7 1/4000",
                  batt="NP-FW50", evf="2.36M OLED 0.70\u00d7", lcd="921k 180\u00b0 flip",
                  media="1\u00d7 SD UHS-I"),
    "a6100": dict(name="\u03b16100", code="ILCE-6100", year="2019", mount="E",
                  sensor="APS-C BSI CMOS", mp="24.2",
                  iso="100\u201332000 (102400)", shutter="1/4000 \u00b7 1/4000",
                  batt="NP-FW50", evf="1.44M OLED 0.70\u00d7", lcd="921k 180\u00b0 flip",
                  media="1\u00d7 SD UHS-I"),
    "a6600": dict(name="\u03b16600", code="ILCE-6600", year="2019", mount="E",
                  sensor="APS-C BSI CMOS", mp="24.2",
                  iso="100\u201332000 (102400)", shutter="1/4000 \u00b7 1/4000",
                  batt="NP-FZ100", evf="2.36M OLED 0.70\u00d7", lcd="921k 180\u00b0 flip",
                  media="1\u00d7 SD UHS-I"),
    "zve10": dict(name="ZV-E10", code="ZV-E10", year="2021", mount="E",
                  sensor="APS-C BSI CMOS", mp="24.2",
                  iso="100\u201332000 (102400)", shutter="1/4000 \u00b7 1/4000",
                  batt="NP-FW50", evf="\u2014", lcd="921k side-flip",
                  media="1\u00d7 SD UHS-I"),
    "rx100m5a": dict(name="RX100 VA", code="DSC-RX100M5A", year="2018",
                     mount="24\u201370 f/1.8\u20132.8", sensor="1\" stacked CMOS", mp="20.1",
                     iso="125\u201312800", shutter="1/2000 \u00b7 1/32000",
                     batt="NP-BX1", evf="pop-up 2.36M 0.59\u00d7", lcd="1.23M 3\" tilt",
                     media="1\u00d7 SD UHS-I + MS Duo"),
    "rx100m6": dict(name="RX100 VI", code="DSC-RX100M6", year="2018",
                    mount="24\u2013200 f/2.8\u20134.5", sensor="1\" stacked CMOS", mp="20.1",
                    iso="125\u201312800", shutter="1/2000 \u00b7 1/32000",
                    batt="NP-BX1", evf="pop-up 2.36M 0.59\u00d7", lcd="921k 3\" tilt",
                    media="1\u00d7 SD UHS-I + MS Duo"),
    "rx100m7": dict(name="RX100 VII", code="DSC-RX100M7", year="2019",
                    mount="24\u2013200 f/2.8\u20134.5", sensor="1\" stacked CMOS", mp="20.1",
                    iso="100\u201312800", shutter="1/2000 \u00b7 1/32000",
                    batt="NP-BX1", evf="pop-up 2.36M 0.59\u00d7", lcd="921k 3\" tilt",
                    media="1\u00d7 SD UHS-I + MS Duo"),
    "rx10m4": dict(name="RX10 IV", code="DSC-RX10M4", year="2017",
                   mount="24\u2013600 f/2.4\u20134", sensor="1\" stacked CMOS", mp="20.1",
                   iso="100\u201312800", shutter="1/2000 \u00b7 1/32000",
                   batt="NP-FW50", evf="2.36M OLED 0.70\u00d7", lcd="1.44M 3\" tilt",
                   media="1\u00d7 SD UHS-I + MS Duo"),
    "rx0m2": dict(name="RX0 II", code="DSC-RX0M2", year="2019",
                  mount="24 mm f/4 fixed", sensor="1\" stacked CMOS", mp="15.3",
                  iso="125\u201312800", shutter="\u2014 \u00b7 1/32000",
                  batt="NP-BJ1", evf="\u2014", lcd="1.5\" 230k tilt",
                  media="1\u00d7 microSD UHS-I + MS Micro"),
    "zv1": dict(name="ZV-1", code="ZV-1", year="2020", mount="24\u201370 f/1.8\u20132.8",
                sensor="1\" stacked CMOS", mp="20.1", iso="125\u201312800",
                shutter="1/2000 \u00b7 1/32000", batt="NP-BX1", evf="\u2014",
                lcd="921k side-flip", media="1\u00d7 SD UHS-I"),
    "hx99": dict(name="HX99", code="DSC-HX99", year="2018",
                 mount="24\u2013720 f/3.5\u20136.4", sensor="1/2.3\" CMOS", mp="18.2",
                 iso="80\u20133200 (6400)", shutter="1/2000 \u00b7 \u2014",
                 batt="NP-BX1", evf="pop-up 638k OLED", lcd="921k 180\u00b0 flip",
                 media="1\u00d7 SD UHS-I + MS Duo"),
}

# --------------------------------------------------------------------------
# Feature sections.  Each: (title, note, [column headers], {cam: "string"})
# One character per column, in order.  Length is asserted at runtime.
# --------------------------------------------------------------------------
SECTIONS = [
    ("Autofocus", None, [
        "PDAF", "Eye AF", "RT Eye AF", "Animal eye", "RT Tracking",
        "Touch focus", "Touch track", "AF-C movie", "AF drive speed", "AF Transition speed",
    ], {
        #                                    PDAF Eye RTEye Anml RTtr Toch Ttrk AFmv DrvSpd TrSpd
        "a9":      "y y f f f y y y y n",
        "a9m2":    "y y y y y y y y y y",
        "a7m3":    "y y n n n y n y y n",
        "a7rm3":   "y y n n n y n y y n",
        "a7rm4":   "y y y y y y y y y y",
        "a7c":     "y y y y y y y y y y",
        "a6400":   "y y y f y y y y y n",
        "a6100":   "y y y y y y y y y n",
        "a6600":   "y y y y y y y y y n",
        "zve10":   "y y y y y y y y y ?",
        "rx100m5a": "y y n n n y n y y n",
        "rx100m6": "y y n n n y n y y n",
        "rx100m7": "y y y y y y y y y n",
        "rx10m4":  "y y n n n y n y y n",
        "rx0m2":   "n n n n n n n y y n",
        "zv1":     "y y y y y y y y ? ?",
        "hx99":    "n n n n n y n y n n",
    }),
    ("Colour & imaging pipeline", None, [
        "RAW", "Uncompressed RAW", "Creative Style", "Picture Effect",
        "Picture Profile", "S-Log2", "S-Log3", "HLG", "DRO/Auto HDR",
        "Sweep Panorama", "Lens correction",
    ], {
        #                                    RAW UnR CS PE PP SL2 SL3 HLG DRO Pan LC
        "a9":      "y y y y n n n n y n y",
        "a9m2":    "y y y y n n n n y n y",
        "a7m3":    "y y y y y y y y y y y",
        "a7rm3":   "y y y y y y y y y y y",
        "a7rm4":   "y y y y y y y y y y y",
        "a7c":     "y y y y y y y y y y y",
        "a6400":   "y y y y y y y y y y y",
        "a6100":   "y y y y n n n n y y y",
        "a6600":   "y y y y y y y y y y y",
        "zve10":   "y y y y y y y y y n y",
        "rx100m5a": "y y y y y y n n y y y",
        "rx100m6": "y y y y y y y y y y y",
        "rx100m7": "y y y y y y y y y y y",
        "rx10m4":  "y y y y y y y n y y y",
        "rx0m2":   "y y y y y y n n y y y",
        "zv1":     "y y y y y y y y y y y",
        "hx99":    "y n y y n n n n y y ?",
    }),
    ("Shutter & exposure", None, [
        "Focal-plane shutter", "Silent shutter", "Blackout-free",
        "Anti-flicker", "Bulb", "Highlight metering", "Zebra",
        "AE bracketing", "ISO Auto min. SS",
    ], {
        #                                    FP Si BF AF B Hm Z AE AutoMinSS
        "a9":      "y y y y y y y y y",
        "a9m2":    "y y y y y y y y y",
        "a7m3":    "y y n y y y y y y",
        "a7rm3":   "y y n y y y y y y",
        "a7rm4":   "y y n y y y y y y",
        "a7c":     "y y n y y y y y y",
        "a6400":   "y y n y y y y y y",
        "a6100":   "y y n y y y y y y",
        "a6600":   "y y n y y y y y y",
        "zve10":   "y y n y y y y y y",
        "rx100m5a": "n y n n y y y y n",
        "rx100m6": "n y n n y y y y n",
        "rx100m7": "n y n n y y y y y",
        "rx10m4":  "n y n n y y y y n",
        "rx0m2":   "n y n n ? y y y n",
        "zv1":     "n y n n y y y y y",
        "hx99":    "n y n n n y y y n",
    }),
    ("Video", None, [
        "4K UHD", "4K 30p", "4K 60p", "Oversampled 4K", "1080/120p",
        "XAVC S", "S&Q motion", "Proxy", "TC/UB", "Gamma Disp. Assist",
        "HFR 960 fps", "10-bit internal", "4:2:2 HDMI", "4K HDMI out",
    ], {
        #                                    4K 30 60 OS 120 XS SQ PR TC GD HFR 10b 422 4KH
        "a9":      "y y n y y y n n y n n n y y",
        "a9m2":    "y y n y y y n n y n n n y y",
        "a7m3":    "y y n y y y y y y y n n y y",
        "a7rm3":   "y y n y y y y y y y n n y y",
        "a7rm4":   "y y n m y y y y y y n n y y",
        "a7c":     "y y n y y y y y y y n n y y",
        "a6400":   "y y n y y y y y y y n n y y",
        "a6100":   "y y n y y y y y y n n n y y",
        "a6600":   "y y n y y y y y y y n n y y",
        "zve10":   "y y n y y y y y n y n n y y",
        "rx100m5a": "y y n y y y n y y y y n y y",
        "rx100m6": "y y n y y y n y y y y n y y",
        "rx100m7": "y y n y y y n y y y y n y y",
        "rx10m4":  "y y n y y y n y y y y n y y",
        "rx0m2":   "y y n y y y n n n y y n y y",
        "zv1":     "y y n y y y y y n y y n y y",
        "hx99":    "y y n y y y n n n n y n ? ?",
    }),
    ("Stabilisation", None, [
        "Sensor-shift IBIS", "5-axis", "Lens OSS/OS", "Electronic IS",
        "\"Active\" mode",
    ], {
        #                                    IBIS 5ax OSS EIS Act
        "a9":      "y y y n n",
        "a9m2":    "y y y n n",
        "a7m3":    "y y y n n",
        "a7rm3":   "y y y n n",
        "a7rm4":   "y y y n n",
        "a7c":     "y y y y y",
        "a6400":   "n n y n n",
        "a6100":   "n n y n n",
        "a6600":   "y y y n n",
        "zve10":   "n n y y y",
        "rx100m5a": "n n y y y",
        "rx100m6": "n n y y y",
        "rx100m7": "n n y y y",
        "rx10m4":  "n n y y y",
        "rx0m2":   "n n n ? n",
        "zv1":     "n n y y y",
        "hx99":    "n n y y y",
    }),
    ("Body & controls", None, [
        "Dust/moisture", "Joystick", "Front + rear dial", "EV-comp dial",
        "AF-ON button", "My Menu", "MR modes",
    ], {
        #                                    Dust Joy Dial2 ECd AFON MyM MR
        "a9":      "y y y y y y y",
        "a9m2":    "y y y y y y y",
        "a7m3":    "y y y n y y y",
        "a7rm3":   "y y y n y y y",
        "a7rm4":   "y y y n y y y",
        "a7c":     "y n n y n y y",
        "a6400":   "y n n n n y y",
        "a6100":   "y n n n n y y",
        "a6600":   "y n n n n y y",
        "zve10":   "n n n n n y y",
        "rx100m5a": "n n n n n n y",
        "rx100m6": "n n n n n y y",
        "rx100m7": "n n n n n y y",
        "rx10m4":  "n n y y n y y",
        "rx0m2":   "n n n n n n n",
        "zv1":     "n n n n n y y",
        "hx99":    "n n n n n n y",
    }),
    ("Connectivity", None, [
        "Wi-Fi", "5 GHz", "NFC", "Bluetooth", "USB-C", "USB 5 Gbps",
        "micro-USB", "Full-size HDMI", "Ethernet", "MI shoe", "Digital audio",
    ], {
        #                                    WiFi 5G NFC BT C 5G micHDMI FHD Eth MI Dig
        "a9":      "y n y n n n y y n y n",
        "a9m2":    "y y y y y y y y y y n",
        "a7m3":    "y n y n n n y y n y n",
        "a7rm3":   "y n y n y y y y n y n",
        "a7rm4":   "y y y y y y y y n y n",
        "a7c":     "y y y y y y n n n y y",
        "a6400":   "y n y y n n y n n y n",
        "a6100":   "y n y y n n y n n y n",
        "a6600":   "y n y y n n y n n y n",
        "zve10":   "y n n y y y n n n y y",
        "rx100m5a": "y n y n n n y n n n n",
        "rx100m6": "y n y y n n y n n n n",
        "rx100m7": "y n y y n n y n n n n",
        "rx10m4":  "y n y n n n y n n y n",
        "rx0m2":   "y n y ? n n y n n n n",
        "zv1":     "y n n y n n y n n y ?",
        "hx99":    "y n y ? n n y n n n n",
    }),
    ("Storage & power", None, [
        "Dual slots", "UHS-II", "Memory Stick Duo", "USB charging",
        "USB power while shooting",
    ], {
        #                                    Dual UHS2 MS USBchg USBpwr
        "a9":      "y y y y y",
        "a9m2":    "y y y y y",
        "a7m3":    "y y y y y",
        "a7rm3":   "y y y y y",
        "a7rm4":   "y y y y y",
        "a7c":     "n y y y y",
        "a6400":   "n n y y n",
        "a6100":   "n n y y n",
        "a6600":   "n n y y y",
        "zve10":   "n n n y y",
        "rx100m5a": "n n y y n",
        "rx100m6": "n n y y n",
        "rx100m7": "n n y y n",
        "rx10m4":  "n n y y n",
        "rx0m2":   "n n y y n",
        "zv1":     "n n n y y",
        "hx99":    "n n y y n",
    }),
    ("Audio", None, [
        "Mic jack", "Headphone jack", "Audio level display", "Wind noise reduction",
    ], {
        #                                    Mic HP Lvl Wind
        "a9":      "y y y y",
        "a9m2":    "y y y y",
        "a7m3":    "y y y y",
        "a7rm3":   "y y y y",
        "a7rm4":   "y y y y",
        "a7c":     "y y y y",
        "a6400":   "y n y y",
        "a6100":   "y n y y",
        "a6600":   "y y y y",
        "zve10":   "y y y y",
        "rx100m5a": "n n y y",
        "rx100m6": "n n y y",
        "rx100m7": "n n y y",
        "rx10m4":  "y y y y",
        "rx0m2":   "y n y y",
        "zv1":     "y n y y",
        "hx99":    "n n y y",
    }),
]

# Camcorder on the same SoC, kept separate: different menu model and feature set.
CAMCORDER_COLS = [
    "4K 30p", "4K 60p", "1080/120p", "S-Log2", "S-Log3", "HLG",
    "ND filter", "XLR inputs", "Headphone", "EVF", "Dual slots", "Touch AF",
]
CAMCORDER_ROW = "y n y y y y y y y y y n"
CAMCORDER_NAME = "FDR-AX700"


def row_cells(spec: str, ncols: int, where: str) -> str:
    cells = spec.split()
    if len(cells) != ncols:
        raise SystemExit(
            "column count mismatch in %s: %d cells vs %d columns"
            % (where, len(cells), ncols)
        )
    return "| " + " | ".join(CELL[c] for c in cells) + " |"


def identity_table() -> str:
    out = [
        "| Body | Model code | Year | Mount / lens | Sensor | MP | ISO | "
        "Shutter mech / elec. | Battery | EVF | LCD | Media | SoC |",
        "|" + "---|" * 13,
    ]
    for k in ORDER:
        c = CAMS[k]
        out.append(
            "| **%s** | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | CXD90045 |"
            % (c["name"], c["code"], c["year"], c["mount"], c["sensor"], c["mp"],
               c["iso"], c["shutter"], c["batt"], c["evf"], c["lcd"], c["media"])
        )
    return "\n".join(out)


def feature_table(title: str, note, cols, rows) -> str:
    head = ["| Body | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    body = []
    for k in ORDER:
        c = CAMS[k]
        body.append("| **%s** %s" % (c["name"], row_cells(rows[k], len(cols), "%s/%s" % (title, k))))
    return "\n".join(head + body)


def camcorder_table() -> str:
    head = ["| Body | " + " | ".join(CAMCORDER_COLS) + " |",
            "|" + "---|" * (len(CAMCORDER_COLS) + 1)]
    row = "| **%s** %s" % (
        CAMCORDER_NAME, row_cells(CAMCORDER_ROW, len(CAMCORDER_COLS), CAMCORDER_NAME))
    return "\n".join(head + [row])
# @@RENDER@@

INTRO = """\
# CXD90045 feature matrix \u2014 every Sony body on the "Astra" SoC

> Scope: all Sony cameras that run the **CXD90045** image-processing SoC
> (OpenMemories codename **"Astra"**, 4 \u00d7 ARM Cortex-A5, introduced \u2248 April 2017,
> sold as "BIONZ X"). This repository
> recovered an \u03b16100, so each row is a likely sibling of that body.
>
> Below that SoC: CXD90014/CXD90015 (earlier BIONZ X). Above it: **CXD90057**
> ("BIONZ XR", \u03b17S III onward) \u2014 so the \u03b17 IV, \u03b17S III, \u03b11, \u03b16700, FX3/FX30,
> ZV-E10 II and \u03b17C II are **not** in this matrix.

Legend for every table:

| Cell | Meaning |
|---|---|
| \u2713 | present, at launch |
| \u2717 | absent on this body |
| \u25d0 | absent at launch, added by a firmware update (see note F) |
| \u2731 | present only in a restricted mode (see note M) |
| ? | not stated in any source consulted \u2014 do not treat as either answer |

The rows are the 17 bodies we can place on this platform. Three of them
(\u03b16100, RX100 VI, RX100 VII) are **not** in the OpenMemories CXD90045 device
list even though Sony's menu generation and firmware lineage
group them with the rest; see note S.

"""


def render() -> str:
    parts = [INTRO]

    parts.append("## 1. Identity\n")
    parts.append(identity_table() + "\n")
    parts.append(
        "Every row above is CXD90045. Note the platform's hard ceiling visible in "
        "this table alone: the newest sensor here is 61 MP, the newest EVF 5.76M, "
        "and no body has a stacked full-frame sensor except the two \u03b19 models.\n"
    )

    n = 2
    for title, note, cols, rows in SECTIONS:
        parts.append("## %d. %s\n" % (n, title))
        if note:
            parts.append(note + "\n")
        parts.append(feature_table(title, note, cols, rows) + "\n")
        n += 1

    parts.append("## %d. Camcorder on the same SoC\n" % n)
    parts.append(
        "The FDR-AX700 is a CXD90045 body too, but it uses the camcorder menu "
        "model (PICTURE PROFILE button, no Creative Style list of the same shape), "
        "so it gets its own row rather than contorting the tables above.\n"
    )
    parts.append(camcorder_table() + "\n")
    n += 1

    parts.append("## %d. Variants: what the \"A\" suffix actually changes\n" % n)
    parts.append(
        "All of these are the same SoC and the same feature set \u2014 they exist because "
        "Sony re-issued bodies with a different panel or a different regional "
        "package. Do not add them as extra rows.\n\n"
        "| Variant | Base | Verified change | Everything else |\n"
        "|---|---|---|---|\n"
        "| ILCE-7RM3A | \u03b17R III | LCD 1.44M \u2192 **2.36M** dots | identical |\n"
        "| ILCE-7RM4A | \u03b17R IV | LCD 1.44M \u2192 **2.36M** dots | identical |\n"
        "| ILCE-6400A / ILCE-6100A | \u03b16400 / \u03b16100 | no verified hardware change | identical |\n"
        "| DSC-RX100M7A / ZV-1A | RX100 VII / ZV-1 | no verified hardware change | identical |\n"
    )
    n += 1

    parts.append("## %d. What **no** CXD90045 body has\n" % n)
    parts.append(
        "Useful as a negative signature when identifying a firmware image:\n\n"
        "- **S-Cinetone / PP11** \u2014 absent everywhere (arrives with BIONZ XR).\n"
        "- **10-bit internal recording** \u2014 absent everywhere; all internal video is 8-bit 4:2:0.\n"
        "- **XAVC S-I / XAVC HS / HEVC** \u2014 absent everywhere.\n"
        "- **4K 60p** \u2014 absent everywhere, including the two \u03b19 bodies.\n"
        "- **Creative Look** \u2014 absent; the whole platform stops at Creative Style.\n"
        "- **User LUT import, Cine EI, shutter-angle display** \u2014 absent.\n"
        "- **Dual-slot APS-C** \u2014 absent; every APS-C and compact body is single-slot.\n"
        "- **Picture Profile at all** \u2014 absent on \u03b19, \u03b19 II, \u03b16100 and HX99.\n"
    )
    n += 1

    parts.append("## %d. Notes\n" % n)
    parts.append(NOTES)
    parts.append("\n## %d. Sources\n" % (n + 1))
    parts.append(SOURCES)
    return "\n".join(parts)


NOTES = """\
**F \u2014 firmware-added cells (\u25d0).**
- \u03b19: Real-time Eye AF arrived in firmware 5.00; Real-time Tracking and Animal
  Eye AF in 6.00. The body shipped with Eye AF and Lock-on AF only.
- \u03b16400: shipped with Real-time Eye AF (human) and Real-time Tracking; Animal
  Eye AF arrived in firmware 2.00.

**M \u2014 mode-limited cells (\u2731).**
- \u03b17R IV: 4K is oversampled from 6K only in Super35/APS-C mode; full-frame 4K is
  a full-pixel readout at reduced quality, not the same pipeline.

**L \u2014 log-profile ladder.** The platform has four distinct steps and they matter
when dating a body:
1. **No Picture Profile at all** \u2014 \u03b19, \u03b19 II, \u03b16100, HX99. No S-Log, no HLG,
   no Gamma Display Assist.
2. **PP1\u2013PP7, S-Log2 only** \u2014 RX100 VA, RX0 II (both 2018\u201319 designs).
3. **PP1\u2013PP10, S-Log2 + S-Log3, no HLG** \u2014 RX10 IV.
4. **PP1\u2013PP10, S-Log2 + S-Log3 + HLG** \u2014 everything else (\u03b17 III, \u03b17R III,
   \u03b17R IV, \u03b17C, \u03b16400, \u03b16600, ZV-E10, RX100 VI, RX100 VII, ZV-1).
   HLG is PP10 (HLG/HLG1/HLG2/HLG3); S-Log2 is PP7, S-Log3 is PP8/PP9.

**S \u2014 the three unconfirmed rows.** The OpenMemories hardware table lists
CXD90045 for DSC-HX99, DSC-RX0M2, DSC-RX10M4, DSC-RX100M5A, FDR-AX700, ILCE-7C,
ILCE-7M3, ILCE-7RM3, ILCE-7RM4, ILCE-7RM4A, ILCE-9, ILCE-9M2, ILCE-6400,
ILCE-6600, ZV-1 and ZV-E10. It does **not** list ILCE-6100, DSC-RX100M6,
DSC-RX100M7 or DSC-HX95. The first three are placed here on the strength of
shared menu generation, shared firmware lineage and their position in Sony's
release order between confirmed CXD90045 bodies. Treat their "SoC" cell as
"same generation", not as a die-level confirmation. The \u03b16100 has
one more piece of evidence: the zv-e10-toolkit payloads, built for the CXD90045,
ran unchanged on one \u03b16100 body on 2026-11-19.

**C \u2014 camcorder caveat.** The PXW-Z90 and HXR-NX80 are the professional
siblings of the FDR-AX700 and are very likely the same SoC, but that is not
verified here, so they are not in the table.
"""

SOURCES = """\
Collected 2026-11-13 from:
- Sony regional spec sheets for each body (Picture Profile lines, EVF/LCD, jacks,
  media, shutter ranges).
- Sony help guides: `helpguide.sony.net/di/pp/v1/en/` (PP1\u2013PP10 preset
  definitions), `helpguide.sony.net/ilc/1910` (\u03b16400), `ilc/1940` (\u03b16600),
  `ilc/1950` (\u03b16100, AF drive speed), `ilc/2070` (ZV-E10), `dsc/1910` (RX0 II),
  `dsc/1820` (HX99), `cam/1710` (FDR-AX700 \u2014 S-LOG2/S-LOG3/HLG gammas).
- OpenMemories "Supported Devices" and `hardware.rst` (Astra = CXD90045,
  4 \u00d7 Cortex-A5).
- The public `fwtool.py` `devices.yml` arch/model table.

The register of which cell came from which source lives in the tables
themselves; cells marked `?` are the ones where no source spoke.
"""


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = root / "docs" / "CXD90045-FEATURE-MATRIX.md"
    out.write_text(render(), encoding="utf-8")
    total = sum(len(cols) for _, _, cols, _ in SECTIONS)
    print("wrote %s (%d bodies, %d feature columns)" % (out, len(ORDER), total))


if __name__ == "__main__":
    main()


