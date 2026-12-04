# SRS v3.1 — HTST.exe
## Hỗ Trợ Soạn Thảo Văn Bản Hành Chính

**Phiên bản:** 3.1.0  
**Ngày ban hành:** 03/12/2026  
**Nền tảng:** Windows Desktop (Offline)  
**Công nghệ:** Python 3.10+, PySide6, SQLite  

---

## MỤC LỤC

1. [Tổng Quan Dự Án](#1-tổng-quan-dự-án)
2. [Kiến Trúc Hệ Thống](#2-kiến-trúc-hệ-thống)
3. [Cơ Sở Dữ Liệu](#3-cơ-sở-dữ-liệu)
4. [Chức Năng Chính](#4-chức-năng-chính)
5. [Giao Diện Người Dùng](#5-giao-diện-người-dùng)
6. [Quy Tắc Code](#6-quy-tắc-code)
7. [Lộ Trình Triển Khai](#7-lộ-trình-triển-khai)

---

## 1. TỔNG QUAN DỰ ÁN

### 1.1. Mục Tiêu

Xây dựng phần mềm **HTST.exe** (Hỗ Trợ Soạn Thảo) giúp cán bộ văn phòng:
- Tạo lập văn bản hành chính nhanh chóng từ mẫu Word có sẵn
- Kế thừa dữ liệu giữa các văn bản trong cùng hồ sơ
- Quản lý hồ sơ công việc linh hoạt
- Không cần sửa code khi thêm loại văn bản mới

### 1.2. Nguyên Tắc Thiết Kế

| # | Nguyên Tắc | Mô Tả |
|---|-----------|-------|
| 1 | Template-Centric | Mọi loại văn bản đều xuất phát từ file Word |
| 2 | Zero Hardcode | Không fix cứng loại văn bản hay số bước quy trình |
| 3 | Smart Inheritance | Trường trùng tên tự động kế thừa trong cùng hồ sơ |
| 4 | User-Driven | Người dùng tự tổ chức quy trình, không cần lập trình viên |
| 5 | Offline First | Hoạt động độc lập, không yêu cầu Internet |
| 6 | Vietnamese UX | Giao diện hoàn toàn tiếng Việt, thao tác trực quan |

### 1.3. Phạm Vi Ứng Dụng

Phần mềm hỗ trợ các loại văn bản hành chính thông dụng:
- Tờ trình
- Quyết định
- Báo cáo
- Công văn
- Biên bản
- Hợp đồng
- Phiếu nhập/xuất kho
- Kế hoạch
- Các văn bản khác do người dùng tự bổ sung

### 1.4. Công Nghệ Sử Dụng

| Thành Phần | Công Nghệ | Ghi Chú |
|-----------|----------|---------|
| Ngôn ngữ | Python 3.10+ | Bắt buộc |
| Giao diện | PySide6 (Qt6) | Modern UI |
| Cơ sở dữ liệu | SQLite | File-based, portable |
| Xử lý Word | python-docx + docxtpl | Giữ nguyên định dạng |
| Đóng gói | PyInstaller | Tạo EXE độc lập |
|Sao lưu | ZIP archive | Toàn bộ dữ liệu |

---

## 2. KIẾN TRÚC HỆ THỐNG

### 2.1. Cấu Trúc Thư Mục

```
Ho_tro_soan_thao/
├── HTST.exe                    # Ứng dụng đã đóng gói
├── data/
│   ├── database.sqlite         # Cơ sở dữ liệu
│   ├── templates/              # Kho mẫu Word
│   ├── outputs/                # Văn bản đã xuất
│   ├── backups/                # Bản sao lưu
│   └── converted/              # File DOC chuyển đổi
├── src/                        # Source code
│   ├── main.py                 # Điểm vào ứng dụng
│   ├── config.py               # Cấu hình
│   ├── db.py                   # Database layer
│   ├── templates.py            # Quản lý mẫu
│   ├── workflows.py            # Quản lý quy trình
│   ├── dossiers.py             # Quản lý hồ sơ
│   ├── export.py               # Xuất Word
│   ├── catalogs.py             # Danh mục dữ liệu
│   ├── backup.py               # Sao lưu/khôi phục
│   ├── ui/                     # Giao diện
│   │   ├── main_window.py      # Cửa sổ chính
│   │   ├── dossier_panel.py    # Panel hồ sơ
│   │   ├── template_panel.py   # Panel kho mẫu
│   │   ├── workflow_panel.py   # Panel quy trình
│   │   ├── catalog_panel.py    # Panel danh mục
│   │   ├── backup_panel.py     # Panel sao lưu
│   │   └── form_builder.py     # Builder form nhập liệu
│   └── utils/                  # Tiện ích
│       ├── validators.py       # Kiểm tra dữ liệu
│       ├── date_utils.py       # Xử lý ngày tháng
│       ├── currency_utils.py   # Chuyển số tiền
│       └── file_utils.py       # Xử lý file
└── README.md
```

### 2.2. Luồng Hoạt Động Chính

```mermaid
flowchart TD
    A[Người dùng tạo hồ sơ] --> B[Chọn quy trình]
    B --> C[Thêm mẫu Word vào bước]
    C --> D[Mở hồ sơ, chọn văn bản]
    D --> E[System quét biến từ mẫu]
    E --> F[Tạo form nhập liệu tự động]
    F --> G[Nhập/kế thừa dữ liệu]
    G --> H{Đã đủ trường?}
    H -->|Chưa đủ| G
    H -->|Đủ| I[Xuất Word từ mẫu]
    I --> J[Lưu kết quả vào hồ sơ]
```

---

## 3. CƠ SỞ DỮ LIỆU

### 3.1. Schema SQL

```sql
-- Bảng hồ sơ công việc
CREATE TABLE dossiers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,           -- Mã hồ sơ
    title TEXT NOT NULL,                 -- Tên công việc
    fiscal_year INTEGER,                 -- Năm thực hiện
    funding_source TEXT,                 -- Nguồn kinh phí
    workflow_id INTEGER,                 -- Quy trình áp dụng
    status TEXT DEFAULT 'ACTIVE',        -- ACTIVE, COMPLETED
    notes TEXT,                          -- Ghi chú
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (workflow_id) REFERENCES workflows(id)
);

-- Bảng quy trình
CREATE TABLE workflows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,                  -- Tên quy trình
    description TEXT,                    -- Mô tả
    is_default INTEGER DEFAULT 0,        -- Quy trình mặc định
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Bảng bước trong quy trình
CREATE TABLE workflow_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workflow_id INTEGER NOT NULL,
    step_name TEXT NOT NULL,             -- Tên bước
    sort_order INTEGER DEFAULT 0,        -- Thứ tự hiển thị
    enabled INTEGER DEFAULT 1,           -- Đang hoạt động
    created_at TEXT NOT NULL,
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);

-- Bảng template Word
CREATE TABLE templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,                  -- Tên mẫu
    category TEXT,                       -- Phân nhóm
    file_path TEXT NOT NULL,             -- Đường dẫn file gốc
    is_active INTEGER DEFAULT 1,         -- Đang sử dụng
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Bảng phiên bản template
CREATE TABLE template_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    version_number INTEGER NOT NULL,
    file_path TEXT NOT NULL,             -- Đường dẫn file phiên bản
    field_schema TEXT,                   -- JSON schema của các trường
    created_at TEXT NOT NULL,
    FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE
);

-- Bảng văn bản đã tạo
CREATE TABLE dossier_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dossier_id INTEGER NOT NULL,
    template_version_id INTEGER NOT NULL,
    doc_title TEXT NOT NULL,             -- Tiêu đề văn bản
    status TEXT DEFAULT 'DRAFT',         -- DRAFT, EXPORTED, OUTDATED
    rel_output_path TEXT,                -- Đường dẫn file đã xuất
    exported_at TEXT,                    -- Thời gian xuất
    snapshot_json TEXT,                  -- Chụp trạng thái dữ liệu
    created_at TEXT NOT NULL,
    FOREIGN KEY (dossier_id) REFERENCES dossiers(id) ON DELETE CASCADE,
    FOREIGN KEY (template_version_id) REFERENCES template_versions(id)
);

-- Bảng giá trị trường (dữ liệu kế thừa)
CREATE TABLE dossier_field_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dossier_id INTEGER NOT NULL,
    field_key TEXT NOT NULL,             -- Tên biến trong template
    field_value TEXT,                    -- Giá trị thực tế
    field_type TEXT DEFAULT 'TEXT',      -- TEXT, NUMBER, CURRENCY, DATE
    is_required INTEGER DEFAULT 0,
    source_document_id INTEGER,          -- Văn bản nguồn
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(dossier_id, field_key),
    FOREIGN KEY (dossier_id) REFERENCES dossiers(id) ON DELETE CASCADE
);

-- Bảng căn cứ pháp lý
CREATE TABLE legal_bases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,               -- Nội dung căn cứ
    document_number TEXT,                -- Số hiệu
    issue_date TEXT,                     -- Ngày ban hành
    summary TEXT,                        -- Trích yếu
    sort_order INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

-- Bảng liên kết căn cứ với hồ sơ
CREATE TABLE dossier_legal_bases (
    dossier_id INTEGER NOT NULL,
    legal_base_id INTEGER NOT NULL,
    selected_for_document INTEGER DEFAULT 0,
    PRIMARY KEY (dossier_id, legal_base_id),
    FOREIGN KEY (dossier_id) REFERENCES dossiers(id) ON DELETE CASCADE,
    FOREIGN KEY (legal_base_id) REFERENCES legal_bases(id) ON DELETE CASCADE
);

-- Bảng danh mục
CREATE TABLE catalog_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_code TEXT NOT NULL UNIQUE,      -- hang_hoa, nha_thau, kho...
    type_name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE catalog_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_id INTEGER NOT NULL,
    code TEXT,                           -- Mã mục
    name TEXT NOT NULL,                  -- Tên mục
    extra_data TEXT,                     -- Dữ liệu phụ
    created_at TEXT NOT NULL,
    FOREIGN KEY (type_id) REFERENCES catalog_types(id) ON DELETE CASCADE
);
```

### 3.2. Quy Tắc Kế Thừa Dữ Liệu

```
Nguyên tắc lưu trữ:
- Mỗi giá trị lưu 1 lần theo cấu trúc: (dossier_id, field_key, value)
- Khóa duy nhất: dossier_id + field_key

Nguyên tắc kế thừa:
- Khi mở template mới, hệ thống tự điền các trường trùng field_key
- Người dùng có quyền ghi đè
- Không kế thừa giữa các hồ sơ riêng biệt

Chu kỳ sống giá trị:
1. Tạo hồ sơ → Bước đầu tiên → Nhập/dò tìm giá trị
2. Bước tiếp theo → Tự động điền nếu trùng field_key
3. Sửa tại bất kỳ bước nào → Cập nhật giá trị chung
4. Văn bản đã xuất → Không tự động thay đổi
5. Xuất lại → Sử dụng giá trị mới nhất
```

---

## 4. CHỨC NĂNG CHÍNH

### 4.1. FR-01: Quản Lý Hồ Sơ Công Việc

#### 4.1.1. Tạo Hồ Sơ Mới

**Input:**
- Mã hồ sơ (tự động hoặc thủ công)
- Tên công việc (bắt buộc)
- Năm thực hiện (mặc định năm hiện tại)
- Nguồn kinh phí
- Quy trình áp dụng (tùy chọn, mặc định "Mặc định")
- Ghi chú

**Validation:**
- Mã hồ sơ: bắt buộc, duy nhất
- Tên công việc: bắt buộc, tối thiểu 3 ký tự

#### 4.1.2. Quản Lý Hồ Sơ

| Thao tác | Mô tả | Xác nhận |
|----------|-------|----------|
| Mở hồ sơ | Chuyển sang xem chi tiết | Không |
| Chỉnh sửa | Sửa thông tin cơ bản | Không |
| Xóa | Xóa vĩnh viễn hồ sơ | Có |
| Nhân bản | Tạo hồ sơ mới từ hồ sơ cũ | Không |
| Hoàn thành | Đánh dấu已完成 | Có |

#### 4.1.3. Thông Tin Hiển Thị Trong Hồ Sơ

- Tiến độ: `X/Y văn bản` (đã xuất/tổng số)
- Danh sách văn bản trong hồ sơ
- Nút thao tác nhanh: Tạo văn bản, Xuất cả bộ, Tìm kiếm

### 4.2. FR-02: Kho Mẫu Văn Bản

#### 4.2.1. Nạp Mẫu Mới

**Bước 1:** Chọn file DOCX từ máy tính  
**Bước 2:** Hệ thống tự động quét biến (`{{ten_bien}}`)  
**Bước 3:** Hiển thị danh sách biến phát hiện được  
**Bước 4:** Người dùng cấu hình từng biến:
- Label hiển thị
- Kiểu dữ liệu (TEXT, NUMBER, CURRENCY, DATE)
- Cờ bắt buộc
- Giá trị mặc định (nếu có)

**Bước 5:** Lưu mẫu vào kho

#### 4.2.2. Quét Biến Trong Template

Hỗ trợ các vị trí:
- ✅ Nội dung chính
- ✅ Bảng biểu (vòng lặp `{% for %}`)
- ✅ Header
- ✅ Footer
- ✅ Nhiều biến trong cùng mẫu

Cú pháp biến:
```
{{ten_bien}}                    -- Text đơn giản
{{ngay_van_ban}}               -- Ngày
{{so_tien}}                    -- Số tiền
{{gia_tri_du_toan_chu}}        -- Số tiền bằng chữ (phái sinh)
{% for item in danh_muc %}     -- Vòng lặp bảng
    {{item.ten_hang}}
{% endfor %}
```

#### 4.2.3. Quản Lý Mẫu

| Thao tác | Mô tả |
|----------|-------|
| Sửa tên | Đổi tên hiển thị |
| Phân nhóm | Nhóm theo danh mục |
| Thay thế file | Upload file mới, giữ lại cấu hình |
| Bật/Tắt | Vô hiệu hóa mẫu mà không xóa |
| Xem biến | Liệt kê các trường của mẫu |
| Xóa | Xóa mẫu (chặn nếu đang được sử dụng) |

### 4.3. FR-03: Quản Lý Quy Trình

#### 4.3.1. Tạo Quy Trình Mới

**Bước 1:** Nhập tên quy trình  
**Bước 2:** Thêm bước mới  
**Bước 3:** Chọn mẫu văn bản cho mỗi bước  
**Bước 4:** Sắp xếp thứ tự (nút Lên/Xuống)  
**Bước 5:** Lưu quy trình

#### 4.3.2. Quy Trình Mặc Định

Phần mềm cung cấp sẵn các quy trình mẫu:
- **Quy trình mua sắm**: Tờ trình → Quyết định → Hợp đồng → Biên bản
- **Quy trình nhập kho**: Biên bản bàn giao → Báo cáo kiểm tra → Phiếu nhập kho
- **Quy trình thanh lý**: Tờ trình → Quyết định → Biên bản thanh lý
- **Quy trình báo cáo**: Báo cáo tình hình → Báo cáo tổng hợp

Người dùng có thể chỉnh sửa hoặc tạo mới quy trình tùy ý.

#### 4.3.3. Cấu Trúc Quy Trình

```
Quy trình (Workflow)
├── Bước 1: Tờ trình
│   └── Mẫu: To_trinh.docx
├── Bước 2: Quyết định
│   └── Mẫu: Quyet_dinh.docx
├── Bước 3: Hợp đồng (có thể có nhiều mẫu)
│   └── Mẫu: Hop_dong.docx
│   └── Mẫu: Phu_luc.docx
└── Bước 4: Biên bản
    └── Mẫu: Bien_ban.docx
```

### 4.4. FR-04: Nhập Liệu Và Kế Thừa

#### 4.4.1. Form Nhập Liệu Tự Động

Khi chọn văn bản để soạn thảo:
1. Hệ thống đọc field_schema từ template
2. Tự động tạo form với các trường tương ứng
3. Điền sẵn giá trị đã có từ hồ sơ (kế thừa)
4. Highlight trường bắt buộc chưa điền

#### 4.4.2. Loại Trường và Validation

| Type | Validation | Format |
|------|-----------|--------|
| TEXT | Không rỗng nếu required | Không giới hạn |
| NUMBER | Phải là số | Số thập phân |
| CURRENCY | Phải ≥ 0 | VNĐ |
| DATE | Hợp lệ | DD/MM/YYYY hoặc ISO |

#### 4.4.3. Biến Phái Sinh (Không Hiển Thị Form)

| Biến | Cách tính |
|------|----------|
| `{{so_tien_chu}}` | Chuyển số tiền thành chữ (Việt Nam) |
| `{{ngay_dai}}` | Ngày dài: "ngày 15 tháng 12 năm 2026" |
| `{{ngay_ngan}}` | Ngày ngắn: "15/12/2026" |
| `{{thanh_tien}}` | Số lượng × Đơn giá |
| `{{tong_tien}}` | Tổng cộng các dòng |

#### 4.4.4. Căn Cứ Pháp Lý

Mỗi hồ sơ có thể có nhiều căn cứ:
- Nội dung/căn cứ
- Số hiệu văn bản
- Ngày ban hành
- Trích yếu

Người dùng chọn căn cứ cần đưa vào từng văn bản cụ thể.

### 4.5. FR-05: Xuất Văn Bản

#### 4.5.1. Xuất Đơn Lẻ

- Chọn văn bản cần xuất
- Kiểm tra trường bắt buộc
- Thay thế biến bằng giá trị thực
- Giữ nguyên định dạng Word gốc
- Lưu file vào thư mục outputs

#### 4.5.2. Xuất Hàng Loạt

| Chế độ | Mô tả |
|--------|-------|
| Xuất tất cả trong bước | Tất cả mẫu của một bước |
| Xuất toàn bộ hồ sơ | Mọi văn bản trong dossier |

#### 4.5.3. Quy Tắc Đặt Tên File

Mặc định: `{{ten_van_ban}}_{{ma_ho_so}}_{{ngay_xuat}}.docx`

Ví dụ: `Tờ trình phê duyệt KHLCNT_HS001_20261203.docx`

#### 4.5.4. Bảo Vệ Văn Bản Đã Xuất

- Không ghi đè file cũ
- Khi xuất lại: đổi tên bản cũ kèm timestamp
- Ghi nhận version template đã sử dụng
- Hiển thị thông tin sau khi xuất: đường dẫn, nút mở file/thư mục

### 4.6. FR-06: Danh Mục Dữ Liệu Dùng Chung

#### 4.6.1. Các Loại Danh Mục Mặc Định

| Mã | Tên | Ví dụ |
|----|-----|-------|
| hang_hoa | Hàng hóa | Máy tính, Tủ sắt, Giấy A4... |
| nha_thau | Nhà thầu | Công ty ABC, Doanh nghiệp XYZ... |
| kho | Kho/Địa điểm | Kho K3, Văn phòng P201... |
| phong_ban | Phòng ban | Phòng KT, Phòng HCNS... |
| nguoi_ky | Người ký | Ông Nguyễn Văn A, Bà Trần Thị B... |

#### 4.6.2. Sử Dụng Danh Mục

- Trường có gắn danh mục → hiển thị combobox + search
- Cho phép thêm mục mới ngay khi nhập liệu
- Dữ liệu dùng chung cho mọi hồ sơ

### 4.7. FR-07: Sao Lưu Và Tìm Kiếm

#### 4.7.1. Sao Lưu

- Đóng gói toàn bộ vào ZIP: database + templates + outputs
- Không làm gián đoạn công việc đang thực hiện
- Kiểm tra tính hợp lệ trước khi khôi phục

#### 4.7.2. Tìm Kiếm Hồ Sơ

Tiêu chí tìm kiếm:
- Mã hồ sơ
- Tên công việc
- Năm thực hiện
- Trạng thái (đang thực hiện/đã hoàn thành)

---

## 5. GIAO DIỆN NGƯỜI DÙNG

### 5.1. Bố Cục Tổng Thể

```
┌─────────────────────────────────────────────────────────────────────┐
│  HTST - Hỗ Trợ Soạn Thảo Văn Bản                                   │
├─────────────────────────────────────────────────────────────────────┤
│ ┌─────────────────┬───────────────────────────────────────────────┐│
│ │                 │                                               ││
│ │ 📁 Hồ sơ công   │  [Dashboard] [Hồ sơ] [Kho mẫu] [Quy trình]   ││
│ │   việc          │                                               ││
│ ├─────────────────┤  ──────────────────────────────────────────   ││
│ │ 📄 Kho mẫu      │  ┌─────────────────────────────────────────┐  ││
│ ├─────────────────┤  │                                         │  ││
│ │ ⚙️ Quy trình    │  │  ● Gói thầu gia công mễ kê      [Mở]  │  ││
│ ├─────────────────┤  │  ● Mua sắm trang thiết bị       [Mở]  │  ││
│ │ 📊 Danh mục     │  │  ● Nhập kho tháng 12             [Mở]  │  ││
│ ├─────────────────┤  │  ● Thanh lý tài sản P201          [Mở]  │  ││
│ ├─────────────────┤  │                                         │  ││
│ │ 💾 Sao lưu      │  │  [+ Tạo hồ sơ mới]                      │  ││
│ │                 │  └─────────────────────────────────────────┘  ││
│ └─────────────────┴───────────────────────────────────────────────┘│
├─────────────────────────────────────────────────────────────────────┤
│ Trạng thái: ● Đang hoạt động  |  Bản quyền © 2026 HTST             │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.2. Thanh Bên Trái (Sidebar)

| Menu | Icon | Chức Năng |
|------|------|-----------|
| Hồ sơ công việc | 📁 | Danh sách hồ sơ, tạo mới, nhân bản |
| Kho mẫu | 📄 | Quản lý template Word |
| Quy trình | ⚙️ | Tạo/sửa quy trình làm việc |
| Danh mục | 📊 | Quản lý dữ liệu dùng chung |
| Sao lưu | 💾 | Backup/Restore toàn bộ hệ thống |

### 5.3. Màn Hình Hồ Sơ Chi Tiết

```
┌─────────────────────────────────────────────────────────────────────┐
│ Hồ sơ: Gói thầu gia công mễ kê                          [✏️ Sửa]  │
├─────────────────────────────────────────────────────────────────────┤
│ Mã: GT-001 | Năm: 2026 | Nguồn: Ngân sách | Quy trình: Mặc định   │
├─────────────────────────────────────────────────────────────────────┤
│ TIẾN ĐỘ: ████░░░░░░ 2/5 văn bản đã xuất                            │
├─────────────────────────────────────────────────────────────────────┤
│ DANH SÁCH VĂN BẢN:                                                │
│ ┌─────────────────────────────────────────────────────────────┐   │
│ │ 1. Tờ trình phê duyệt KHLCNT              [📝 Soạn] [📤 Xuất]│   │
│ │ 2. Quyết định phê duyệt KHLCNT           [📝 Soạn] [📤 Xuất]│   │
│ │ 3. Tờ trình phê duyệt KQLCNT              [📝 Soạn] [📤 Xuất]│   │
│ │ 4. Quyết định phê duyệt KQLCNT           [📝 Soạn] [📤 Xuất]│   │
│ │ 5. Báo cáo kết quả                                                  │   │
│ └─────────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────────┤
│ [📝 Tạo văn bản]  [📤 Xuất cả bộ]  [🔍 Tìm kiếm]  [↻ Nhân bản]   │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.4. Màn Hình Kho Mẫu

```
┌─────────────────────────────────────────────────────────────────────┐
│ KHO MẪU VĂN BẢN                                    [+ Nạp mẫu mới] │
├─────────────────────────────────────────────────────────────────────┤
│ [🔍 Tìm...]  [Nhóm: Tất cả ▼]  [Sắp xếp: Tên ▼]                    │
├─────────────────────────────────────────────────────────────────────┤
│ 📄 Tờ trình phê duyệt KHLCNT              Gói thầu   5 biến   [...]│
│ 📄 Quyết định phê duyệt KHLCNT             Gói thầu   3 biến   [...]│
│ 📄 Biên bản bàn giao hàng hóa               Kho vận    8 biến   [...]│
│ 📄 Báo cáo kiểm kê                         Hành chính  6 biến   [...]│
│ 📄 Hợp đồng mua sắm                        Hành chính 12 biến   [...]│
└─────────────────────────────────────────────────────────────────────┘
```

### 5.5. Màn Hình Form Nhập Liệu

```
┌─────────────────────────────────────────────────────────────────────┐
│ SOẠN THẢO: Tờ trình phê duyệt KHLCNT                               │
├─────────────────────────────────────────────────────────────────────┤
│ THÔNG TIN CHUNG:                                                    │
│   Tên gói thầu: [_______________________________________________]   │
│   Nguồn kinh phí: [_____________________________________________]   │
│   Giá trị dự toán: [____________________] VND                       │
├─────────────────────────────────────────────────────────────────────┤
│ THÔNG TIN RIÊNG:                                                    │
│   Số tờ trình: [__________]    Ngày: [__/__/____]                  │
│   Người ký: [_______________________________________________]       │
├─────────────────────────────────────────────────────────────────────┤
│ CĂN CỨ PHÁP LÝ:                                                     │
│   ☑ Quyết định 123/QĐ-UBND ngày 15/12/2025 về việc...              │
│   ☐                                                                 │
├─────────────────────────────────────────────────────────────────────┤
│ [💾 Lưu] [👁 Xem trước] [📤 Xuất Word]                               │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.6. Phong Cách Thiết Kế

- **Màu chủ đạo**: Xanh dương chuyên nghiệp (#1e40af)
- **Font chữ**: Inter hoặc system UI font
- **Bo góc**: 8px cho cards, 4px cho buttons
- **Shadow**: Subtle shadow cho depth
- **Spacing**: Generous padding, dễ nhìn
- **Responsive**: Thích nghi với mọi kích thước màn hình

---

## 6. QUY TẮC CODE

### 6.1. Cấu Trúc Module

```python
# Pattern: Single Responsibility
# Mỗi module chỉ làm một việc

# db.py - Chỉ xử lý database operations
# templates.py - Chỉ xử lý template scanning/parsing
# workflows.py - Chỉ xử lý workflow logic
# export.py - Chỉ xử lý Word generation
# ui/*.py - Chỉ xử lý presentation
```

### 6.2. Quy Tắc Đặt Tên

```python
# Classes: PascalCase
class DossierManager: pass
class TemplateScanner: pass

# Functions: snake_case
def get_dossier_fields(): pass
def scan_template_variables(): pass

# Variables: snake_case
dossier_list = []
template_count = 0

# Constants: UPPER_SNAKE_CASE
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
DEFAULT_PAGE_SIZE = 20
```

### 6.3. Xử Lý Ngoại Lệ

```python
# Luôn catch exception ở tầng UI
try:
    result = some_operation()
except ValidationError as e:
    show_error(f"Dữ liệu không hợp lệ: {e}")
except FileNotFoundError as e:
    show_error(f"Không tìm thấy file: {e}")
except Exception as e:
    logger.error(f"Lỗi không mong muốn: {e}")
    show_error("Đã xảy ra lỗi, vui lòng thử lại.")
```

### 6.4. Logging

```python
import logging

logger = logging.getLogger('htst')
logger.setLevel(logging.INFO)

# Log tất cả thao tác quan trọng
logger.info(f"Tạo hồ sơ mới: {code}")
logger.info(f"Xuất văn bản: {document_id}")
logger.warning(f"Thiếu trường bắt buộc: {fields}")
```

### 6.5. Database Access

```python
# Sử dụng context manager
with sqlite3.connect(DB_PATH) as conn:
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.execute("SELECT * FROM dossiers")
    # ... operations ...
    conn.commit()

# Tất cả query phải parameterized
cursor.execute("SELECT * FROM templates WHERE id = ?", (template_id,))
```

### 6.6. Type Hints

```python
from typing import Optional, List, Dict, Any

def get_dossier_fields(
    conn: sqlite3.Connection,
    dossier_id: int
) -> List[Dict[str, Any]]:
    """Lấy danh sách trường dữ liệu của hồ sơ."""
    pass
```

---

## 7. LỘ TRÌNH TRIỂN KHAI

### Giai Đoạn 1: Core System (Tuần 1-2)

- [ ] Khởi tạo project structure
- [ ] Thiết kế database schema
- [ ] Implement db.py (CRUD operations)
- [ ] Implement template scanner (scan `.docx` files)
- [ ] Unit tests cho database layer
- [ ] Unit tests cho template scanning

### Giai Đoạn 2: UI Foundation (Tuần 3)

- [ ] Xây dựng main window với sidebar
- [ ] Implement Dashboard view
- [ ] Implement Dossier list view
- [ ] Add navigation between views
- [ ] Styling với Qt StyleSheet

### Giai Đoạn 3: Template Management (Tuần 4)

- [ ] Template upload dialog
- [ ] Variable detection and display
- [ ] Field configuration form
- [ ] Template CRUD operations
- [ ] Integration with database

### Giai Đoạn 4: Workflow Management (Tuần 5)

- [ ] Workflow creation wizard
- [ ] Step ordering (drag-drop or up/down)
- [ ] Template-to-step binding
- [ ] Default workflows (preload)

### Giai Đoạn 5: Data Entry & Inheritance (Tuần 6-7)

- [ ] Dynamic form builder from template
- [ ] Field validation (required, type checking)
- [ ] Inheritance engine (same dossier)
- [ ] Derived fields calculation
- [ ] Legal bases integration

### Giai Đoạn 6: Document Export (Tuần 8)

- [ ] Word template rendering with docxtpl
- [ ] Batch export functionality
- [ ] Version tracking
- [ ] File naming convention
- [ ] Open file/folder shortcuts

### Giai Đoạn 7: Polish & Deploy (Tuần 9)

- [ ] Backup/restore functionality
- [ ] Search optimization
- [ ] Error handling refinement
- [ ] UI polishing
- [ ] PyInstaller packaging
- [ ] Final testing

---

## 8. TIÊU CHÍ NGHIỆM THU

### Functional Tests

| ID | Test Case | Expected Result |
|----|-----------|-----------------|
| TC-01 | Tạo hồ sơ mới | Hồ sơ được lưu, hiển thị đúng thông tin |
| TC-02 | Nạp mẫu Word có biến | Biến được phát hiện, form tạo đúng |
| TC-03 | Tạo quy trình 3 bước | Quy trình lưu được, áp dụng cho hồ sơ |
| TC-04 | Gắn nhiều mẫu vào 1 bước | Cả hai mẫu đều hiển thị |
| TC-05 | Kế thừa dữ liệu | Biến trùng tên tự điền từ bước trước |
| TC-06 | Kiểm tra trường bắt buộc | Chặn xuất khi thiếu field required |
| TC-07 | Xuất Word từ mẫu | File được tạo, định dạng giữ nguyên |
| TC-08 | Xuất nhiều văn bản | Tất cả file được tạo, báo cáo chính xác |
| TC-09 | Nhân bản hồ sơ | Dữ liệu được sao chép, file cũ không copy |
| TC-10 | Sao lưu và khôi phục | Restore đúng dữ liệu ban đầu |

### Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Scan template ≤ 10MB | < 1 giây |
| Render form | < 0.5 giây |
| Search dossiers (500 records) | < 1 giây |
| Memory usage | < 200MB |
| Startup time | < 3 giây |

---

## 9. TÍNH NĂNG KHÔNG TRIỂN KHAI (v3.1)

- [ ] Excel batch import
- [ ] Multi-user/Collaboration
- [ ] Digital signature
- [ ] AI integration
- [ ] Email notification
- [ ] Cloud sync
- [ ] Advanced audit trail
- [ ] Cross-dossier inheritance

---

## 10. KẾT LUẬN

**HTST.exe v3.1** là giải pháp tự động hóa soạn thảo văn bản hành chính dựa trên mẫu Word linh hoạt. Phần mềm giúp:

1. **Tiết kiệm thời gian** - Không cần gõ lại dữ liệu nhiều lần
2. **Giảm sai sót** - Kế thừa tự động đảm bảo tính chính xác
3. **Dễ mở rộng** - Thêm loại văn bản mới chỉ cần nạp mẫu Word
4. **Đơn giản sử dụng** - Giao diện tiếng Việt, thao tác trực quan

**Next Steps:** Bắt đầu triển khai theo lộ trình Phase 1.

---

*Tài liệu này là cơ sở để phát triển phần mềm HTST.exe.*
