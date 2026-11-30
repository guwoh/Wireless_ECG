# Đồ án 2 — Wireless ECG + IMU V1: Step 1 / phân tích
27/11/2026. Dự án học phần độc lập với EDABK-BioDevice. Mục tiêu 7 ngày tới 04/12/2026, PCB carrier trực tiếp, không có giai đoạn breadboard. Bản tham chiếu ảnh người dùng: ESP dev board bên trái, 2 AD8232 bên phải xếp dọc, jack hướng phải; thay dây nguồn/tín hiệu bằng kết nối PCB, thêm IMU, pin và nguồn. Giữ form; kích thước chưa đo.
## Khối ECG
DFRobot SEN0213: 35 x 22 mm mỗi module; VIN 3.3–6 V (5 V khuyến nghị), output 0–3.3 V, dòng <10 mA/module. Schematic V1.0: P1 pin 1 signal, 2 +5V, 3 GND; LDO XC6206P332MR. Mạch có RLD và ba điện cực RA/LA/RL. Không nối tùy tiện hai RLD vào người hoặc nối chung đầu ra drive. Topology điện cực bản cũ chưa biết; kiểm tra với ECG simulator trước. Thiết bị chưa kiểm định an toàn, không dùng trên người trước review an toàn điện; không kết nối USB/sạc/thiết bị nối lưới khi gắn điện cực. Pin không tự bảo đảm an toàn.
## MCU/ADC
Ảnh xác nhận ESP dev board, chưa xác minh mã module và pin pitch. Giả định code hiện tại classic ESP32 DevKit: GPIO34/35 ADC1; 21/22 I2C; không chốt footprint. Dải ADC không mặc nhiên 0–3.3V tuyến tính. Cần attenuation, hiệu chuẩn, kiểm tra clipping, noise radio và giải pháp scale/buffer nếu cần. ADC nội ưu tiên để giữ deadline; dự phòng footprint/connector ADC SPI ngoài >=1000 conversions/s tổng (ưu tiên simultaneous hoặc dư tốc độ); ADS1115 đơn 860 SPS không đủ 500 Hz x 2. Tốc độ 500 Hz/kênh là target, có thể giảm 250 Hz sau khi xác minh băng thông module và ứng dụng. ADC luân phiên không đồng thời tuyệt đối.
## IMU
6 trục raw accel/gyro, 100 Hz target, MPU6050 là giả định firmware chứ chưa chốt BOM. Đặt gần tâm board, định hướng trục rõ, xa cuộn cảm và điểm uốn. Dùng sample index/timestamp chung; độ lệch lấy mẫu, jitter phải đo. IMU chỉ đại diện chuyển động tại vị trí gắn, không đảm bảo loại được motion artifact.
## Nguồn
LiPo 1S có bảo vệ, sạc phù hợp dung lượng, công tắc, rail 5 V ổn định cho hai ECG và ESP DevKit nếu đúng chân VIN 5 V; IMU rail 3.3 V phù hợp module. Không cấp pin trực tiếp vào module rồi kỳ vọng rail 3.3 V ổn định cuối chu kỳ. Boost noise/ripple và dòng đỉnh ESP cần kiểm chứng, lọc/decoupling, plane GND liên tục, đường dòng switching tránh analog, antenna keepout cả PCB và pin. Thiết kế cấm đo khi sạc hoặc cắm USB; ưu tiên interlock phần cứng, review an toàn. Dung lượng dự kiến 500 mAh; ví dụ tải trung bình quy đổi về pin 100 mA, usable 80% => 4 h, chưa đo. Không coi 100 mA là kết quả thực.
## Fuel gauge — yêu cầu bổ sung V1
Bổ sung IC giám sát pin 1S, không thay charger/protection. MAX17048 ưu tiên nếu chỉ cần SOC, điện áp và tốc độ biến thiên SOC, không có đo dòng trực tiếp; không cần shunt. BQ27441-G1A là ứng viên nếu cần dòng, remaining capacity (mAh), công suất tính từ V*I và ước tính runtime theo tải; cần shunt 10 mΩ và cấu hình đúng cell. Chưa chốt IC, cần xác nhận nguồn mua, footprint, pin chemistry, BOM và datasheet. I2C dùng chung bus IMU nếu địa chỉ/logic tương thích; cập nhật ~1 Hz không chặn acquisition, hỗ trợ cờ dữ liệu lỗi/stale, low-battery alert. ESP gửi BLE Battery Service 0x180F / Battery Level 0x2A19 và telemetry mở rộng riêng cho voltage, current (nếu có), timestamp, validity; app Python hiển thị SOC, điện áp, cảnh báo, logging CSV và runtime ước tính khi đủ dữ liệu, không hiển thị giá trị giả khi mất kết nối. Cảnh báo 20%/10% là ngưỡng UI dự kiến, không thay bảo vệ phần cứng. AI không cần cho phép đọc SOC; phân tích xu hướng năng lượng có thể bổ sung sau. V1.1 đã triển khai driver read-only BQ27441-G1A (baseline), telemetry custom type 3 và app Power Management; chưa cấu hình cell thực tế, chưa build/flash. BLE Battery Service chuẩn chưa triển khai. Xem README.md và documents/VALIDATION.md.
Nguồn: https://www.analog.com/en/products/max17048.html ; https://www.ti.com/product/BQ27441-G1 .
## Firmware và app
Base đã có trong thư mục dự án; BLE packet 20 byte, 5 cặp ADC 12 bit/packet, 100 packet/s ECG + 100 packet/s IMU => 4 kB/s payload chưa tính overhead. Tốc độ thực, mất mẫu, latency, power chưa test. Demo mặc định. Firmware chưa build, app chỉ unit test codec/import. Core cài trên máy 3.3.11, baseline ghi 2.x nên phải kiểm tra tương thích. Dữ liệu raw counts, không phải mV điện cực. App cần timestamp, hiệu chuẩn, ghi CSV, PSD, R peak và phân tích IMU, không tuyên bố chẩn đoán.
## Gate trước PCB
1. Xác nhận mã ESP, số chân/pitch, kích thước thật và lỗ gá cả hai AD8232, pin và vỏ.
2. Xác nhận cấu hình điện cực/lead bản cũ và phương án RLD với người phụ trách an toàn; schematic review.
3. Chốt rail nguồn, charger, peak current, noise budget; ADC range và headroom, IMU, BOM có sẵn.
4. Layout ưu tiên 4 lớp nếu kịp gia công, GND liên tục, giữ antenna clearance, test points nguồn/ADC/I2C; ERC/DRC/footprint check trước Gerber.
5. Bench: nguồn độc lập, ECG simulator, sweep điện áp ADC, radio on/off, two-channel crosstalk, IMU rate and synchronization, packet loss, battery runtime, charger interlock. Không đo người trước validation an toàn.
## Nguồn chính
- https://wiki.dfrobot.com/sen0213/
- https://dfimg.dfrobot.com/nobody/wiki/08eba640f16e8666c564716893483adb.pdf (schematic đã xem)
- https://www.analog.com/en/products/ad8232.html
- https://ez.analog.com/amplifiers/a/documents/c/ad8232-faq/DO10160/the-ad8232-is-advertised-as-a-single-lead-solution-what-does-it-mean (search excerpt, full page unavailable)
- https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/adc/index.html
- https://edgeworker.ti.com/product/ADS1115
