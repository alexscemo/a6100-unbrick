# CXD90045 feature matrix — every Sony body on the "Astra" SoC

> Scope: all Sony cameras that run the **CXD90045** image-processing SoC
> (OpenMemories codename **"Astra"**, 4 × ARM Cortex-A5, introduced ≈ April 2017,
> sold as "BIONZ X"). This repository
> recovered an α6100, so each row is a likely sibling of that body.
>
> Below that SoC: CXD90014/CXD90015 (earlier BIONZ X). Above it: **CXD90057**
> ("BIONZ XR", α7S III onward) — so the α7 IV, α7S III, α1, α6700, FX3/FX30,
> ZV-E10 II and α7C II are **not** in this matrix.

Legend for every table:

| Cell | Meaning |
|---|---|
| ✓ | present, at launch |
| ✗ | absent on this body |
| ◐ | absent at launch, added by a firmware update (see note F) |
| ✱ | present only in a restricted mode (see note M) |
| ? | not stated in any source consulted — do not treat as either answer |

The rows are the 17 bodies we can place on this platform. Three of them
(α6100, RX100 VI, RX100 VII) are **not** in the OpenMemories CXD90045 device
list even though Sony's menu generation and firmware lineage
group them with the rest; see note S.


## 1. Identity

| Body | Model code | Year | Mount / lens | Sensor | MP | ISO | Shutter mech / elec. | Battery | EVF | LCD | Media | SoC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **α9** | ILCE-9 | 2017 | E | FF stacked CMOS | 24.2 | 100–51200 (50–204800) | 1/8000 · 1/32000 | NP-FZ100 | 3.69M OLED 0.78× | 1.44M 3" tilt | 2× SD, both UHS-II | CXD90045 |
| **α9 II** | ILCE-9M2 | 2019 | E | FF stacked CMOS | 24.2 | 100–51200 (50–204800) | 1/8000 · 1/32000 | NP-FZ100 | 3.69M OLED 0.78× | 1.44M 3" tilt | 2× SD, both UHS-II | CXD90045 |
| **α7 III** | ILCE-7M3 | 2018 | E | FF BSI CMOS | 24.2 | 100–51200 (50–204800) | 1/8000 · 1/8000 | NP-FZ100 | 2.36M OLED 0.78× | 921k 3" tilt | SD UHS-II + SD UHS-I | CXD90045 |
| **α7R III** | ILCE-7RM3 | 2017 | E | FF BSI CMOS | 42.4 | 100–32000 (50–102400) | 1/8000 · 1/8000 | NP-FZ100 | 3.69M OLED 0.78× | 1.44M 3" tilt | SD UHS-II + SD UHS-I | CXD90045 |
| **α7R IV** | ILCE-7RM4 | 2019 | E | FF BSI CMOS | 61.0 | 100–32000 (50–102400) | 1/8000 · 1/8000 | NP-FZ100 | 5.76M OLED 0.78× | 1.44M 3" tilt | 2× SD, both UHS-II | CXD90045 |
| **α7C** | ILCE-7C | 2020 | E | FF BSI CMOS | 24.2 | 100–51200 (50–204800) | 1/4000 · 1/8000 | NP-FZ100 | 2.36M OLED 0.59× | 921k side-flip | 1× SD UHS-II | CXD90045 |
| **α6400** | ILCE-6400 | 2019 | E | APS-C BSI CMOS | 24.2 | 100–32000 (102400) | 1/4000 · 1/4000 | NP-FW50 | 2.36M OLED 0.70× | 921k 180° flip | 1× SD UHS-I | CXD90045 |
| **α6100** | ILCE-6100 | 2019 | E | APS-C BSI CMOS | 24.2 | 100–32000 (102400) | 1/4000 · 1/4000 | NP-FW50 | 1.44M OLED 0.70× | 921k 180° flip | 1× SD UHS-I | CXD90045 |
| **α6600** | ILCE-6600 | 2019 | E | APS-C BSI CMOS | 24.2 | 100–32000 (102400) | 1/4000 · 1/4000 | NP-FZ100 | 2.36M OLED 0.70× | 921k 180° flip | 1× SD UHS-I | CXD90045 |
| **ZV-E10** | ZV-E10 | 2021 | E | APS-C BSI CMOS | 24.2 | 100–32000 (102400) | 1/4000 · 1/4000 | NP-FW50 | — | 921k side-flip | 1× SD UHS-I | CXD90045 |
| **RX100 VA** | DSC-RX100M5A | 2018 | 24–70 f/1.8–2.8 | 1" stacked CMOS | 20.1 | 125–12800 | 1/2000 · 1/32000 | NP-BX1 | pop-up 2.36M 0.59× | 1.23M 3" tilt | 1× SD UHS-I + MS Duo | CXD90045 |
| **RX100 VI** | DSC-RX100M6 | 2018 | 24–200 f/2.8–4.5 | 1" stacked CMOS | 20.1 | 125–12800 | 1/2000 · 1/32000 | NP-BX1 | pop-up 2.36M 0.59× | 921k 3" tilt | 1× SD UHS-I + MS Duo | CXD90045 |
| **RX100 VII** | DSC-RX100M7 | 2019 | 24–200 f/2.8–4.5 | 1" stacked CMOS | 20.1 | 100–12800 | 1/2000 · 1/32000 | NP-BX1 | pop-up 2.36M 0.59× | 921k 3" tilt | 1× SD UHS-I + MS Duo | CXD90045 |
| **RX10 IV** | DSC-RX10M4 | 2017 | 24–600 f/2.4–4 | 1" stacked CMOS | 20.1 | 100–12800 | 1/2000 · 1/32000 | NP-FW50 | 2.36M OLED 0.70× | 1.44M 3" tilt | 1× SD UHS-I + MS Duo | CXD90045 |
| **RX0 II** | DSC-RX0M2 | 2019 | 24 mm f/4 fixed | 1" stacked CMOS | 15.3 | 125–12800 | — · 1/32000 | NP-BJ1 | — | 1.5" 230k tilt | 1× microSD UHS-I + MS Micro | CXD90045 |
| **ZV-1** | ZV-1 | 2020 | 24–70 f/1.8–2.8 | 1" stacked CMOS | 20.1 | 125–12800 | 1/2000 · 1/32000 | NP-BX1 | — | 921k side-flip | 1× SD UHS-I | CXD90045 |
| **HX99** | DSC-HX99 | 2018 | 24–720 f/3.5–6.4 | 1/2.3" CMOS | 18.2 | 80–3200 (6400) | 1/2000 · — | NP-BX1 | pop-up 638k OLED | 921k 180° flip | 1× SD UHS-I + MS Duo | CXD90045 |

Every row above is CXD90045. Note the platform's hard ceiling visible in this table alone: the newest sensor here is 61 MP, the newest EVF 5.76M, and no body has a stacked full-frame sensor except the two α9 models.

## 2. Autofocus

| Body | PDAF | Eye AF | RT Eye AF | Animal eye | RT Tracking | Touch focus | Touch track | AF-C movie | AF drive speed | AF Transition speed |
|---|---|---|---|---|---|---|---|---|---|---|
| **α9** | ✓ | ✓ | ◐ | ◐ | ◐ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **α9 II** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7 III** | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **α7R III** | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **α7R IV** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7C** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α6400** | ✓ | ✓ | ✓ | ◐ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **α6100** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **α6600** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **ZV-E10** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? |
| **RX100 VA** | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **RX100 VI** | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **RX100 VII** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **RX10 IV** | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ |
| **RX0 II** | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ |
| **ZV-1** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ? |
| **HX99** | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ |

## 3. Colour & imaging pipeline

| Body | RAW | Uncompressed RAW | Creative Style | Picture Effect | Picture Profile | S-Log2 | S-Log3 | HLG | DRO/Auto HDR | Sweep Panorama | Lens correction |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **α9** | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ |
| **α9 II** | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✓ |
| **α7 III** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7R III** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7R IV** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7C** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α6400** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α6100** | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ |
| **α6600** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **ZV-E10** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ |
| **RX100 VA** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ |
| **RX100 VI** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **RX100 VII** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **RX10 IV** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **RX0 II** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ |
| **ZV-1** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **HX99** | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ? |

## 4. Shutter & exposure

| Body | Focal-plane shutter | Silent shutter | Blackout-free | Anti-flicker | Bulb | Highlight metering | Zebra | AE bracketing | ISO Auto min. SS |
|---|---|---|---|---|---|---|---|---|---|
| **α9** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α9 II** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7 III** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7R III** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7R IV** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7C** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α6400** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α6100** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α6600** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **ZV-E10** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **RX100 VA** | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **RX100 VI** | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **RX100 VII** | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **RX10 IV** | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **RX0 II** | ✗ | ✓ | ✗ | ✗ | ? | ✓ | ✓ | ✓ | ✗ |
| **ZV-1** | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **HX99** | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ |

## 5. Video

| Body | 4K UHD | 4K 30p | 4K 60p | Oversampled 4K | 1080/120p | XAVC S | S&Q motion | Proxy | TC/UB | Gamma Disp. Assist | HFR 960 fps | 10-bit internal | 4:2:2 HDMI | 4K HDMI out |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **α9** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **α9 II** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **α7 III** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **α7R III** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **α7R IV** | ✓ | ✓ | ✗ | ✱ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **α7C** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **α6400** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **α6100** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **α6600** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **ZV-E10** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **RX100 VA** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ |
| **RX100 VI** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ |
| **RX100 VII** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ |
| **RX10 IV** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ |
| **RX0 II** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ |
| **ZV-1** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ |
| **HX99** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ? | ? |

## 6. Stabilisation

| Body | Sensor-shift IBIS | 5-axis | Lens OSS/OS | Electronic IS | "Active" mode |
|---|---|---|---|---|---|
| **α9** | ✓ | ✓ | ✓ | ✗ | ✗ |
| **α9 II** | ✓ | ✓ | ✓ | ✗ | ✗ |
| **α7 III** | ✓ | ✓ | ✓ | ✗ | ✗ |
| **α7R III** | ✓ | ✓ | ✓ | ✗ | ✗ |
| **α7R IV** | ✓ | ✓ | ✓ | ✗ | ✗ |
| **α7C** | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α6400** | ✗ | ✗ | ✓ | ✗ | ✗ |
| **α6100** | ✗ | ✗ | ✓ | ✗ | ✗ |
| **α6600** | ✓ | ✓ | ✓ | ✗ | ✗ |
| **ZV-E10** | ✗ | ✗ | ✓ | ✓ | ✓ |
| **RX100 VA** | ✗ | ✗ | ✓ | ✓ | ✓ |
| **RX100 VI** | ✗ | ✗ | ✓ | ✓ | ✓ |
| **RX100 VII** | ✗ | ✗ | ✓ | ✓ | ✓ |
| **RX10 IV** | ✗ | ✗ | ✓ | ✓ | ✓ |
| **RX0 II** | ✗ | ✗ | ✗ | ? | ✗ |
| **ZV-1** | ✗ | ✗ | ✓ | ✓ | ✓ |
| **HX99** | ✗ | ✗ | ✓ | ✓ | ✓ |

## 7. Body & controls

| Body | Dust/moisture | Joystick | Front + rear dial | EV-comp dial | AF-ON button | My Menu | MR modes |
|---|---|---|---|---|---|---|---|
| **α9** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α9 II** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7 III** | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **α7R III** | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **α7R IV** | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **α7C** | ✓ | ✗ | ✗ | ✓ | ✗ | ✓ | ✓ |
| **α6400** | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **α6100** | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **α6600** | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **ZV-E10** | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **RX100 VA** | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ |
| **RX100 VI** | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **RX100 VII** | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **RX10 IV** | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ |
| **RX0 II** | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| **ZV-1** | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **HX99** | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ |

## 8. Connectivity

| Body | Wi-Fi | 5 GHz | NFC | Bluetooth | USB-C | USB 5 Gbps | micro-USB | Full-size HDMI | Ethernet | MI shoe | Digital audio |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **α9** | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ✗ |
| **α9 II** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| **α7 III** | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ✗ |
| **α7R III** | ✓ | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ |
| **α7R IV** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ |
| **α7C** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **α6400** | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ |
| **α6100** | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ |
| **α6600** | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ |
| **ZV-E10** | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ |
| **RX100 VA** | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ |
| **RX100 VI** | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ |
| **RX100 VII** | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ |
| **RX10 IV** | ✓ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ |
| **RX0 II** | ✓ | ✗ | ✓ | ? | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ |
| **ZV-1** | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ | ? |
| **HX99** | ✓ | ✗ | ✓ | ? | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ |

## 9. Storage & power

| Body | Dual slots | UHS-II | Memory Stick Duo | USB charging | USB power while shooting |
|---|---|---|---|---|---|
| **α9** | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α9 II** | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7 III** | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7R III** | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7R IV** | ✓ | ✓ | ✓ | ✓ | ✓ |
| **α7C** | ✗ | ✓ | ✓ | ✓ | ✓ |
| **α6400** | ✗ | ✗ | ✓ | ✓ | ✗ |
| **α6100** | ✗ | ✗ | ✓ | ✓ | ✗ |
| **α6600** | ✗ | ✗ | ✓ | ✓ | ✓ |
| **ZV-E10** | ✗ | ✗ | ✗ | ✓ | ✓ |
| **RX100 VA** | ✗ | ✗ | ✓ | ✓ | ✗ |
| **RX100 VI** | ✗ | ✗ | ✓ | ✓ | ✗ |
| **RX100 VII** | ✗ | ✗ | ✓ | ✓ | ✗ |
| **RX10 IV** | ✗ | ✗ | ✓ | ✓ | ✗ |
| **RX0 II** | ✗ | ✗ | ✓ | ✓ | ✗ |
| **ZV-1** | ✗ | ✗ | ✗ | ✓ | ✓ |
| **HX99** | ✗ | ✗ | ✓ | ✓ | ✗ |

## 10. Audio

| Body | Mic jack | Headphone jack | Audio level display | Wind noise reduction |
|---|---|---|---|---|
| **α9** | ✓ | ✓ | ✓ | ✓ |
| **α9 II** | ✓ | ✓ | ✓ | ✓ |
| **α7 III** | ✓ | ✓ | ✓ | ✓ |
| **α7R III** | ✓ | ✓ | ✓ | ✓ |
| **α7R IV** | ✓ | ✓ | ✓ | ✓ |
| **α7C** | ✓ | ✓ | ✓ | ✓ |
| **α6400** | ✓ | ✗ | ✓ | ✓ |
| **α6100** | ✓ | ✗ | ✓ | ✓ |
| **α6600** | ✓ | ✓ | ✓ | ✓ |
| **ZV-E10** | ✓ | ✓ | ✓ | ✓ |
| **RX100 VA** | ✗ | ✗ | ✓ | ✓ |
| **RX100 VI** | ✗ | ✗ | ✓ | ✓ |
| **RX100 VII** | ✗ | ✗ | ✓ | ✓ |
| **RX10 IV** | ✓ | ✓ | ✓ | ✓ |
| **RX0 II** | ✓ | ✗ | ✓ | ✓ |
| **ZV-1** | ✓ | ✗ | ✓ | ✓ |
| **HX99** | ✗ | ✗ | ✓ | ✓ |

## 11. Camcorder on the same SoC

The FDR-AX700 is a CXD90045 body too, but it uses the camcorder menu model (PICTURE PROFILE button, no Creative Style list of the same shape), so it gets its own row rather than contorting the tables above.

| Body | 4K 30p | 4K 60p | 1080/120p | S-Log2 | S-Log3 | HLG | ND filter | XLR inputs | Headphone | EVF | Dual slots | Touch AF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **FDR-AX700** | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |

## 12. Variants: what the "A" suffix actually changes

All of these are the same SoC and the same feature set — they exist because Sony re-issued bodies with a different panel or a different regional package. Do not add them as extra rows.

| Variant | Base | Verified change | Everything else |
|---|---|---|---|
| ILCE-7RM3A | α7R III | LCD 1.44M → **2.36M** dots | identical |
| ILCE-7RM4A | α7R IV | LCD 1.44M → **2.36M** dots | identical |
| ILCE-6400A / ILCE-6100A | α6400 / α6100 | no verified hardware change | identical |
| DSC-RX100M7A / ZV-1A | RX100 VII / ZV-1 | no verified hardware change | identical |

## 13. What **no** CXD90045 body has

Useful as a negative signature when identifying a firmware image:

- **S-Cinetone / PP11** — absent everywhere (arrives with BIONZ XR).
- **10-bit internal recording** — absent everywhere; all internal video is 8-bit 4:2:0.
- **XAVC S-I / XAVC HS / HEVC** — absent everywhere.
- **4K 60p** — absent everywhere, including the two α9 bodies.
- **Creative Look** — absent; the whole platform stops at Creative Style.
- **User LUT import, Cine EI, shutter-angle display** — absent.
- **Dual-slot APS-C** — absent; every APS-C and compact body is single-slot.
- **Picture Profile at all** — absent on α9, α9 II, α6100 and HX99.

## 14. Notes

**F — firmware-added cells (◐).**
- α9: Real-time Eye AF arrived in firmware 5.00; Real-time Tracking and Animal
  Eye AF in 6.00. The body shipped with Eye AF and Lock-on AF only.
- α6400: shipped with Real-time Eye AF (human) and Real-time Tracking; Animal
  Eye AF arrived in firmware 2.00.

**M — mode-limited cells (✱).**
- α7R IV: 4K is oversampled from 6K only in Super35/APS-C mode; full-frame 4K is
  a full-pixel readout at reduced quality, not the same pipeline.

**L — log-profile ladder.** The platform has four distinct steps and they matter
when dating a body:
1. **No Picture Profile at all** — α9, α9 II, α6100, HX99. No S-Log, no HLG,
   no Gamma Display Assist.
2. **PP1–PP7, S-Log2 only** — RX100 VA, RX0 II (both 2018–19 designs).
3. **PP1–PP10, S-Log2 + S-Log3, no HLG** — RX10 IV.
4. **PP1–PP10, S-Log2 + S-Log3 + HLG** — everything else (α7 III, α7R III,
   α7R IV, α7C, α6400, α6600, ZV-E10, RX100 VI, RX100 VII, ZV-1).
   HLG is PP10 (HLG/HLG1/HLG2/HLG3); S-Log2 is PP7, S-Log3 is PP8/PP9.

**S — the three unconfirmed rows.** The OpenMemories hardware table lists
CXD90045 for DSC-HX99, DSC-RX0M2, DSC-RX10M4, DSC-RX100M5A, FDR-AX700, ILCE-7C,
ILCE-7M3, ILCE-7RM3, ILCE-7RM4, ILCE-7RM4A, ILCE-9, ILCE-9M2, ILCE-6400,
ILCE-6600, ZV-1 and ZV-E10. It does **not** list ILCE-6100, DSC-RX100M6,
DSC-RX100M7 or DSC-HX95. The first three are placed here on the strength of
shared menu generation, shared firmware lineage and their position in Sony's
release order between confirmed CXD90045 bodies. Treat their "SoC" cell as
"same generation", not as a die-level confirmation. The α6100 has
one more piece of evidence: the zv-e10-toolkit payloads, built for the CXD90045,
ran unchanged on one α6100 body on 2026-11-19.

**C — camcorder caveat.** The PXW-Z90 and HXR-NX80 are the professional
siblings of the FDR-AX700 and are very likely the same SoC, but that is not
verified here, so they are not in the table.


## 15. Sources

Collected 2026-11-13 from:
- Sony regional spec sheets for each body (Picture Profile lines, EVF/LCD, jacks,
  media, shutter ranges).
- Sony help guides: `helpguide.sony.net/di/pp/v1/en/` (PP1–PP10 preset
  definitions), `helpguide.sony.net/ilc/1910` (α6400), `ilc/1940` (α6600),
  `ilc/1950` (α6100, AF drive speed), `ilc/2070` (ZV-E10), `dsc/1910` (RX0 II),
  `dsc/1820` (HX99), `cam/1710` (FDR-AX700 — S-LOG2/S-LOG3/HLG gammas).
- OpenMemories "Supported Devices" and `hardware.rst` (Astra = CXD90045,
  4 × Cortex-A5).
- The public `fwtool.py` `devices.yml` arch/model table.

The register of which cell came from which source lives in the tables
themselves; cells marked `?` are the ones where no source spoke.
