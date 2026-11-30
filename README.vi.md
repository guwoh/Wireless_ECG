# Wireless ECG Studio

[English](README.md)

Đồ án cá nhân nghiên cứu thu ECG hai kênh và IMU đồng bộ qua ESP32. V1.3 là thiết kế mục tiêu; firmware ESP-IDF IMU bench đã build, chưa xác minh board thật. App có chế độ demo tín hiệu tổng hợp.

## Tái lập và trạng thái
Xem [hướng dẫn demo](README.md#quick-start--desktop-demo), [firmware bench](firmware/bno_tt_idf/README.md), [kế hoạch kiểm chứng](documents/VALIDATION.md) và [BOM](hardware/BOM_V1_3.csv).

## Cột mốc tiếp theo
Xác minh BNO085 trên bench, tích hợp thu và truyền dữ liệu native, kiểm tra timestamp và mất gói, trình diễn GUI. Chỉ dùng tín hiệu bench/tổng hợp; chưa được nối điện cực vào người, chưa đạt an toàn y tế. Không công khai bản ghi cá nhân hoặc phần mềm tham khảo không có quyền. Giấy phép dự án chưa được chọn; tuân thủ dependency upstream.
