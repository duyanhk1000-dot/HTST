# Cap nhat HTST: thay the the kieu VBA (v4.1)

Chep de len thu muc `src/` cua du an (giu nguyen cau truc):

| File | Loai | Noi dung |
|---|---|---|
| src/docx_engine.py | MOI | Quet / thay the the {{...}} moi vung (than, bang long, textbox, header, footer, footnote, endnote), the bi chia run |
| src/field_parser.py | THAY | Dung docx_engine, tuy chon trong the, suy doan kieu theo tu |
| src/export.py | THAY | Bo docxtpl; dung docx_engine; ten file {{TenFile}}; khong ghi de |
| src/field_links.py | MOI | Lien ket o chon <-> danh muc (ds:, lay:) |
| src/ui/document_editor.py | THAY | O chon, o nhieu dong, tu dien o phu thuoc |
| src/ui/catalog_panel.py | THAY | Them loai tu DB; o "Du lieu lien ket" |
| tests/test_docx_engine.py | MOI | 11 test (python -m unittest tests.test_docx_engine -v) |

Khong can doi DB, khong can them bang. docxtpl co the go khoi requirements.txt
neu khong dung o cho khac.

Cu phap the: {{ten}} | {{ten|ml}} | {{ngay|date}} | {{tien|tien}} | {{ten|hoa}} | {{x|bat}}
             {{khonhap|ds:kho}}  +  {{diachi-khonhap|lay:khonhap.dia_chi}}
Du lieu lien ket (o "Du lieu lien ket" trong man hinh Danh muc): dia_chi=Ha Noi; sdt=090...
