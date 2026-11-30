# Wireless ECG V1.2 — schematic design review (2026-11-29)
NOT FOR FABRICATION OR HUMAN CONNECTION. Supersedes provisional BLE/MPU6050 assumptions for next revision only; existing firmware remains unchanged.

## User decisions
ESP32 DevKit V1 classic, two SEN0213 wired PH2.0 connectors, Lead I and head ECG, internal ADC, BNO085 nine-axis configurable ODR, ESP-NOW with separate USB receiver, 1000 mAh 1S battery (4h target), BQ27441, USB-C charge, shared 3.3V source, RAW and filtered streams, PC storage, two-layer compact carrier research prototype.

## Proposed net mapping (verify exact module footprints)
ECG1 OUT -> optional fitted divider 10k upper/20k lower -> GPIO34 ADC1; ECG2 same -> GPIO35. 100nF at each ADC input gives ~239 Hz pole with divider; not sufficient alone for anti-alias at 250 SPS; oversample then digitally decimate, verify module analog bandwidth and settling. Divider maps 3.3V to 2.2V; calibrate ADC at high attenuation. Each ECG connector GND, V_ECG, OUT; verify physical pin sequence against DFRobot schematic. V_ECG from shared rail through optional ferrite/0R and local 10uF/100nF. Module input spec 3.3–6V, 5V recommended, internal 3.3V LDO; dropout and RF noise must be tested.
BNO085 SPI: GPIO18 SCK, GPIO19 MISO, GPIO23 MOSI, GPIO27 CS, GPIO26 INT, GPIO25 RESET. PS0/PS1 high for SPI subject to module schematic, verify boot sequencing. BQ27441 I2C SDA21 SCL22, address 0x55, pullups to 3.3V per bus loading. Gauge reference circuit and Kelvin sense per TI; no unverified footprint.

## Power design
Protected 1S LiPo assumed 4.2V full charge. USB-C 5V sink with two independent 5.1k CC resistors, ESD/input protection, charger selected for cell rating, physical charge/run isolation and prevention of DevKit USB backfeed. Proposed 3.3V buck-boost >= 500mA, preferably 1A peak capability; feed DevKit 3V3 only after board-specific review of onboard regulator reverse current and USB isolation. No direct cell-to-3V3 connection. Separate filtered ECG branch from same rail. Continuous ground plane. Exact charger/ converter and gauge package not selected. 1000mAh at 3.7V, 80% usable and 85% conversion gives ~2.52Wh useful, 4h budget ~0.63W or 190mA at 3.3V. Illustrative 150mA rail load gives ~5.1h; 200mA ~3.8h. Measure actual radio duty and current.

## Data
ADC continuous acquisition above output rate, 250/500/1000 SPS modes, timestamp and sequence, two uint16 raw + two int16 scaled filtered = 8 bytes/sample pair or 8kB/s at 1kSPS. IMU nine int16 at 100Hz ~1.8kB/s before headers. ESP-NOW batch <=250 bytes for v1 compatibility, CRC/sequence, receiver serial >=460800 baud proposed. IMU requested rates subject to simultaneous SH-2 report support. RAW means ADC after module analog conditioning. No claim of diagnostic quality.

## Release gates
Do not tie RLD outputs. Dual active body feedback requires independent safety and stability review; even disconnected second RL needs validation. Only simulator/bench, no human-connected tests or USB-connected electrodes. Verify ADC range/noise/aliasing, actual BNO085 SKU and board pins, ESP32 DevKit variant/power topology, battery dimensions/charge rating, mechanical connector and mounting dimensions, current draw, schematic ERC and PCB DRC before release. No CAD schematic generated in this revision.

## Sources
https://wiki.dfrobot.com/sen0213/
https://dfimg.dfrobot.com/nobody/wiki/08eba640f16e8666c564716893483adb.pdf
https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32/schematic-checklist.html
https://learn.adafruit.com/adafruit-9-dof-orientation-imu-fusion-breakout-bno085/pinouts
TI BQ27441 reference design to verify before component selection.
