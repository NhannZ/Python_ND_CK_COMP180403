# FinTrack — Quản lý và phân tích chi tiêu cá nhân
Đồ án cuối kỳ COMP1804, đề tài 4. Ứng dụng một người dùng, chạy cục bộ trên Windows/VS Code. Đơn vị tiền: VND nguyên. Không phải dịch vụ ngân hàng hay ứng dụng nhiều tài khoản.

## Chạy nhanh trên Windows
Giải nén ZIP, mở đúng thư mục `FinTrack_COMP1804` (có `app.py`, `run.py`, `requirements.txt`, `schema.sql`). Mở Terminal PowerShell trong VS Code. Khuyến nghị Python 3.11 hoặc 3.12.

```powershell
Get-Location
Test-Path .\app.py
Test-Path .\requirements.txt
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```
Hai Test-Path phải trả True. Nếu dùng Python 3.12, thay `py -3.11` bằng `py -3.12`. Nếu không có lệnh py, kiểm tra `python --version` rồi dùng `python -m venv .venv`. Môi trường ảo chỉ cần tạo/cài một lần. Mở URL Streamlit hiện ở Terminal, thường http://localhost:8501. API: http://127.0.0.1:8000/docs. Ctrl+C để dừng; đóng tab trình duyệt không dừng server. Lần sau chạy lại lệnh run.py, không cần tạo venv mới.

### Chạy hai tiến trình riêng (để debug)
Terminal 1:
```powershell
.\.venv\Scripts\python.exe -m uvicorn fintrack.api:app --host 127.0.0.1 --port 8000
```
Terminal 2 (cùng thư mục):
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
Nếu cổng 8000 đã được dùng, dừng tiến trình cũ do mình mở. Hoặc chạy API trên 8001 và ở Terminal 2 đặt `$env:FINTRACK_API='http://127.0.0.1:8001'` trước lệnh Streamlit. Không tắt Terminal API khi web đang sử dụng. Không mở cổng API ra Internet.

## Dữ liệu và cách demo
CSDL `data/fintrack.db` được tạo khi API khởi động lần đầu, chứa các danh mục mặc định nhưng chưa có giao dịch. Không xóa DB khi muốn giữ lịch sử. `data/demo.csv` là 64 giao dịch mô phỏng (9–12/2026), không phải dữ liệu thực tế. `data/template.csv` là file mẫu trống. Dữ liệu thật phải do nhóm nhập tay hoặc nhập file CSV/XLSX thu chi thật đã ẩn danh; chưa được cung cấp tại lúc tạo bản này. Không ghi dữ liệu giả lập là thật.

1. Trang 10 → Nhập dữ liệu → tải DEMO, chọn nguồn DEMO, upload file, xem kiểm tra, xác nhận và nhập. Chọn bộ lọc DEMO ở sidebar; chọn tháng 11/2026 để xem ví dụ. Tạo ngân sách ăn uống tháng 11 nếu muốn minh họa.
2. Trang 02 nhập giao dịch thực tế của chính mình; chọn bộ lọc Thực tế để xem. Với file thật, tạo danh mục tương ứng trước khi nhập và mô tả nguồn (ví dụ sổ ghi chép chi tiêu đã ẩn danh).
3. Trang 03 sửa/xóa theo ID. Trang 04 quản lý danh mục; không xóa danh mục đã được sử dụng, có thể ngừng sử dụng. Trang 05 tạo ngân sách tháng/danh mục và kiểm tra vượt hạn mức. Trang 06–09 xem biểu đồ, bảng. Trang 10 xuất CSV/Excel/HTML; mở HTML rồi bấm In/Lưu PDF.

CSV/XLSX cần 6 cột `date,type,category,amount,payment_method,note`. Loại `income`/`expense` hoặc `thu`/`chi`; ngày YYYY-MM-DD hoặc DD/MM/YYYY; số tiền nguyên dương; phương thức Tiền mặt/Chuyển khoản/Thẻ/Ví điện tử/Khác. Dòng lỗi được báo, phải sửa trước khi lưu. File trùng byte bị từ chối; các dòng giống nhau trong file được cảnh báo nhưng không tự loại vì có thể là giao dịch hợp lệ. File đã sửa định dạng có thể nhập lại, nhóm cần tránh nhập chồng dữ liệu. Tối đa 5 MB và 5.000 dòng/file. Không gửi thông tin tài khoản, số thẻ, danh tính cá nhân lên repo.

## Kiến trúc
`Streamlit (app.py) → requests (client.py) → FastAPI (api.py) → repository.py → SQLite`. Pydantic xác thực dữ liệu, pandas tổng hợp, Matplotlib biểu đồ, Jinja2 báo cáo HTML, openpyxl xuất Excel. Tất cả CRUD đi qua API; không tạo hai kho dữ liệu khác nhau. Dùng `sqlite3` theo slide Database, không dùng MySQL/SQLModel ở bản này. Không cần Machine Learning.

## Kiểm thử
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
16 phương thức kiểm thử tự động đã đạt trong môi trường phát triển; kiểm tra client–HTTP–API–DB qua loopback đã đạt. Streamlit chưa cài được ở môi trường tạo dự án, vì vậy cần chạy kiểm thử trình duyệt theo `docs/KIEM_THU_THU_CONG.md` trên máy nhóm. Không khẳng định toàn bộ UI đã kiểm chứng.

## Giới hạn
Chạy local một người dùng, không đăng nhập, không triển khai công khai; nếu triển khai Internet phải có xác thực, phân quyền, HTTPS, cơ sở dữ liệu bền vững và bảo vệ dữ liệu cá nhân. Không lưu tiền tệ khác VND, không nối tài khoản ngân hàng, không dự báo ML. Chỉ số thu trừ chi là dòng tiền ròng trong kỳ, không phải số dư tài khoản. Tháng chưa kết thúc có thể không đủ dữ liệu để so sánh. Ngân sách theo danh mục chi, dùng chung giữa chế độ nguồn nhưng số chi được tính theo bộ lọc nguồn. Các file thật và kết quả chạy phải bổ sung trước khi nộp.

## Tài liệu
- `docs/BAO_CAO_MO_TA.md`: báo cáo nội dung, thiết kế, kết quả và hạn chế.
- `docs/KIEM_THU_THU_CONG.md`: checklist xác nhận UI và dữ liệu thật.
- `docs/KET_QUA_KIEM_THU.txt`, `docs/KET_QUA_HTTP.txt`: minh chứng kiểm thử đã chạy.
- `docs/KICH_BAN_DEMO.md`: demo 5 phút, câu hỏi bảo vệ, phân công đề xuất.
- `HUONG_DAN_CHAY.txt`: lệnh nhanh.
