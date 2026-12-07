# Demo 5 phút và bảo vệ
- 0:00–0:30 Giới thiệu bài toán và 10 trang; mở Dashboard, nói rõ bộ lọc nguồn.
- 0:30–1:25 Nhập một giao dịch thật đã chuẩn bị, mở Quản lý giao dịch, tìm ID, sửa số tiền, xác nhận xóa nếu là giao dịch thử. Chỉ mô tả dữ liệu là thật nếu đúng.
- 1:25–2:15 Trang danh mục và ngân sách: đặt giới hạn tháng, minh họa cảnh báo theo số đã chi.
- 2:15–3:20 Thống kê ngày, tháng, danh mục, xu hướng; nói công thức dòng tiền ròng và tỷ lệ tiết kiệm; không gọi là dự báo.
- 3:20–4:10 Trang 10: nhập file đã ẩn danh hoặc DEMO có nhãn rõ; trình bày lỗi một dòng; xuất Excel/HTML và in.
- 4:10–5:00 Mở Swagger /docs, giải thích API ghi SQLite, minh chứng test; nói hạn chế và kết luận. Chuẩn bị web chạy trước, không cài thư viện khi demo.

## Câu hỏi
- Vì sao SQLite? CSDL file, phù hợp local một người, có SQL/khóa ngoại/transaction.
- Streamlit khác FastAPI? Streamlit giao diện, requests gọi FastAPI xử lý nghiệp vụ, SQLite giữ dữ liệu lâu dài.
- Vì sao không dùng SQLModel? Tài liệu có ORM nhưng sqlite3 được dạy trực tiếp và phù hợp phạm vi; không nói đã dùng ORM.
- Vì sao tiền là INTEGER? VND không cần phần thập phân, tránh lỗi làm tròn float.
- Dữ liệu thật ở đâu? Trình bày đúng nguồn nhập thực tế đã xác minh; DEMO chỉ là kiểm thử.
- Vì sao dùng SHA-256? Nhận diện file cùng byte đã nhập; không đảm bảo nhận diện file đã sửa định dạng.
- Tại sao không tự xóa giao dịch giống nhau? Có thể là giao dịch hợp lệ; cảnh báo và xác nhận.
- Tắt trình duyệt dữ liệu còn không? SQLite lưu file sau commit; session_state chỉ là trạng thái UI.

## Phân công đề xuất (điều chỉnh theo số thành viên thật)
A: thiết kế CSDL, repository và CRUD API; B: giao diện, form, danh mục và ngân sách; C: pipeline file, pandas, biểu đồ, xuất báo cáo; D: kiểm thử, tích hợp, README, báo cáo và demo. Các thành viên cùng review và giải thích code; ghi công việc và tỷ lệ đóng góp thực tế, không tự gán tên/điểm. AI hỗ trợ đọc tài liệu, xây dựng bản mã nguồn và tài liệu ban đầu; nhóm cần kiểm tra, chỉnh sửa, hiểu và khai báo đúng quy định.
