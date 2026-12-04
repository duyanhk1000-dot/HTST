# HTST - Hỗ Trợ Soạn Thảo Văn Bản

Ứng dụng desktop hỗ trợ soạn thảo và quản lý văn bản hành chính tự động.

## 🚀 Cài Đặt & Chạy

### Option 1: Sử dụng file EXE (Khuyến nghị)
```powershell
# Chạy trực tiếp file đã đóng gói
.\dist\HTST.exe
```

### Option 2: Chạy từ source code
```powershell
# Cài đặt dependencies
pip install pyside6 python-docx docxtpl jinja2

# Chạy ứng dụng
python src/main.py
```

## 📁 Cấu Trúc Dự Án

```
Ho_tro_soan_thao/
├── dist/
│   └── HTST.exe           # File thực thi (43.6 MB)
├── src/                   # Source code
│   ├── main.py            # Entry point
│   ├── config.py          # Configuration
│   ├── db.py              # Database layer
│   ├── templates.py       # Template scanner
│   ├── export.py          # Word export
│   ├── ui/                # Giao diện
│   └── utils/             # Utilities
├── data/                  # Dữ liệu runtime
│   ├── database.sqlite
│   ├── templates/         # Kho mẫu Word
│   └── outputs/           # Văn bản đã xuất
├── SRS_HTST_v3.1.md       # Tài liệu đặc tả
└── requirements.txt       # Dependencies
```

## ✨ Tính Năng Chính

- ✅ Quản lý hồ sơ công việc
- ✅ Kho mẫu Word linh hoạt (không fix cứng)
- ✅ Kế thừa dữ liệu tự động giữa các văn bản
- ✅ Xuất Word giữ nguyên định dạng
- ✅ Sao lưu/khôi phục dữ liệu
- ✅ Giao diện tiếng Việt, hiện đại

## 📝 Yêu Cầu Hệ Thống

- Windows 10/11
- Không cần cài Python hoặc thư viện riêng

## 🎯 Hướng Dẫn Sử Dụng

1. **Tạo hồ sơ mới**: Vào "Hồ sơ công việc" → "Tạo hồ sơ mới"
2. **Nạp mẫu Word**: Vào "Kho mẫu" → "Nạp mẫu mới"
3. **Thiết lập quy trình**: Vào "Quy trình" → Tạo quy trình với các bước
4. **Soạn thảo văn bản**: Chọn hồ sơ → Chọn văn bản → Nhập liệu → Xuất Word
5. **Sao lưu**: Vào "Sao lưu" → Chọn tùy chọn

---

*Phiên bản: 3.1.0 | Ngày phát hành: 03/12/2026*

