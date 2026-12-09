# -*- coding: utf-8 -*-
"""Chay: python -m unittest tests.test_docx_engine -v   (tu thu muc goc, co src/ trong sys.path)"""
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn

from docx_engine import make_resolver, normalize_key, replace_tags, scan_tags, split_tag
from field_parser import parse_template_fields
from field_links import lookup, parse_attrs, resolve_links

W = nsdecls("w")


def _all_text(path):
    """Gom moi w:t cua moi part de kiem tra."""
    out = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.startswith("word/") and n.endswith(".xml"):
                out.append(z.read(n).decode("utf8"))
    return "\n".join(out)


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = os.path.join(self.tmp, "mau.docx")
        self.dst = os.path.join(self.tmp, "kq.docx")

    def _build(self):
        d = Document()
        d.add_paragraph("Kho nhap: {{khonhap}} - Dia chi: {{diachi-khonhap}}")
        # the bi chia 3 run, o giua in dam
        p = d.add_paragraph()
        p.add_run("Nguoi ky: {{ ")
        mid = p.add_run("nguoi_ky")
        mid.bold = True
        p.add_run(" }} xong")
        # bang + bang long
        t = d.add_table(rows=1, cols=1)
        cell = t.cell(0, 0)
        cell.paragraphs[0].add_run("Trong bang {{Ten Don Vi}}")
        inner = cell.add_table(rows=1, cols=1)
        inner.cell(0, 0).paragraphs[0].add_run("Bang long {{noidung|ml}}")
        # header / footer
        d.sections[0].header.paragraphs[0].text = "Header {{khonhap}}"
        d.sections[0].footer.paragraphs[0].text = "Footer {{SoVB}}"
        # textbox (VML) trong 1 doan
        tb = d.add_paragraph("Co textbox: ")
        tb.add_run()._r.append(parse_xml(
            '<w:pict %s xmlns:v="urn:schemas-microsoft-com:vml"><v:shape><v:textbox>'
            '<w:txbxContent><w:p><w:r><w:t>Hop {{TextBoxTag}}</w:t></w:r></w:p></w:txbxContent>'
            '</v:textbox></v:shape></w:pict>' % W))
        # the ma: {{ o doan nay, }} o doan khac => KHONG duoc coi la the
        d.add_paragraph("mo {{ chua dong")
        d.add_paragraph("dong }} roi")
        # the khong co gia tri
        d.add_paragraph("Thieu: {{khong_co}}")
        d.save(self.src)

    def test_scan_all_areas_and_ghost(self):
        self._build()
        tags = scan_tags(self.src)
        keys = [normalize_key(split_tag(t)[0]) for t in tags]
        for k in ["khonhap", "diachikhonhap", "nguoi_ky", "ten_don_vi", "noidung",
                  "sovb", "textboxtag", "khong_co"]:
            self.assertIn(k, keys, k)
        self.assertNotIn("chua dong", " ".join(tags))
        self.assertEqual(keys.count("khonhap"), 2)  # than + header

    def test_replace_everywhere(self):
        self._build()
        ctx = {"khonhap": "Kho A", "diachikhonhap": "Ha Noi", "nguoi_ky": "Nguyen Van An",
               "ten_don_vi": "Cong ty ABC", "noidung": "dong1\ndong2",
               "sovb": "015/2026", "textboxtag": "TB"}
        rep = replace_tags(self.src, self.dst, make_resolver(ctx))
        self.assertEqual(rep["missing"], ["{{khong_co}}"])
        xml = _all_text(self.dst)
        for s in ["Kho A", "Ha Noi", "Nguyen Van An", "Cong ty ABC", "015/2026", "Hop TB"]:
            self.assertIn(s, xml, s)
        self.assertIn("<w:br/>", xml)             # xuong dong
        self.assertIn("{{khong_co}}", xml)        # giu nguyen the thieu
        self.assertNotIn("{{khonhap}}", xml)
        self.assertIn("mo {{ chua dong", xml)     # the ma khong bi dung toi

    def test_split_run_keeps_first_run_format(self):
        self._build()
        replace_tags(self.src, self.dst, make_resolver({"nguoi_ky": "AN"}))
        d = Document(self.dst)
        p = [x for x in d.paragraphs if x.text.startswith("Nguoi ky")][0]
        self.assertEqual(p.text, "Nguoi ky: AN xong")

    def test_value_with_braces_not_replaced_again(self):
        self._build()
        replace_tags(self.src, self.dst, make_resolver({"khonhap": "{{diachi-khonhap}}",
                                                       "diachikhonhap": "X"}))
        self.assertIn("{{diachi-khonhap}}", _all_text(self.dst))

    def test_template_not_modified(self):
        self._build()
        before = open(self.src, "rb").read()
        replace_tags(self.src, self.dst, make_resolver({"khonhap": "A"}))
        self.assertEqual(before, open(self.src, "rb").read())

    def test_options(self):
        d = Document()
        d.add_paragraph("{{ten|hoa}} / {{so|tien}}")
        d.save(self.src)
        replace_tags(self.src, self.dst, make_resolver({"ten": "abc", "so": "1250000"}))
        self.assertEqual(Document(self.dst).paragraphs[0].text, "ABC / 1.250.000")

    def test_footnotes_raw_part(self):
        d = Document()
        d.add_paragraph("Than")
        d.save(self.src)
        # chen footnotes.xml thu cong
        tmp2 = os.path.join(self.tmp, "fn.docx")
        with zipfile.ZipFile(self.src) as zin, zipfile.ZipFile(tmp2, "w") as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "[Content_Types].xml":
                    data = data.replace(b"</Types>", b'<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/></Types>')
                if item.filename == "word/_rels/document.xml.rels":
                    data = data.replace(b"</Relationships>", b'<Relationship Id="rIdFN" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/></Relationships>')
                zout.writestr(item, data)
            zout.writestr("word/footnotes.xml",
                          '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                          '<w:footnotes %s><w:footnote w:id="1"><w:p><w:r><w:t>Chu thich {{fn}}</w:t></w:r></w:p></w:footnote></w:footnotes>' % W)
        self.assertIn("{{fn}}", scan_tags(tmp2))
        replace_tags(tmp2, self.dst, make_resolver({"fn": "OK"}))
        self.assertIn("Chu thich OK", _all_text(self.dst))

    def test_parser_types_and_options(self):
        d = Document()
        d.add_paragraph("{{noi_dung}} {{nguoi_giao}} {{ngay_ky}} {{tong_tien}} {{loai_hd}}")
        d.add_paragraph("{{khonhap|ds:kho}} {{diachi-khonhap|lay:khonhap.dia_chi}} {{ghichu|ml}}")
        d.add_paragraph("{{khonhap|bat}} {{Ten Don Vi}}")
        d.save(self.src)
        f = {x["internal_key"]: x for x in parse_template_fields(self.src)}
        self.assertEqual(f["noi_dung"]["field_type"], "text")      # truoc day: checkbox
        self.assertEqual(f["nguoi_giao"]["field_type"], "text")    # truoc day: number
        self.assertEqual(f["ngay_ky"]["field_type"], "date")
        self.assertEqual(f["tong_tien"]["field_type"], "number")
        self.assertEqual(f["loai_hd"]["field_type"], "select")
        self.assertEqual(f["khonhap"]["field_type"], "select")
        self.assertEqual(f["khonhap"]["required"], 1)              # gop tuy chon 2 lan xuat hien
        self.assertEqual(f["ghichu"]["field_type"], "multiline")
        self.assertIn("ten_don_vi", f)
        self.assertEqual(list(f)[0], "noi_dung")                   # dung thu tu


class LinksTest(unittest.TestCase):
    TYPES = [{"type_code": "kho", "type_name": "Kho"}]
    ENTRIES = {"kho": [
        {"name": "Kho A", "code": "KA", "extra_data": '{"dia_chi": "Ha Noi", "sdt": "090"}'},
        {"name": "Kho B", "code": None, "extra_data": "dia_chi=Da Nang; sdt=091"},
    ]}

    def _links(self, labels):
        fields = [{"internal_key": normalize_key(split_tag(l)[0]), "label": l} for l in labels]
        return resolve_links(fields, lambda: self.TYPES, lambda c: self.ENTRIES[c])

    def test_explicit_two_warehouses(self):
        L = self._links(["{{khonhap|ds:kho}}", "{{diachi-khonhap|lay:khonhap.dia_chi}}",
                         "{{khoxuat|ds:kho}}", "{{diachi-khoxuat|lay:khoxuat.dia_chi}}"])
        self.assertEqual(lookup(L, "khonhap", "Kho B"), {"diachikhonhap": "Da Nang"})
        self.assertEqual(lookup(L, "khoxuat", "kho a"), {"diachikhoxuat": "Ha Noi"})
        self.assertEqual(lookup(L, "khonhap", "Kho Z"), {})

    def test_convention(self):
        L = self._links(["{{kho}}", "{{dia_chi}}", "{{ten}}"])
        self.assertEqual(lookup(L, "kho", "Kho A"), {"dia_chi": "Ha Noi"})
        self.assertNotIn("ten", L["deps"])

    def test_parse_attrs(self):
        self.assertEqual(parse_attrs("a-b=1; c=2"), {"ab": "1", "c": "2"})
        self.assertEqual(parse_attrs(None), {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
