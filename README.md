# Wireless ECG Studio — Đồ án 2

Research prototype for wireless dual-channel ECG and synchronized motion acquisition using ESP32. Independent coursework project; not part of EDABK BioDevice.

[Tiếng Việt](README.vi.md)

**Status: V1.3 hardware baseline / native ESP-IDF IMU bench build.** Not a medical device; no human testing authorized by this prototype.

## Architecture (target)
```mermaid
flowchart LR
  A[Two SEN0213 ECG modules] --> B[ADS131M02]
  B --> C[ESP32 transmitter]
  D[BNO085] --> C
  E[BQ27441] --> C
  C -->|BLE| F[Desktop]
  C -->|ESP-NOW| G[ESP32 receiver]
  G -->|Serial| F
```

| Area | Status |
| --- | --- |
| Hardware V1.3 | Proposed BOM and schematic review; PCB and safety review pending |
| BNO085 + TT / INAV | ESP-IDF 5.3.5 bench build passed, no hardware validation |
| ECG, power, transport | V1.3 synthetic Arduino prototype; native ESP-IDF migration pending |
| Desktop | Tkinter prototype; PySide6/PyQtGraph adaptation planned |
| ECG–IMU synchronization | Planned, not measured |

## Quick start — desktop demo

Linux with Python 3, Tkinter and a graphical session:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt pyserial
.venv/bin/python app_v13.py
```

Select **Demo** in the window for synthetic signals. Serial and BLE interfaces are prototypes; not hardware validated.

Run protocol and regression tests:

```sh
python3 -B -m unittest discover -v
```

## Native ESP-IDF bench firmware

Use ESP-IDF 5.3.5 and a local authorized checkout of IMU-Library-by-TT v0.1.5 at commit `a3918402215189e49382d531119337ddd3f8d0e3`. The project fetches CEVA SH-2 at a pinned commit; TT is not vendored. Set TT_SRC to the actual source directory.

```sh
source /path/to/esp-idf/export.sh
cd firmware/bno_tt_idf
idf.py -DIDF_TARGET=esp32 -DTT_SRC=/path/to/IMU-Library-by-TT/src build
idf.py size
```

See [bench firmware documentation](firmware/bno_tt_idf/README.md) for wiring, dependency provenance and verified build results. This is a separate IMU bench target, not the complete ECG transmitter.

## Project map

- [Hardware V1.3 review](hardware/SCHEMATIC_V1_3_REVIEW.md) and [BOM](hardware/BOM_V1_3.csv)
- [V1.3 software handover](documents/SOFTWARE_V1_3_HANDOVER.md)
- [Validation plan](documents/VALIDATION.md)
- [Desktop UI design](documents/UI_DESIGN.md)
- [Legacy V1 documentation](documents/LEGACY_V1_README.md)

## Validation evidence

The 30 November 2026 handoff recorded 19 passing host Python tests and a successful native ESP-IDF IMU bench build (211,760-byte application image). These are software/build results only. No flashed-board BNO085 validation, synchronized physiological measurement or electrical safety qualification has been established. The desktop Demo uses synthetic signals, not patient recordings. See the [validation plan](documents/VALIDATION.md) and [IMU bench guide](firmware/bno_tt_idf/README.md).

## Next milestone — native acquisition bench

- [ ] Verify the BNO085 on physical hardware without human connection.
- [ ] Integrate native ESP-IDF ECG/IMU acquisition, timestamping and transport.
- [ ] Validate sequence continuity, timestamp alignment, sample rates and packet loss using synthetic or isolated bench signals.
- [ ] Demonstrate live plots and recording with a documented test setup.
- [ ] Complete PCB and electrical safety review before considering human connection.

A milestone is complete only with reproducible test steps, firmware revision and recorded bench results. No clinical claims or identifiable data are published.

## Safety and third-party code

Bench simulator only. Never connect electrodes to a person during charging or mains-referenced debugging. Dual RLD and electrical safety require review before human connection.

Project-wide license has not been selected. TT / INAV components are GPL-3.0-or-later; comply with upstream notices and corresponding-source requirements when distributing combined firmware. CEVA SH-2 is separately licensed; consult its NOTICE.txt. The packaged EDABK_ECG reference app is excluded from Git; reuse of its implementation requires authorization. Do not commit recordings, identifiable participant information, credentials or local binary build outputs.
