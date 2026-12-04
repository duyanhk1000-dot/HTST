# SRS HTST 4.0
## PHẦN MỀM QUẢN LÝ MẪU VÀ TỰ ĐỘNG TẠO VĂN BẢN WORD

**Phiên bản:** 4.0.0  
**Loại tài liệu:** Software Requirements Specification (SRS)  
**Nền tảng:** Windows Desktop, hoạt động Offline  
**Ngôn ngữ:** Python 3.10+  
**Giao diện:** PySide6  
**Cơ sở dữ liệu:** SQLite  
**Trạng thái:** Đặc tả triển khai  
**Dự án gốc:** https://github.com/duyanhk1000-dot/HTST

---

# 1. TỔNG QUAN DỰ ÁN

## 1.1. Mục tiêu

Nâng cấp HTST từ phần mềm quản lý hồ sơ và quy trình văn bản thành phần mềm quản lý mẫu Word và tự động tạo văn bản từ các mẫu có sẵn.

Người dùng có thể:

1. Tải file Word mẫu `.doc` hoặc `.docx`.
2. Phần mềm tự động chuyển DOC sang DOCX nếu cần.
3. Tự động quét và nhận diện các nhãn dạng `{{ten}}`, `{{ngay-sinh}}`, `{{lop}}`.
4. Tạo danh sách trường nhập liệu từ các nhãn tìm được.
5. Thiết lập nội dung mặc định cho từng trường.
6. Chọn mẫu để tạo văn bản.
7. Chỉnh sửa riêng nội dung sẽ xuất vào Word.
8. Lưu nội dung chỉnh sửa thành bản nháp.
9. Xuất file Word theo nội dung mới nhất.
10. Mở lại bản nháp và tiếp tục chỉnh sửa, xuất lại.

## 1.2. Định hướng sản phẩm

HTST 4.0 tập trung vào một nhiệm vụ duy nhất:

**Từ một mẫu Word có sẵn, tạo ra nhiều văn bản Word khác nhau mà không phải nhập lại hoặc chỉnh sửa thủ công file mẫu.**

## 1.3. Phạm vi triển khai

| Chức năng | Trạng thái |
|---|---|
| Quản lý kho mẫu Word | Bắt buộc |
| Upload DOC/DOCX | Bắt buộc |
| Tự động chuyển DOC sang DOCX | Bắt buộc |
| Tự động nhận diện nhãn | Bắt buộc |
| Tự tạo form từ nhãn | Bắt buộc |
| Lưu giá trị mặc định | Bắt buộc |
| Chỉnh sửa nội dung xuất Word | Bắt buộc |
| Lưu và mở lại bản nháp | Bắt buộc |
| Xuất Word | Bắt buộc |
| Xuất lại sau khi chỉnh sửa | Bắt buộc |
| Quản lý lịch sử xuất | Cơ bản |
| Xem trước Word | Tùy chọn |
| Quản lý hồ sơ công việc | Loại bỏ khỏi giao diện chính |
| Quản lý quy trình | Loại bỏ |
| Kế thừa dữ liệu giữa hồ sơ | Loại bỏ |
| Quản lý căn cứ pháp lý | Không triển khai |
| AI nhận diện nội dung | Không triển khai |
| Đồng bộ Cloud | Không triển khai |
| Nhiều người dùng | Không triển khai |

## 1.4. Nguyên tắc thiết kế

- Template-Centric: Mẫu Word là trung tâm.
- Zero Hardcode: Thêm trường mới không cần sửa code.
- User Editable: Nội dung xuất Word được người dùng chủ động chỉnh sửa.
- Persistent Draft: Nội dung đã chỉnh sửa phải được lưu.
- Template Integrity: Không làm thay đổi file mẫu gốc.
- Offline First: Không yêu cầu Internet.
- Simple UX: Ít thao tác, giao diện dễ hiểu.
- Data Safety: Không mất dữ liệu khi lỗi hoặc đóng ứng dụng bất thường.

---

# 2. KIẾN TRÚC VÀ CÔNG NGHỆ

## 2.1. Giữ nguyên kiến trúc hiện tại

Không viết lại toàn bộ HTST.

Tiếp tục sử dụng:

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ | Python 3.10+ |
| GUI | PySide6 |
| Database | SQLite |
| Đọc DOCX | python-docx |
| Render Word | docxtpl |
| Template engine | Jinja2 |
| Chuyển DOC | LibreOffice headless |
| Đóng gói | PyInstaller |
| Logging | Python logging |

## 2.2. Kiến trúc xử lý

```text
                  HTST 4.0
                      |
          +-----------+-----------+
          |                       |
      TEMPLATE                DOCUMENT
      MANAGEMENT              GENERATOR
          |                       |
     Upload DOC/DOCX          Chọn mẫu
          |                       |
     Convert DOCX             Load schema
          |                       |
     Scan placeholders        Load defaults
          |                       |
     Configure fields         Create form
          |                       |
     Save template             Edit output text
          |                       |
     Save defaults             Save draft
          |                       |
          +-----------+-----------+
                      |
                 WORD EXPORT
                      |
                Render DOCX
                      |
                 Save file
```

## 2.3. Cấu trúc thư mục

Giữ nguyên cấu trúc dự án hiện tại và bổ sung các module cần thiết.

```text
HTST/
├── README.md
├── requirements.txt
├── SRS_HTST_v4.0.md
├── src/
│   ├── main.py
│   ├── config.py
│   ├── db.py
│   ├── templates.py
│   ├── export.py
│   ├── documents.py                 # MỚI
│   ├── word_converter.py            # MỚI
│   ├── field_parser.py              # MỚI
│   ├── ui/
│   │   ├── main_window.py
│   │   ├── template_panel.py
│   │   ├── document_panel.py        # MỚI
│   │   ├── document_editor.py       # MỚI
│   │   ├── template_config_dialog.py # MỚI
│   │   └── backup_panel.py          # Tối giản
│   └── utils/
│       ├── date_utils.py
│       ├── currency_utils.py
│       └── file_utils.py
├── data/
│   ├── database.sqlite
│   ├── templates/
│   │   ├── originals/
│   │   └── converted/
│   ├── outputs/
│   ├── drafts/
│   ├── backups/
│   └── temp/
└── tests/
    ├── test_templates.py
    ├── test_field_parser.py
    ├── test_documents.py
    ├── test_export.py
    ├── test_word_converter.py
    └── test_integration.py
```

Không bắt buộc tạo lại tất cả file nếu chức năng tương đương đã có. Ưu tiên tái sử dụng code hiện hữu.

---

# 3. ĐỊNH NGHĨA CÚ PHÁP NHÃN

## 3.1. Cú pháp cơ bản

Mẫu Word sử dụng nhãn nằm trong hai dấu ngoặc nhọn.

Ví dụ:

```text
Họ và tên: {{ten}}

Ngày sinh: {{ngay-sinh}}

Lớp: {{lop}}
```

Phần mềm phải tự nhận diện:

| Nhãn | Tên trường nội bộ | Label hiển thị |
|---|---|---|
| `{{ten}}` | ten | Tên |
| `{{ngay-sinh}}` | ngay_sinh | Ngày sinh |
| `{{lop}}` | lop | Lớp |

## 3.2. Quy tắc đặt tên

Hỗ trợ:

- Chữ cái Latin không dấu.
- Chữ số.
- Dấu gạch dưới `_`.
- Dấu gạch ngang `-`.

Regex nhận diện:

```regex
\{\{\s*([a-zA-Z0-9_-]+)\s*\}\}
```

Không chấp nhận tên nhãn rỗng hoặc có ký tự điều khiển.

## 3.3. Quy tắc ánh xạ

Không sử dụng trực tiếp tên có dấu gạch ngang làm tên biến Jinja2.

Ví dụ:

```text
Nhãn trong Word:
{{ngay-sinh}}

Tên nội bộ:
ngay_sinh
```

Khi render, phần mềm tạo context bằng tên nội bộ hợp lệ.

Nhãn gốc phải được ánh xạ chính xác đến trường nội bộ. Không được nhầm lẫn hai nhãn khác nhau.

Ví dụ:

```text
{{ngay-sinh}}
{{ngay_sinh}}
```

Hai nhãn trên được xem là hai trường riêng biệt, không tự động gộp.

## 3.4. Nhãn trùng nhau

Nếu một nhãn xuất hiện nhiều lần trong cùng mẫu:

```text
Tên: {{ten}}

Xác nhận tên: {{ten}}

Người được khai: {{ten}}
```

Phần mềm chỉ tạo một trường `ten`.

Khi thay đổi giá trị trường này, tất cả vị trí tương ứng phải được thay thế.

## 3.5. Tự động tạo Label

Quy tắc:

- `ten` → Tên
- `ngay-sinh` → Ngày sinh
- `ngay_sinh` → Ngày sinh
- `ho_ten` → Họ tên
- `dia_chi` → Địa chỉ
- `lop` → Lớp

Nếu không có từ điển phù hợp, tự chuyển chữ đầu thành chữ hoa và thay dấu phân cách bằng khoảng trắng.

Người dùng được quyền sửa Label sau khi quét.

---

# 4. CHỨC NĂNG FR-01: QUẢN LÝ KHO MẪU WORD

## 4.1. Upload mẫu

Giao diện cho phép:

- Chọn file từ máy tính.
- Kéo thả file vào cửa sổ.
- Chọn nhiều file trong một lần nếu muốn bổ sung nhiều mẫu.
- Đặt tên mẫu.
- Phân nhóm tùy chọn.

Định dạng đầu vào:

- `.doc`
- `.docx`

Giới hạn dung lượng mặc định: 50 MB/file.

Không nhận file giả định dạng bằng cách chỉ đổi phần mở rộng.

## 4.2. Xử lý DOC

Khi tải lên file `.doc`:

1. Kiểm tra file hợp lệ.
2. Xác định bộ chuyển đổi có sẵn.
3. Chuyển sang DOCX.
4. Kiểm tra file DOCX sau chuyển đổi.
5. Quét nhãn.
6. Hiển thị kết quả.
7. Chỉ lưu mẫu chính thức khi người dùng xác nhận.

Ưu tiên LibreOffice chạy chế độ headless.

Có thể hỗ trợ Microsoft Word COM làm phương án dự phòng trên Windows nếu môi trường có cài Microsoft Word.

Nếu không có bộ chuyển đổi:

- Thông báo rõ nguyên nhân.
- Không xóa file nguồn.
- Không tạo mẫu lỗi.
- Hướng dẫn người dùng cài LibreOffice hoặc sử dụng DOCX.

Lưu trữ:

- Giữ file DOC gốc trong khu vực lưu trữ nguồn.
- File DOCX chuyển đổi là file sử dụng chính thức.
- Không ghi đè file gốc.
- Ghi nhận thời gian và kết quả chuyển đổi.

## 4.3. Quét nhãn

Sau khi upload, hệ thống tự động:

1. Mở file DOCX.
2. Quét nội dung.
3. Tìm các nhãn hợp lệ.
4. Loại bỏ nhãn trùng.
5. Tạo danh sách trường.
6. Sinh Label mặc định.
7. Hiển thị cho người dùng kiểm tra.

Phải hỗ trợ:

- Paragraph.
- Table.
- Nested table.
- Header.
- Footer.
- Các section khác nhau.
- Văn bản có định dạng khác nhau.

### Xử lý Word Runs

Word có thể chia một nhãn thành nhiều đoạn định dạng nội bộ.

Ví dụ:

```text
Run 1: {{ngay
Run 2: -sinh}}
```

Phần mềm phải nhận diện được nhãn hoàn chỉnh.

Yêu cầu:

- Không chỉ sử dụng `paragraph.text` để tìm nhãn.
- Có cơ chế xử lý placeholder bị chia giữa nhiều runs.
- Khi thay thế, ưu tiên giữ định dạng của phần văn bản bao quanh.
- Không làm mất nội dung khác trong cùng đoạn.
- Kiểm thử trường hợp nhãn nằm trong bảng.

Các vị trí đặc biệt như Text Box, Shape và SmartArt phải được kiểm tra riêng. Nếu chưa hỗ trợ, phải báo rõ các nhãn chưa nhận diện thay vì âm thầm xuất sai.

## 4.4. Cấu hình trường

Sau khi quét, hiển thị bảng:

| STT | Nhãn | Label | Giá trị mặc định | Bắt buộc |
|---|---|---|---|---|
| 1 | ten | Tên | Nguyễn Văn A | Có |
| 2 | ngay-sinh | Ngày sinh | 16/3/2020 | Không |
| 3 | lop | Lớp | 1D4 | Có |

Người dùng được:

- Sửa Label.
- Sửa giá trị mặc định.
- Chọn kiểu dữ liệu.
- Đánh dấu bắt buộc.
- Thay đổi thứ tự hiển thị.
- Bật/tắt trường hiển thị trong form.

Không cho phép sửa trực tiếp key của nhãn đã quét trong phiên bản MVP.

## 4.5. Quản lý mẫu

Các thao tác:

- Thêm mẫu.
- Đổi tên mẫu.
- Phân nhóm.
- Xem danh sách trường.
- Sửa cấu hình trường.
- Thay thế file mẫu.
- Nhân bản mẫu.
- Bật/tắt mẫu.
- Xóa mẫu.

Khi thay file mẫu:

- Tạo phiên bản mới.
- Không ghi đè phiên bản cũ.
- So sánh danh sách nhãn cũ và mới.
- Thông báo nếu có trường bị xóa hoặc thêm.
- Không làm mất bản nháp cũ.

Khi xóa mẫu, phải kiểm tra các bản nháp và lịch sử xuất đang tham chiếu. Không được xóa dữ liệu lịch sử một cách âm thầm.

---

# 5. CHỨC NĂNG FR-02: QUẢN LÝ GIÁ TRỊ MẶC ĐỊNH

## 5.1. Mục tiêu

Mỗi mẫu có một bộ nội dung mặc định riêng.

Ví dụ mẫu `Tieu-su-1`:

| Trường | Nội dung mặc định |
|---|---|
| ten | Nguyễn Văn A |
| ngay-sinh | 16/3/2020 |
| lop | 1D4 |

## 5.2. Cách lưu

Khi người dùng sửa giá trị mặc định và nhấn Lưu:

- Lưu theo template ID.
- Lưu theo field key.
- Không phụ thuộc vào hồ sơ.
- Không ảnh hưởng đến các mẫu khác.
- Lần tạo văn bản mới tiếp theo sử dụng giá trị này.

## 5.3. Phân biệt dữ liệu

Hệ thống phải phân biệt rõ hai loại dữ liệu:

**A. Source Value**

Giá trị dữ liệu ban đầu.

Ví dụ:

```text
16/3/2020
```

**B. Output Text**

Nội dung thực tế xuất vào Word.

Ví dụ:

```text
Ngày 16 tháng 3 năm 2020
```

Hai dữ liệu này không được dùng chung một trường lưu trữ.

Người dùng có thể thiết lập nội dung mặc định của cả hai.

---

# 6. CHỨC NĂNG FR-03: TẠO VĂN BẢN

## 6.1. Chọn mẫu

Giao diện hiển thị danh sách mẫu:

| Tên mẫu | Nhóm | Số trường | Thao tác |
|---|---|---:|---|
| Tiểu sử 1 | Hành chính | 3 | Tạo văn bản |
| Tờ trình | Hành chính | 8 | Tạo văn bản |
| Báo cáo | Tổng hợp | 12 | Tạo văn bản |

Người dùng chọn một mẫu và nhấn Tạo văn bản.

## 6.2. Khởi tạo form

Khi mở mẫu:

1. Đọc template version đang hoạt động.
2. Đọc field schema.
3. Đọc giá trị mặc định.
4. Tạo các trường nhập liệu.
5. Tạo các vùng chỉnh sửa nội dung xuất.
6. Tạo một bản nháp mới.

## 6.3. Giao diện hai cột

Đây là yêu cầu bắt buộc.

| Cột trái | Cột phải |
|---|---|
| Nhãn / trường dữ liệu | Nội dung thực tế xuất Word |
| Tên | Nguyễn Văn A |
| Ngày sinh | Ngày 16 tháng 3 năm 2020 |
| Lớp | Lớp 1D4 |

Ví dụ giao diện:

```text
+------------------------------------------------------+
| TẠO VĂN BẢN: Tieu-su-1                               |
+-------------------------+----------------------------+
| THÔNG TIN               | NỘI DUNG XUẤT WORD         |
|                         |                            |
| Tên                     | Nguyễn Văn A               |
| [Nguyễn Văn A       ]   | [Nguyễn Văn A          ]   |
|                         |                            |
| Ngày sinh               | Ngày 16 tháng 3 năm 2020   |
| [16/3/2020          ]   | [Ngày 16 tháng 3 năm 2020] |
|                         |                            |
| Lớp                     | Lớp 1D4                    |
| [1D4                ]   | [Lớp 1D4               ]   |
|                         |                            |
+-------------------------+----------------------------+
| [Lưu bản nháp] [Xuất Word] [Đóng]                    |
+------------------------------------------------------+
```

## 6.4. Quy tắc đồng bộ

Khi người dùng thay đổi Source Value:

- Không tự ghi đè Output Text nếu Output Text đã được chỉnh sửa thủ công.
- Nếu Output Text chưa từng được người dùng chỉnh sửa, có thể cập nhật theo giá trị mới.
- Phải có cách nhận biết nội dung đã được chỉnh sửa thủ công.

Đề xuất sử dụng cờ:

```text
output_is_customized = 0 hoặc 1
```

Ví dụ:

Ban đầu:

```text
Source Value: 16/3/2020
Output Text: 16/3/2020
```

Người dùng sửa Output Text:

```text
Ngày 16 tháng 3 năm 2020
```

Sau đó Source Value thay đổi thành:

```text
17/3/2020
```

Output Text đã tùy chỉnh không bị tự động ghi đè. Người dùng chủ động sửa tiếp.

## 6.5. Trường bắt buộc

Nếu trường được đánh dấu bắt buộc:

- Kiểm tra Source Value hoặc Output Text theo quy tắc đã cấu hình.
- Không cho xuất nếu nội dung bắt buộc còn trống.
- Hiển thị chính xác tên trường bị thiếu.
- Đưa con trỏ về trường cần sửa.

Không bắt buộc phải điền tất cả trường nếu trường không được đánh dấu required.

## 6.6. Tên văn bản

Khi tạo bản nháp, cho phép đặt tên văn bản.

Ví dụ:

```text
Tiểu sử Nguyễn Văn A
```

Tên này được sử dụng làm tên file xuất mặc định.

---

# 7. CHỨC NĂNG FR-04: LƯU VÀ QUẢN LÝ BẢN NHÁP

## 7.1. Mục tiêu

Đây là một trong những chức năng quan trọng nhất của HTST 4.0.

Mỗi lần người dùng tạo văn bản từ mẫu sẽ có một bản nháp riêng.

Ví dụ:

```text
Mẫu: Tieu-su-1

Bản nháp 1: Nguyễn Văn A
Bản nháp 2: Nguyễn Văn B
Bản nháp 3: Nguyễn Văn C
```

Không được lưu dữ liệu của ba văn bản vào chung một bản ghi.

## 7.2. Lưu tự động

Phần mềm tự động lưu bản nháp sau khi người dùng thay đổi nội dung.

Yêu cầu:

- Không lưu liên tục mỗi ký tự gây chậm giao diện.
- Có cơ chế debounce khoảng 500–1000 ms.
- Khi chuyển mẫu hoặc đóng màn hình, phải lưu các thay đổi đang chờ.
- Nếu lỗi lưu, hiển thị cảnh báo.
- Có nút Lưu bản nháp thủ công.

Không được thông báo đã lưu khi database chưa xác nhận transaction thành công.

## 7.3. Mở lại bản nháp

Người dùng có thể:

- Mở bản nháp.
- Sửa Source Value.
- Sửa Output Text.
- Lưu lại.
- Xuất lại Word.

Khi mở lại:

- Khôi phục đúng nội dung.
- Khôi phục đúng trường.
- Khôi phục đúng phiên bản mẫu đã dùng.
- Không tự động lấy nội dung mặc định mới đè lên bản nháp cũ.

## 7.4. Tạo mới và nhân bản

Cung cấp hai thao tác riêng:

**Tạo văn bản mới:**

- Tạo bản nháp mới.
- Lấy nội dung mặc định hiện tại của mẫu.

**Nhân bản bản nháp:**

- Sao chép dữ liệu từ bản nháp cũ.
- Tạo ID mới.
- Không sửa bản nháp nguồn.

---

# 8. CHỨC NĂNG FR-05: XUẤT WORD

## 8.1. Quy tắc xuất

Khi người dùng nhấn Xuất Word:

1. Lưu bản nháp hiện tại.
2. Kiểm tra trường bắt buộc.
3. Load đúng phiên bản mẫu.
4. Load Output Text của từng trường.
5. Xây dựng context.
6. Render file DOCX.
7. Kiểm tra file kết quả.
8. Lưu vào thư mục outputs.
9. Ghi nhận lịch sử xuất.
10. Thông báo kết quả.

## 8.2. Dữ liệu đưa vào Word

Chỉ sử dụng Output Text để thay thế nhãn.

Ví dụ:

```text
{{ten}}       -> Nguyễn Văn A

{{ngay-sinh}} -> Ngày 16 tháng 3 năm 2020

{{lop}}       -> Lớp 1D4
```

Không được lấy Source Value để thay thế nếu Output Text đã được chỉnh sửa.

## 8.3. Giữ nguyên định dạng

Yêu cầu:

- Giữ font chữ.
- Giữ cỡ chữ.
- Giữ màu sắc.
- Giữ căn lề.
- Giữ in đậm/in nghiêng/gạch chân.
- Giữ bảng biểu.
- Giữ kích thước trang.
- Giữ header/footer.
- Giữ hình ảnh.
- Giữ ngắt trang.
- Giữ section.
- Không làm thay đổi bố cục không liên quan đến nhãn.

Phải kiểm thử trên file Word thực tế.

Không được tuyên bố giữ nguyên tuyệt đối mọi thành phần Word nếu thư viện không hỗ trợ. Các thành phần như Text Box, Shape, SmartArt, OLE hoặc trường đặc biệt phải có kết quả kiểm thử riêng.

## 8.4. Quy tắc đặt tên file

Mặc định:

```text
<TenVanBan>_<YYYYMMDD>_<HHMMSS>.docx
```

Ví dụ:

```text
Tieu-su-Nguyen-Van-A_20261204_143000.docx
```

Cho phép người dùng sửa tên file trước khi xuất.

Không cho phép tên file chứa các ký tự không hợp lệ của Windows.

## 8.5. Không ghi đè

Khi xuất lại:

- Không ghi đè file Word đã xuất trước đó.
- Tạo file mới.
- Giữ lại lịch sử các lần xuất.
- Bản nháp tiếp tục được cập nhật.

## 8.6. Mở file sau khi xuất

Sau khi xuất thành công, hiển thị:

- Tên file.
- Đường dẫn lưu.
- Nút Mở file.
- Nút Mở thư mục.
- Nút Xuất lại.

---

# 9. CHỨC NĂNG FR-06: QUẢN LÝ LỊCH SỬ

## 9.1. Danh sách bản nháp

Hiển thị:

| Tên văn bản | Mẫu | Ngày sửa | Trạng thái |
|---|---|---|---|
| Tiểu sử Nguyễn Văn A | Tieu-su-1 | 04/12/2026 | Đã xuất |
| Tiểu sử Nguyễn Văn B | Tieu-su-1 | 04/12/2026 | Bản nháp |

Cho phép tìm kiếm theo:

- Tên văn bản.
- Tên mẫu.
- Ngày tạo.
- Ngày chỉnh sửa.

## 9.2. Lịch sử xuất

Mỗi lần xuất lưu:

- Draft ID.
- Template version ID.
- Tên file.
- Đường dẫn.
- Thời gian xuất.
- Snapshot dữ liệu tại thời điểm xuất.
- Trạng thái thành công/thất bại.

Không cần xây dựng hệ thống quản lý hồ sơ hay quy trình.

---

# 10. THIẾT KẾ DATABASE

## 10.1. Nguyên tắc

- Giữ database SQLite hiện có.
- Không xóa database cũ.
- Không reset dữ liệu.
- Sử dụng migration có version.
- Có backup trước khi migration.
- Không sửa schema trực tiếp mà không có migration script.

## 10.2. Các bảng hiện có được giữ lại

| Bảng | Xử lý |
|---|---|
| templates | Giữ và mở rộng |
| template_versions | Giữ và mở rộng |
| dossiers | Giữ dữ liệu cũ, không sử dụng trong luồng mới |
| workflows | Giữ dữ liệu cũ, không sử dụng |
| workflow_steps | Giữ dữ liệu cũ, không sử dụng |
| dossier_documents | Giữ dữ liệu cũ, không sử dụng trong luồng mới |
| dossier_field_values | Giữ dữ liệu cũ, không sử dụng trong luồng mới |
| legal_bases | Giữ dữ liệu cũ |
| catalog_types | Giữ dữ liệu cũ |
| catalog_entries | Giữ dữ liệu cũ |

Không cần tiếp tục phát triển các bảng cũ nếu không phục vụ trực tiếp yêu cầu mới.

## 10.3. Bảng template_fields

Lưu danh sách trường của từng phiên bản mẫu.

```sql
CREATE TABLE template_fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_version_id INTEGER NOT NULL,
    field_key TEXT NOT NULL,
    internal_key TEXT NOT NULL,
    field_label TEXT NOT NULL,
    field_type TEXT DEFAULT 'TEXT',
    is_required INTEGER DEFAULT 0,
    is_visible INTEGER DEFAULT 1,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,

    FOREIGN KEY (template_version_id)
        REFERENCES template_versions(id),

    UNIQUE(template_version_id, field_key)
);
```

## 10.4. Bảng template_field_defaults

Lưu nội dung mặc định theo mẫu.

```sql
CREATE TABLE template_field_defaults (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    field_key TEXT NOT NULL,
    source_value TEXT,
    output_text TEXT,
    output_is_customized INTEGER DEFAULT 0,
    updated_at TEXT NOT NULL,

    FOREIGN KEY (template_id)
        REFERENCES templates(id),

    UNIQUE(template_id, field_key)
);
```

## 10.5. Bảng document_drafts

```sql
CREATE TABLE document_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    template_version_id INTEGER NOT NULL,
    document_name TEXT NOT NULL,
    status TEXT DEFAULT 'DRAFT',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,

    FOREIGN KEY (template_id)
        REFERENCES templates(id),

    FOREIGN KEY (template_version_id)
        REFERENCES template_versions(id)
);
```

## 10.6. Bảng draft_field_values

```sql
CREATE TABLE draft_field_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_id INTEGER NOT NULL,
    field_key TEXT NOT NULL,
    source_value TEXT,
    output_text TEXT,
    output_is_customized INTEGER DEFAULT 0,
    updated_at TEXT NOT NULL,

    FOREIGN KEY (draft_id)
        REFERENCES document_drafts(id)
        ON DELETE CASCADE,

    UNIQUE(draft_id, field_key)
);
```

## 10.7. Bảng export_history

```sql
CREATE TABLE export_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_id INTEGER NOT NULL,
    template_version_id INTEGER NOT NULL,
    output_filename TEXT NOT NULL,
    output_path TEXT NOT NULL,
    snapshot_json TEXT NOT NULL,
    status TEXT NOT NULL,
    error_message TEXT,
    exported_at TEXT NOT NULL,

    FOREIGN KEY (draft_id)
        REFERENCES document_drafts(id),

    FOREIGN KEY (template_version_id)
        REFERENCES template_versions(id)
);
```

## 10.8. Quy tắc snapshot

Snapshot phải chứa:

- Template ID.
- Template version ID.
- Tên văn bản.
- Tất cả field key.
- Source Value.
- Output Text.
- Thời gian xuất.

Khi mở lịch sử xuất, người dùng có thể xem lại dữ liệu đã sử dụng.

Không được phụ thuộc vào giá trị mặc định hiện tại để tái tạo lịch sử cũ.

---

# 11. GIAO DIỆN NGƯỜI DÙNG

## 11.1. Menu chính

Chỉ giữ 4 mục:

1. Tổng quan.
2. Kho mẫu Word.
3. Tạo văn bản.
4. Bản nháp và lịch sử.

Bỏ khỏi điều hướng chính:

- Hồ sơ công việc.
- Quy trình.
- Danh mục dùng chung.
- Căn cứ pháp lý.

Sao lưu có thể đặt trong menu Cài đặt.

## 11.2. Màn hình tổng quan

Hiển thị:

- Tổng số mẫu.
- Tổng số bản nháp.
- Tổng số văn bản đã xuất.
- Danh sách mẫu sử dụng gần đây.
- Danh sách bản nháp chỉnh sửa gần đây.
- Nút Tạo văn bản nhanh.

## 11.3. Màn hình kho mẫu

Các thành phần:

- Tìm kiếm.
- Lọc theo nhóm.
- Nút Thêm mẫu.
- Danh sách mẫu.
- Số trường của mỗi mẫu.
- Ngày cập nhật.
- Menu sửa/xóa/nhân bản.

## 11.4. Màn hình cấu hình mẫu

Hiển thị:

- Tên mẫu.
- File DOCX.
- Danh sách nhãn.
- Label.
- Giá trị mặc định.
- Nội dung xuất mặc định.
- Kiểu dữ liệu.
- Bắt buộc.
- Thứ tự hiển thị.

## 11.5. Màn hình tạo văn bản

Thiết kế chia đôi:

- Cột trái: Nhãn và Source Value.
- Cột phải: Output Text.
- Thanh công cụ phía dưới: Lưu, Xem trước, Xuất Word.

Cột nội dung xuất phải hỗ trợ chỉnh sửa trực tiếp.

Đối với trường văn bản dài, sử dụng QTextEdit thay vì QLineEdit.

Giao diện phải có thanh cuộn độc lập hoặc phù hợp cho tài liệu có nhiều trường.

## 11.6. Phong cách thiết kế

- Màu chủ đạo: xanh dương chuyên nghiệp.
- Nền sáng.
- Font chữ dễ đọc, hỗ trợ tiếng Việt.
- Không sử dụng quá nhiều biểu tượng trang trí.
- Nút thao tác rõ ràng.
- Không hiển thị quá nhiều thông tin kỹ thuật cho người dùng.

---

# 12. YÊU CẦU PHI CHỨC NĂNG

## 12.1. Hiệu năng

| Chỉ tiêu | Mục tiêu |
|---|---|
| Khởi động ứng dụng | ≤ 3 giây |
| Mở danh sách 500 mẫu/bản nháp | ≤ 2 giây |
| Quét DOCX dung lượng 10 MB | ≤ 3 giây |
| Tạo form 100 trường | ≤ 1 giây |
| Lưu bản nháp | ≤ 1 giây |
| Xuất DOCX thông thường | ≤ 5 giây |
| Bộ nhớ RAM khi sử dụng cơ bản | ≤ 250 MB |

Các chỉ tiêu phụ thuộc cấu hình máy và độ phức tạp của tài liệu.

## 12.2. Tính ổn định

- Không crash khi người dùng upload file lỗi.
- Không làm hỏng file mẫu gốc.
- Không mất bản nháp khi xuất lỗi.
- Không mất dữ liệu khi đóng ứng dụng bình thường.
- Ghi log các lỗi xử lý Word.
- Có transaction khi lưu database.

## 12.3. Bảo mật dữ liệu

- Hoạt động offline.
- Không tự động upload tài liệu lên Internet.
- Không gửi nội dung văn bản đến dịch vụ bên ngoài.
- Chỉ đọc file do người dùng lựa chọn.
- Không thực thi macro trong file Word.
- Kiểm tra phần mở rộng và chữ ký định dạng file.
- Giới hạn dung lượng và xử lý file lỗi an toàn.

## 12.4. Tương thích

- Windows 10.
- Windows 11.
- Python 3.10+ khi chạy source.
- EXE độc lập khi đóng gói.
- Microsoft Office 2010 trở lên đối với file xuất DOCX.
- LibreOffice được hỗ trợ cho chuyển đổi DOC.

---

# 13. KIỂM THỬ VÀ NGHIỆM THU

## 13.1. Unit Test

### Nhóm A: Scanner

| ID | Nội dung kiểm thử | Kết quả mong đợi |
|---|---|---|
| UT-01 | Quét `{{ten}}` | Nhận diện ten |
| UT-02 | Quét `{{ngay-sinh}}` | Nhận diện ngay-sinh |
| UT-03 | Quét `{{ngay_sinh}}` | Nhận diện ngay_sinh |
| UT-04 | Nhãn lặp lại | Chỉ tạo một trường |
| UT-05 | Không có nhãn | Báo mẫu không có trường |
| UT-06 | Nhãn sai cú pháp | Không tạo trường giả |
| UT-07 | Nhãn chia nhiều runs | Nhận diện đúng |
| UT-08 | Nhãn trong bảng | Nhận diện đúng |
| UT-09 | Nhãn trong header/footer | Nhận diện đúng |
| UT-10 | Nhãn trong nested table | Nhận diện đúng |

### Nhóm B: Field Parser

| ID | Nội dung kiểm thử | Kết quả mong đợi |
|---|---|---|
| UT-11 | Ánh xạ ngay-sinh | Thành ngay_sinh |
| UT-12 | Hai nhãn khác nhau | Không gộp |
| UT-13 | Sinh Label | Đúng tên hiển thị |
| UT-14 | Trường required | Kiểm tra đúng |
| UT-15 | Giá trị rỗng | Xử lý đúng |
| UT-16 | Nội dung Unicode | Không lỗi tiếng Việt |

### Nhóm C: Database

| ID | Nội dung kiểm thử | Kết quả mong đợi |
|---|---|---|
| UT-17 | Lưu mặc định | Lưu thành công |
| UT-18 | Cập nhật mặc định | Không tạo bản ghi trùng |
| UT-19 | Tạo hai bản nháp | Hai ID riêng |
| UT-20 | Lưu bản nháp | Khôi phục đúng |
| UT-21 | Nhân bản bản nháp | ID mới, dữ liệu độc lập |
| UT-22 | Snapshot | Dữ liệu đầy đủ |
| UT-23 | Template version | Bản nháp cũ giữ phiên bản cũ |

### Nhóm D: Word Export

| ID | Nội dung kiểm thử | Kết quả mong đợi |
|---|---|---|
| UT-24 | Thay nhãn đơn giản | Đúng nội dung |
| UT-25 | Nhãn có dấu gạch ngang | Render thành công |
| UT-26 | Nhãn xuất hiện nhiều vị trí | Thay toàn bộ |
| UT-27 | Output Text khác Source Value | Xuất Output Text |
| UT-28 | Output Text tiếng Việt | Không lỗi mã hóa |
| UT-29 | Thiếu trường bắt buộc | Chặn xuất |
| UT-30 | Xuất lại | Tạo file mới |

## 13.2. Integration Test

| ID | Kịch bản | Kết quả mong đợi |
|---|---|---|
| IT-01 | Upload DOCX có 3 nhãn | Nhận đủ 3 trường |
| IT-02 | Upload DOC cũ | Chuyển sang DOCX |
| IT-03 | Cấu hình mẫu | Lưu đúng schema |
| IT-04 | Cấu hình mặc định | Lần tạo sau tự điền |
| IT-05 | Tạo văn bản | Form đúng trường |
| IT-06 | Chỉnh Output Text | Nội dung cập nhật |
| IT-07 | Đóng và mở lại bản nháp | Khôi phục đúng |
| IT-08 | Xuất Word | File đúng dữ liệu |
| IT-09 | Sửa và xuất lại | File mới có nội dung mới |
| IT-10 | Hai bản nháp cùng mẫu | Không ghi đè dữ liệu nhau |
| IT-11 | Cập nhật phiên bản mẫu | Bản nháp cũ không bị thay đổi |
| IT-12 | Lỗi xuất Word | Bản nháp vẫn còn |

## 13.3. End-to-End Test bắt buộc

Sử dụng mẫu thực tế:

**Tieu-su-1.docx**

Nội dung:

```text
THÔNG TIN CÁ NHÂN

Họ và tên: {{ten}}

Ngày sinh: {{ngay-sinh}}

Lớp: {{lop}}
```

Thực hiện:

**Bước 1:** Upload mẫu.

Kết quả phải có 3 trường:

- ten
- ngay-sinh
- lop

**Bước 2:** Cấu hình mặc định.

```text
ten: Nguyễn Văn A
ngay-sinh: 16/3/2020
lop: 1D4
```

**Bước 3:** Mở tạo văn bản.

Các form tự động xuất hiện.

**Bước 4:** Chỉnh Output Text.

```text
ten: Nguyễn Văn A

ngay-sinh: Ngày 16 tháng 3 năm 2020

lop: Lớp 1D4
```

**Bước 5:** Xuất Word.

File phải có nội dung:

```text
THÔNG TIN CÁ NHÂN

Họ và tên: Nguyễn Văn A

Ngày sinh: Ngày 16 tháng 3 năm 2020

Lớp: Lớp 1D4
```

**Bước 6:** Mở lại bản nháp.

Nội dung đã chỉnh sửa phải được khôi phục nguyên vẹn.

**Bước 7:** Sửa ngày sinh.

```text
Ngày 17 tháng 3 năm 2020
```

**Bước 8:** Xuất lại.

File mới phải có ngày sinh mới.

File cũ không bị ghi đè.

Bản nháp phải giữ nội dung mới nhất.

**Bước 9:** Tạo bản nháp khác.

Nhập Nguyễn Văn B.

Bản nháp của Nguyễn Văn A không được thay đổi.

Đây là kịch bản nghiệm thu quan trọng nhất.

## 13.4. Kiểm thử dữ liệu thực tế

Ngoài mẫu đơn giản, phải sử dụng tối thiểu:

1. Một file DOC cũ.
2. Một file DOCX có bảng.
3. Một file có header/footer.
4. Một file có nhãn định dạng đậm/nghiêng.
5. Một file có nhãn bị chia runs.
6. Một file có nhiều section.
7. Một file có nhiều nhãn và nội dung tiếng Việt dài.

Phải mở các file xuất bằng Microsoft Word để kiểm tra trực quan.

---

# 14. MIGRATION VÀ TƯƠNG THÍCH DỮ LIỆU CŨ

## 14.1. Yêu cầu bắt buộc

HTST hiện có database và dữ liệu mẫu.

Không được xóa hoặc khởi tạo lại database.

## 14.2. Migration

Thực hiện:

1. Sao lưu database hiện tại.
2. Kiểm tra cấu trúc bảng.
3. Tạo các bảng mới.
4. Bổ sung các cột cần thiết.
5. Không xóa bảng cũ.
6. Giữ nguyên mẫu Word hiện có.
7. Giữ nguyên dữ liệu field schema.
8. Kiểm tra đường dẫn file mẫu.
9. Chạy kiểm thử dữ liệu sau migration.

## 14.3. Xử lý mẫu cũ

Các mẫu đã có trong HTST v3.1 phải tiếp tục sử dụng được.

Nếu schema cũ thiếu trường mới:

- Tự bổ sung giá trị mặc định hợp lệ.
- Không yêu cầu upload lại mẫu.
- Không làm mất cấu hình cũ.

## 14.4. Rollback

Nếu migration thất bại:

- Không tiếp tục khởi động ứng dụng với schema chưa hoàn chỉnh.
- Khôi phục backup nếu cần.
- Ghi log nguyên nhân.
- Thông báo cho người dùng.

---

# 15. KẾ HOẠCH TRIỂN KHAI

Không triển khai nhiều tính năng ngoài phạm vi. Ưu tiên hoàn thành luồng tạo văn bản thực tế.

## Phase 1 – Kiểm tra và ổn định nền tảng

- Kiểm tra toàn bộ source hiện tại.
- Kiểm tra database.
- Kiểm tra module scanner.
- Kiểm tra module export.
- Sao lưu database.
- Xác định các chức năng cần giữ.
- Xây dựng migration.

Điều kiện hoàn thành: Không có thay đổi phá vỡ hệ thống cũ.

## Phase 2 – DOC/DOCX và Template Scanner

- Upload DOC.
- Upload DOCX.
- Chuyển DOC sang DOCX.
- Quét nhãn.
- Xử lý nhãn chia runs.
- Tạo field schema.
- Lưu phiên bản mẫu.

Điều kiện hoàn thành: Upload và nhận diện đúng nhãn trong các file kiểm thử.

## Phase 3 – Quản lý mặc định

- Xây dựng template_fields.
- Xây dựng template_field_defaults.
- Cấu hình Label.
- Cấu hình Source Value.
- Cấu hình Output Text.
- Lưu và khôi phục.

Điều kiện hoàn thành: Mỗi mẫu có bộ mặc định độc lập.

## Phase 4 – Document Editor

- Xây dựng document_panel.
- Xây dựng document_editor.
- Tạo form động.
- Tạo vùng chỉnh sửa nội dung xuất.
- Đồng bộ Source Value và Output Text.
- Tự lưu bản nháp.
- Mở lại bản nháp.
- Nhân bản bản nháp.

Điều kiện hoàn thành: Chỉnh sửa và khôi phục bản nháp chính xác.

## Phase 5 – Word Export

- Kết nối editor với export.py.
- Render theo Output Text.
- Giữ định dạng.
- Đặt tên file.
- Không ghi đè.
- Lưu lịch sử.
- Mở file và thư mục sau khi xuất.

Điều kiện hoàn thành: Xuất đúng nội dung, đúng mẫu và giữ được bố cục.

## Phase 6 – Hoàn thiện giao diện và đóng gói

- Tinh gọn sidebar.
- Loại bỏ các mục không sử dụng khỏi điều hướng.
- Hoàn thiện giao diện tiếng Việt.
- Kiểm thử Windows 10/11.
- Đóng gói PyInstaller.
- Kiểm thử EXE trên máy không cài Python.
- Kiểm thử sao lưu/khôi phục.

Điều kiện hoàn thành: Có bộ cài hoặc EXE sử dụng được độc lập.

---

# 16. TIÊU CHÍ NGHIỆM THU CUỐI CÙNG

HTST 4.0 chỉ được coi là hoàn thành khi đáp ứng toàn bộ các điều kiện dưới đây.

| STT | Tiêu chí | Bắt buộc |
|---|---|---|
| 1 | Upload DOCX | Có |
| 2 | Upload DOC | Có |
| 3 | Tự chuyển DOC sang DOCX | Có |
| 4 | Tự nhận diện nhãn | Có |
| 5 | Nhận diện nhãn trùng và không tạo trường trùng | Có |
| 6 | Nhận diện nhãn bị chia runs trong phạm vi hỗ trợ | Có |
| 7 | Tạo form tự động | Có |
| 8 | Sửa Label | Có |
| 9 | Lưu nội dung mặc định | Có |
| 10 | Mỗi mẫu có bộ mặc định riêng | Có |
| 11 | Có Source Value và Output Text độc lập | Có |
| 12 | Sửa Output Text trực tiếp | Có |
| 13 | Tự lưu bản nháp | Có |
| 14 | Mở lại bản nháp chính xác | Có |
| 15 | Hai bản nháp độc lập | Có |
| 16 | Xuất Word đúng Output Text | Có |
| 17 | Không ghi đè file cũ | Có |
| 18 | Giữ định dạng mẫu trong phạm vi hỗ trợ | Có |
| 19 | Database cũ không bị mất | Có |
| 20 | EXE chạy độc lập | Có |

**Điều kiện loại trừ:**

- Không được có lỗi làm sai nội dung văn bản.
- Không được mất bản nháp khi xuất thất bại.
- Không được ghi đè mẫu gốc.
- Không được để dữ liệu hai bản nháp lẫn nhau.
- Không được chỉ kiểm thử bằng dữ liệu giả lập mà bỏ qua file Word thực tế.

---

# 17. BÀN GIAO SẢN PHẨM

Coder phải bàn giao:

1. Source code HTST 4.0 hoàn chỉnh.
2. Database migration scripts.
3. File requirements.txt cập nhật.
4. Bộ test tự động.
5. Báo cáo kiểm thử.
6. File HTST.exe.
7. Hướng dẫn cài đặt và sử dụng.
8. Hướng dẫn backup/restore.
9. Báo cáo các giới hạn xử lý định dạng Word đã kiểm thử.

## 17.1. Báo cáo nghiệm thu bắt buộc

Báo cáo theo định dạng:

```text
HTST 4.0 – IMPLEMENTATION REPORT

1. TỔNG QUAN
- Phiên bản:
- Ngày hoàn thành:
- Trạng thái:

2. FILE ĐÃ THAY ĐỔI
- Danh sách file sửa:
- Danh sách file mới:
- Danh sách file giữ nguyên:

3. DATABASE
- Migration:
- Backup:
- Kiểm tra dữ liệu cũ:

4. CHỨC NĂNG
- Upload DOC:
- Upload DOCX:
- Scanner:
- Form động:
- Lưu mặc định:
- Lưu bản nháp:
- Xuất Word:

5. KIỂM THỬ
- Tổng số test:
- Passed:
- Failed:
- Skipped:

6. END-TO-END
- Upload mẫu:
- Nhận diện nhãn:
- Tạo form:
- Chỉnh sửa:
- Lưu:
- Mở lại:
- Xuất:
- Xuất lại:

7. ĐÓNG GÓI
- EXE:
- Kiểm tra Windows:
- Kiểm tra máy không cài Python:

8. LỖI CÒN TỒN TẠI
- Danh sách lỗi:
- Mức độ:
- Hướng xử lý:

9. KẾT LUẬN
- Đạt / Không đạt nghiệm thu.
```

---

# 18. CHỈ THỊ TRIỂN KHAI CHO CODER

Đây là bản nâng cấp trên nền HTST hiện có, không phải dự án mới.

Các yêu cầu bắt buộc:

1. Đọc toàn bộ source code hiện tại trước khi sửa.
2. Đọc SRS HTST v3.1 và tài liệu trạng thái hiện tại.
3. Giữ lại module và chức năng đang hoạt động tốt.
4. Không viết lại toàn bộ database.
5. Không tự ý đổi PySide6, SQLite hoặc Python.
6. Không tạo thêm kiến trúc phức tạp không cần thiết.
7. Không mở rộng sang AI, Cloud, quy trình hay quản lý hồ sơ.
8. Hoàn thiện đầy đủ luồng upload → scan → form → edit → save → export.
9. Phải chạy kiểm thử thực tế trên file Word.
10. Không báo hoàn thành nếu chưa có kết quả test và báo cáo nghiệm thu.

**Ưu tiên chất lượng:** Một mẫu Word bất kỳ có các nhãn hợp lệ phải có thể được tải lên, tự động tạo form, chỉnh sửa nội dung, lưu bản nháp và xuất ra file Word chính xác mà không cần coder can thiệp.

**Mục tiêu cuối cùng:** Người dùng không cần hiểu Python, Jinja2, database hoặc cấu trúc code. Chỉ cần biết cách tạo nhãn trong Word và sử dụng HTST để tạo văn bản.