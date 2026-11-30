# BNO085 + TT — native ESP-IDF bench firmware
2026-11-30. Preferred replacement for the Arduino/PlatformIO bench in ../bno_tt; V1.3 ECG TX/RX remain unchanged. No Arduino or PlatformIO in this target.
## Build
```sh
source /path/to/esp-idf/export.sh
# From the repository root:
cd firmware/bno_tt_idf
idf.py -DIDF_TARGET=esp32 -DTT_SRC=/path/to/IMU-Library-by-TT/src build
idf.py size
```
Verified Xiaoxin ESP-IDF 5.3.5, GCC 13.2.0. Build PASS, app binary 0x33b30 = 211760 bytes, partition 1 MiB, 80% free; IRAM 60422/131072, DRAM 16828/180736 static. ELF includes sh2_open, sh2_service and ttimu::detail::InavCore::step. Outputs build/bno_tt_idf.bin, build/bno_tt_idf.elf, build/bootloader/bootloader.bin, build/partition_table/partition-table.bin and build/flash_args. Build default flash configuration 2MB; verify actual module before flashing. No flash performed.
CMake fetches CEVA SH-2 at b514b1e2586ddc195e553dac89fc94c637b25298 into build/_deps/sh2-src; NOTICE.txt there. TT source path configurable via TT_SRC; tested checkout a3918402215189e49382d531119337ddd3f8d0e3, upstream untouched. Shared fusion.h in ../bno_tt is native C++ and does not use Arduino. TT GPL-3.0-or-later: retain license, notices and corresponding source on distribution; review CEVA NOTICE.txt terms.
## Bench wiring
SPI2_HOST, mode 3, 2MHz candidate, MOSI23 MISO19 SCLK18 CS27 INT26 RST25; ADC CS33 high. Verify exact module SPI straps, electrical levels, pinout and power before connection. No electrodes or human connection. Single task owns SPI and SH-2. GPIO INT polled, not ISR timestamp; two CS transactions for header and full packet, following BNO08x reference driver behavior. No real sensor transaction validated.
Requested reports 100Hz each for calibrated acc, calibrated gyro and native Game Rotation Vector. Pair timestamps within 5ms; TT uses actual delta, resets on gaps >50ms. AHRS core only, not full TT calibration/filter/Kalman pipeline. Start stationary; both outputs 6-axis relative heading; compare after frame/zero convention alignment. UART console 460800; output tt and native records per ../bno_tt/README.md, diagnostic counts every second. Report timestamps derived from SH-2 with polling capture, not synchronized to ECG. UART logging may influence timing; no CPU/latency/ODR measurement yet.
## Next
Verify hardware SPI handshake and startup, actual report intervals, reset recovery, timestamp alignment, axis sign/frames, gap behavior and power/CPU. Move to interrupt capture, acquisition queues and independent radio/serial tasks for final ECG system. Native ESP-IDF conversion of TX/RX/ADC/gauge/BLE/ESP-NOW still pending. Do not claim complete integrated firmware or medical validation.
