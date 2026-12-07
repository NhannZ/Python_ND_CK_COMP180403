# Checklist kiểm thử trên máy nhóm
Các bước dưới đây là kịch bản cần thực hiện, chưa ghi nhận PASS giao diện.

| ID | Thao tác | Mong đợi |
|---|---|---|
| UI01 | Chạy run.py, mở web | API /health ok, đủ 10 trang, không lỗi |
| UI02 | Mở dashboard DB trống | 0 VND, không chia 0, thông báo chưa có dữ liệu |
| UI03 | Tạo khoản chi 50.000 và khoản thu 1.000.000 cùng tháng | Tổng thu 1.000.000, chi 50.000, ròng 950.000 nếu DB trống |
| UI04 | Sửa khoản chi 70.000 | Tổng chi 70.000; ròng 930.000 |
| UI05 | Tìm và lọc giao dịch | Đúng loại, ngày, từ khóa; sắp xếp đúng |
| UI06 | Xóa có xác nhận | Chỉ bản ghi được chọn mất; không còn tính trong thống kê |
| UI07 | Tạo danh mục rồi sửa, ngừng dùng | Danh mục mới xuất hiện; danh mục ngừng không thể thêm mới |
| UI08 | Thử xóa danh mục đang dùng | Thông báo lỗi, lịch sử còn nguyên |
| UI09 | Tạo ngân sách 100.000, chi 85.000 rồi 120.000 | Sắp hết và vượt hạn mức; tạo trùng bị từ chối |
| UI10 | Trang ngày/tháng/danh mục/xu hướng | Các tổng khớp cùng phạm vi dữ liệu; tháng trước 0 => — |
| UI11 | Nhập DEMO chuẩn | 64 dòng, hiện riêng trong chế độ DEMO, nhập lặp bị từ chối |
| UI12 | Nhập file sai ngày, thiếu cột, tiền âm | Báo lỗi, không ghi dữ liệu |
| UI13 | Nhập XLSX/CSV thực tế ẩn danh | Có mô tả nguồn; số liệu đối chiếu file gốc |
| UI14 | Xuất CSV, XLSX, HTML | File mở được; số liệu khớp; HTML in/Lưu PDF được |
| UI15 | Dừng API rồi tải lại web | Có cảnh báo kết nối và lệnh khởi động |
| UI16 | Dừng cả hai, chạy lại | Dữ liệu giữ nguyên |
| UI17 | Trình duyệt 1366x768 và chiều rộng nhỏ | Không có nội dung bị che; thử Chrome/Edge |

Ghi ngày kiểm thử, người thực hiện, kết quả thực tế, Pass/Fail, ảnh minh chứng và lỗi nếu có. Không điền Pass khi chưa thực hiện.
