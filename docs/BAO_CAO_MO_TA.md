# Báo cáo mô tả đồ án cuối kỳ COMP1804
**Đề tài 4: Quản lý và phân tích chi tiêu cá nhân — FinTrack**

## 1. Bài toán và phạm vi
Người dùng cần ghi chép các khoản thu chi, phân loại theo mục đích và đánh giá việc sử dụng ngân sách. Ứng dụng cho phép thao tác qua trình duyệt, lưu dữ liệu lâu dài trong SQLite và tổng hợp theo thời gian. Phạm vi một người dùng, tiền VND, chạy cục bộ; không kết nối ngân hàng, không dự báo ML.

## 2. Dữ liệu
Giao dịch được nhập từ biểu mẫu hoặc CSV/XLSX. Các thuộc tính đầu vào gồm ngày, loại thu/chi, danh mục, số tiền, phương thức thanh toán, ghi chú. Nguồn dữ liệu nhập file do người dùng mô tả, có lưu bản ghi nhập và digest SHA-256. Dữ liệu DEMO gồm 64 dòng giả lập ở 4 tháng 9–12/2026 để thử chức năng. Tại thời điểm bàn giao chưa có dữ liệu thực tế của nhóm; phải nhập file đã ẩn danh hoặc ghi nhận giao dịch thực tế, kiểm chứng và bổ sung minh chứng trước khi nộp. Không gọi DEMO là dữ liệu thực tế.

## 3. Thiết kế
Streamlit gọi API bằng requests. FastAPI nhận các endpoint GET/POST/PUT/DELETE; Pydantic kiểm tra kiểu dữ liệu và ràng buộc. Repository thực thi SQL tham số hóa, transaction, commit/rollback. SQLite có 4 bảng: categories (id, name, kind, active), transactions (id, transaction_date, category_id, amount, payment_method, note, origin, import_id, created_at, updated_at), budgets (id, category_id, month, limit_amount), imports (id, digest, source, created_at). categories 1–N transactions, categories 1–N budgets, imports 1–N transactions; import_id tùy chọn. Ràng buộc số tiền nguyên dương, khóa ngoại, ngân sách không trùng tháng/danh mục. Danh mục đang được tham chiếu không thể xóa. Lỗi import rollback toàn lô.

## 4. Chức năng
1. Tổng quan; 2. Ghi nhận giao dịch; 3. Quản lý giao dịch (CRUD, lọc/tìm/sắp xếp); 4. Danh mục; 5. Ngân sách; 6. Theo ngày; 7. Theo tháng; 8. Theo danh mục; 9. Xu hướng; 10. Nhập dữ liệu và xuất báo cáo CSV/XLSX/HTML để in. UI truy xuất lại dữ liệu sau thao tác, không dùng dữ liệu hard-code cho báo cáo. Bộ lọc nguồn mặc định loại DEMO.

## 5. Phân tích và kiểm thử
Tổng thu = tổng amount của income; tổng chi = tổng amount của expense; dòng tiền ròng = thu - chi. Tỷ lệ tiết kiệm = ròng / thu × 100, không xác định khi thu = 0. Tỷ trọng danh mục = chi danh mục / tổng chi × 100. Ngân sách còn lại = hạn mức - chi theo danh mục trong tháng; cảnh báo từ 80%, vượt khi chi > hạn mức. Xu hướng so sánh tháng trước, không tính % khi mẫu số 0, lưu ý kỳ chưa hoàn tất. pandas groupby và tổng hợp; Matplotlib biểu đồ cột, đường, donut.

16 kiểm thử tự động đạt trong môi trường phát triển (xem log). Kiểm thử HTTP thật trên loopback thành công. Chưa xác minh Streamlit trên trình duyệt vì môi trường tạo bản này không có Streamlit và không cài thêm được. Nhóm cần chạy checklist UI01–UI17, cung cấp dữ liệu thực tế và ảnh màn hình để hoàn thiện báo cáo. Chưa triển khai Internet; API local không xác thực. Không cam kết điểm số hay mức rubric cao nhất.

## 6. Đối chiếu tài liệu học
Slide Database: SQL CRUD, SQLite connect/cursor/execute/commit/fetch, áp dụng trong db.py và repository.py. Slide FastAPI và hai LAB web: path/query, Pydantic, router, status, CRUD; áp dụng api.py/models.py/client.py. LAB SQLModel tham khảo quan hệ bảng và session, bản này chọn sqlite3 thay ORM vì đơn giản và kiểm thử được. Slide Jinja2: Environment, FileSystemLoader, render, for/if trong reporting.py và templates/report.html. Slide Streamlit: form, widget, state, bảng, biểu đồ, download. pandas/Matplotlib, CSV/Excel, Exception, datetime, regex, module sử dụng cho xử lý, thống kê và tổ chức code. Nguồn: tài liệu COMP1804 đã cung cấp; https://www.hcmue.io.vn/courses/web-technology/fastapi-01 ; https://www.hcmue.io.vn/courses/web-technology/fastapi-02 .

## 7. Bàn giao và phát triển
README, requirements, schema, file mẫu và DEMO, API, UI, test, hướng dẫn. Nếu cần triển khai Internet, bổ sung tài khoản, xác thực, phân quyền, HTTPS, CSDL bền vững; không công khai dữ liệu thu chi cá nhân. Phân công và khai báo AI phải phản ánh công việc thực tế, nhóm tự xác nhận theo quy định giảng viên.
