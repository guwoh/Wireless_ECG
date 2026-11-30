# BNO085 + TT bench firmware — 2026-11-30
Independent bench target; V1.3 TX/RX remain unchanged. No ECG or human electrodes.
Uses Adafruit BNO08x SH-2 calibrated accelerometer and gyro (m/s², rad/s), plus native game rotation vector. The TT INAV InavCore is called directly with acceleration converted to cm/s²; no fake sensor ID or raw counts. This uses the TT AHRS core and its internal weighting/filtering, NOT the entire TT calibration/PT1/biquad/Kalman pipeline. BNO calibrated data is already processed by SH-2. Native and TT outputs are six-axis; no absolute yaw. Start stationary; axis mapping and quaternion convention require validation.
SPI GPIO18/19/23; CS27 INT26 RESET25; ADC CS33 held high. Verify module straps and wiring before use. Requested 100 Hz per report, pair timestamps within 5 ms, discard older unpaired report, reset fusion after >50 ms gap, reject duplicate/backward and nonfinite input. Timestamp from BNO report, not synchronized to ECG yet. Native output independent timestamp. TT output resets reference after gap or device reset.
Serial 460800: native,t_us,qw,qx,qy,qz; tt,gyro_us,acc_us,qw,qx,qy,qz,ax,ay,az,gx,gy,gz. Diagnostic lines start #. No GUI/protocol integration.
Dependency TT local checkout commit a3918402215189e49382d531119337ddd3f8d0e3 (verify before building; symlink not immutable), GPL-3.0-or-later, INAV 9.0.1; preserve upstream notices/licenses and corresponding source if distributing. Adafruit BNO08x 1.2.5 candidate dependency; platformio.ini uses esp32dev, Arduino core via Espressif32 6.6.0. Neither dependency resolution nor MCU compilation verified.
Run from this directory: pio run -e esp32dev (no upload until verified wiring). Host regression test from project root:
```sh
TT=/home/guwoh/Documents/EDABK/BioDevice/repositories/IMU-Library-by-TT/src
g++ -std=c++11 -O2 -I "$TT" firmware/bno_tt/test_fusion.cpp "$TT"/ttimu/detail/InavCore.cpp "$TT"/ttimu/detail/InavMath.cpp "$TT"/ttimu/detail/InavStartup.cpp -o /tmp/do_an_2_bno_tt_test
/tmp/do_an_2_bno_tt_test
```
Host test PASS on Xiaoxin 2026-11-30: stationary, yaw 90 degrees, duplicate timestamp, gap reset, NaN. Existing Python 19/19 PASS. TT git status clean main...origin/main. No actual BNO readings, timing, CPU, drift, firmware build or flash verified. Next: install/locate toolchain, compile, check report API and dependency version, test SPI/axes/timestamps on hardware, add readiness/stationary and report loss diagnostics, compare native vs TT, integrate shared SPI with ADC priority and V1.3 packet metadata.
