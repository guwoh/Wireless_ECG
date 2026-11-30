# V1.3 software handover — 2026-11-29
Hardware/module selection and PCB are user-owned. See hardware/SCHEMATIC_V1_3_REVIEW.md and BOM_V1_3.csv. Module carrier architecture; exact modules pending.
## Implemented
protocol_v13.py and firmware/v13_common/frame.h: WE magic, kind u8, flags u8 (bit1 synthetic), seq u32, device tick us u32, payload length u16, payload, CRC32 IEEE u32. Little endian. ECG rows 4 signed int32 (raw1/raw2/filtered1/filtered2), IMU 9 signed int16 (units pending), power <BHhHHHB. Maximum 250 bytes. ECG seq indexes first sample, tick first sample; IMU/power seq associated ECG index. Tick wraps ~71min. No version byte; separate UUID and magic identify V1.3.
firmware/v13_transmitter: synthetic only, compile-time USE_BLE, RATE default 500; 10 ECG rows/frame, BLE MTU 247 requested (actual >=181 needed for ECG notification), ESP-NOW channel 1 broadcast bench only. No real ADC/IMU or gauge integration. Demo LPF illustrative, not validated DSP. Receiver forwards binary via USB serial 460800. Core 2.x target, not built. Before real use replace broadcast with authorized peer, validate MTU, queue drops and radio error handling, use authenticated/encrypted transport as appropriate.
app_v13.py: Tkinter four ECG plots, IMU and battery text, CSV, serial/BLE/demo. Install bleak and pyserial in venv; run python3 app_v13.py then Demo. GUI smoke not performed; old app.py preserved. Demo host IMU rate differs from firmware, no calibrated units. CSV values tuple, frame timestamp shared by batch; sample timestamps need reconstruction with rate metadata. No PSD/replay or full power dashboard migration yet.
## Verification
python3 -B -m unittest discover -v: 19 tests passed (5 new protocol tests). Arduino CLI and pio not found on inspected PATH; no firmware build/flash. No hardware or real wireless validation.
## Next steps
1. Confirm exact ADS131M02 module schematic, clock, DRDY, analog range and SPI settings; implement register initialization, CRC/status, signed 24-bit conversion and DRDY acquisition.
2. Confirm BNO085 module and SH-2 library, raw report IDs, units and ODR; integrate BQ27441 existing read-only driver after cell commissioning. Separate acquisition and radio queues; shared SPI arbitration and latency tests.
3. Validate 250/500/1000 SPS, filter coefficients and decimation; add rate metadata and independent IMU sequence. Implement runtime radio switching with session reset, MTU negotiation, fragmentation or smaller packets, loss counters.
4. Port original GUI power dashboard, plots, PSD, recording/replay and stale data handling; run GUI smoke and cross-language golden vectors.
5. Bench simulator only until dual RLD and electrical safety review. No human electrodes during USB/charging/debug.
