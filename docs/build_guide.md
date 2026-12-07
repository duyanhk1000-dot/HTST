# HTST - Hướng dẫn Build & Vận hành EXE

## Yêu cầu
- Python 3.10+ (chỉ để build, người dùng cuối KHÔNG cần cài Python)
- Gói: `pyside6 docxtpl python-docx pyinstaller`
  ```powershell
  pip install -U pyside6 docxtpl python-docx pyinstaller
  ```

## Build EXE
```powershell
cd <thư_mục_dự_án>
pyinstaller --clean --noconfirm HTST.spec
```
- EXE tạo tại: `dist\HTST.exe` (one-file, ~51 MB, không cần console).
- **Không đóng gói dữ liệu user vào EXE** (`datas=[]` trong `HTST.spec`).

## Đường dẫn database (HOTFIX v4.0)
| Chế độ | DB_PATH |
|---|---|
| Chạy source (python) | `<thư_mục_dự_án>/data/database.sqlite` |
| Chạy EXE | `<thư_mục_chứa_EXE>/data/database.sqlite` |

- EXE hoạt động **từ bất kỳ thư mục nào**: `data/` được tự tạo cạnh EXE.
- Migration v4 chạy tự động khi khởi động (`db.init_database()`):
  - Tạo bảng còn thiếu, bổ sung cột thiếu (idempotent - chạy lại không ảnh hưởng).
  - Ghi nhận phiên bản vào bảng `schema_migrations`.
  - Tự backup database cũ vào `data/backups/` trước khi đổi schema (không ghi đè backup cũ).
- Dữ liệu mẫu/đơn/bản nháp lưu ở `data/templates/`, `data/outputs/` - sao chép cả thư mục này khi backup.

## Kiểm tra nhanh (không cần UI)
```powershell
.\HTST.exe --selftest
```
Tự động: init DB → tạo mẫu 3 biến → upload → tạo draft → export → khởi động lại kiểm tra.
Exit code 0 = PASS.

## Đóng gói cho người dùng cuối
Copy 1 file `HTST.exe` ra bất kỳ máy nào (Windows, không cần Python).
- Lần chạy đầu: app tự tạo `data/` và database cạnh EXE.
- Muốn giữ dữ liệu: sao lưu thư mục `data/` nằm cạnh EXE.
