# Wireless ECG V1.3 — approved architecture, schematic review
2026-11-29. Supersedes V1.2 architecture. NOT FOR FABRICATION OR HUMAN CONNECTION.
User confirmed ADS131M02 only, separate analog/digital rails, BLE or ESP-NOW selectable (not concurrent). Retain classic ESP32 DevKit V1, two SEN0213 via cable connectors, Lead I and head ECG, BNO085, protected 1S 1000mAh, BQ27441, USB-C charging, 4h target, two-layer compact carrier, PC storage, raw and filtered, ECG 250/500/1000 SPS and configurable IMU rates.

## Proposed interfaces
Shared SPI GPIO18 SCLK, GPIO19 MISO, GPIO23 MOSI. BNO085 CS27 INT26 RESET25. ADS131M02 CS33 DRDY32 SYNC/RESET14; dedicated 8.192MHz clock candidate (verify clock/OSR table and startup). Independent CS pullups, SPI transaction settings per device, DRDY priority and bounded IMU transactions; verify shared bus MISO release. Gauge I2C SDA21 SCL22, 0x55. GPIO34/35 no longer ECG ADC. Verify exact DevKit and breakout pinout; BNO085 SPI straps per module. ADC reference internal, gain 1 baseline. ADC DVDD digital 3.3V, AVDD low-noise analog 3.3V.
ECG connector OUT/GND/5V filtered; exact pin order verify. ADC differential input conditioning mandatory: candidate matched divider/buffer and quiet bias, target differential +/-1.2V maximum at gain 1, with margin, verify absolute input/common-mode limits, source impedance, settling and noise against TI datasheet. Do not connect module OUT directly to ADC. Analog anti-alias RC and digital decimation to output rates; native 1kSPS or higher with exact clock/OSR verification. No component values frozen until input range and module output offset measured.

## Power
Protected 1S 4.2V cell, USB-C 5V sink CC1/CC2 independent 5.1k, ESD, charger current per cell rating, physical charge/run interlock, prevent DevKit USB backfeed. BQ27441 reference circuit Kelvin sense in all charge/discharge paths. Digital 3.3V buck-boost >=500mA, preferably 1A peak; board-specific DevKit 3V3 feed review. Separate analog branch: 5V boost filtered for SEN0213 (vendor recommended 5V); low-noise 3.3V LDO from analog 5V for ADC AVDD. Common continuous ground, controlled return paths; not medical isolation. Converter/LDO/charger exact parts pending.
Energy model 3.7Wh nominal, 80% usable, 85% aggregate conversion => 2.516Wh load energy, 4h load budget 629mW. Illustrative digital 130mA*3.3=429mW, ECG 20mA*5=100mW, ADC/clock/conditioning 10mA*3.3=33mW, total 562mW => 4.48h; analog LDO losses and quiescent currents must be included in measured efficiency; 4h not guaranteed.

## Data and firmware migration
Signed 24-bit ADC raw stored in int32, filtered int32 or float32, 16 bytes/sample pair at 1000SPS =16kB/s; IMU nine int16 100Hz =1.8kB/s before headers. BLE notifications with negotiated MTU and throughput validation, ESP-NOW <=250B payload for V1 compatibility, USB receiver >=460800 baud candidate. Sequence/timestamps, packet loss detection, selectable radio mode, no concurrent mode required. Existing BLE demo firmware unchanged. No CAD generated.

## Release gates
Exact DevKit/IMU/module connectors, ADC analog conditioning and clock, regulator/charger parts, cell rating, dual RLD stability and safety review. Never tie RLD outputs. Bench simulator only; no human connection, especially during USB charging/debug. ERC/DRC and fabrication review required.
References for verification: https://www.ti.com/lit/ds/symlink/ads131m02.pdf ; https://www.ti.com/product/BQ27441-G1 ; https://wiki.dfrobot.com/sen0213/ ; https://docs.espressif.com/projects/esp-idf/en/stable/esp32/ ; BNO085 exact module documentation.
