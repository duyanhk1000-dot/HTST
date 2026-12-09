# -*- coding: utf-8 -*-
"""
docx_engine.py - Quet va thay the the {{...}} trong file DOCX.

Mo phong co che cua macro VBA (Word Find/Replace):
  * Quet MOI vung chua van ban: than bai, bang (ke ca bang long nhau),
    textbox, header, footer, footnote, endnote.
  * The bi Word chia thanh nhieu run (khac dinh dang) van nhan dien duoc.
  * Thay mot luot theo tu dien -> gia tri nhap vao co chua {{...}} khong bi thay lai.
  * Khong sua file mau: luon ghi ra file dich.

Cu phap the:  {{ten_the}}  hoac  {{ten_the|tuy_chon|tuy_chon...}}
  |ml            nhieu dong            |date   ngay
  |tien           so tien (1.250.000)   |hoa    viet hoa
  |bat            bat buoc nhap
  |ds:<loai>      o chon tu danh muc <loai>
  |lay:<o>.<cot> tu dien theo muc da chon o o <o>   (xem field_links.py)
"""
import logging
import re
import unicodedata
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Optional, Tuple

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

logger = logging.getLogger("htst.docx_engine")

# The: {{...}} khong chua { } va xuong dong, toi da 200 ky tu (giong macro VBA)
TAG_RE = re.compile(r"\{\{([^{}\r\n]{1,200})\}\}")

_PART_RE = re.compile(r"^/word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$")
_W_P = qn("w:p")
_W_R = qn("w:r")
_W_T = qn("w:t")
_XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

Resolver = Callable[[str], Optional[str]]


# ---------------------------------------------------------------------------
#  Chuan hoa ten the
# ---------------------------------------------------------------------------
def split_tag(raw: str) -> Tuple[str, List[str]]:
    """'{{ Ten | ml }}' -> ('Ten', ['ml']). Tuy chon duoc ha chu thuong."""
    inner = raw
    if inner.startswith("{{") and inner.endswith("}}"):
        inner = inner[2:-2]
    name, _, opt_part = inner.partition("|")
    opts = [o.strip().lower() for o in opt_part.split("|") if o.strip()] if opt_part else []
    return name.strip(), opts


def normalize_key(name: str) -> str:
    """Khoa noi bo: bo ky tu dac biet, khoang trang -> '_', chu thuong.
    (Giu nguyen quy tac cu cua field_parser de khong lech du lieu da luu.)"""
    s = re.sub(r"[^\w\s]", "", name)
    s = re.sub(r"\s+", "_", s.strip())
    return s.lower()


def strip_accents(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


# ---------------------------------------------------------------------------
#  Duyet cac phan (part) cua file DOCX
# ---------------------------------------------------------------------------
def _natural(name: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def _iter_text_parts(doc) -> List:
    found = []
    for part in doc.part.package.iter_parts():
        m = _PART_RE.match(str(part.partname))
        if m:
            kind = m.group(1)
            rank = (0 if kind == "document" else 1 if kind.startswith("header")
                    else 2 if kind.startswith("footer") else 3 if kind == "footnotes" else 4)
            found.append((rank, _natural(str(part.partname)), part))
    found.sort(key=lambda x: (x[0], x[1]))
    return [p for _, _, p in found]


def _get_root(part):
    """Tra ve (root, la_part_tho). Part tho (vd footnotes) phai tu parse/ghi lai blob."""
    el = getattr(part, "element", None)
    if el is not None:
        return el, False
    return etree.fromstring(part.blob), True


def _save_raw_part(part, root) -> None:
    part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


# ---------------------------------------------------------------------------
#  Xu ly mot doan (w:p)
# ---------------------------------------------------------------------------
def _own_runs(p) -> List:
    """Cac w:r thuoc RIENG doan nay (khong tinh run cua doan long trong textbox)."""
    runs = []
    for r in p.iter(_W_R):
        if next(r.iterancestors(_W_P), None) is p:
            runs.append(r)
    return runs


def _run_text(r) -> str:
    return "".join((t.text or "") for t in r if t.tag == _W_T)


def _set_t(t, text: str) -> None:
    t.text = text
    t.set(_XML_SPACE, "preserve")


def _set_run_text(r, text: str) -> None:
    """Ghi text vao run: giu rPr (dinh dang); '\\n' -> w:br."""
    ts = [c for c in r if c.tag == _W_T]
    for extra in ts[1:]:
        r.remove(extra)
    if ts:
        first = ts[0]
    else:
        first = OxmlElement("w:t")
        r.append(first)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    _set_t(first, lines[0])
    anchor = first
    for line in lines[1:]:
        br = OxmlElement("w:br")
        anchor.addnext(br)
        t = OxmlElement("w:t")
        br.addnext(t)
        _set_t(t, line)
        anchor = t


def _process_paragraph(p, resolver: Optional[Resolver], found: Optional[List[str]]) -> None:
    runs = _own_runs(p)
    if not runs:
        return
    texts = [_run_text(r) for r in runs]
    full = "".join(texts)
    if "{{" not in full:
        return
    matches = list(TAG_RE.finditer(full))
    if not matches:
        return
    if found is not None:
        found.extend(m.group(0) for m in matches)
    if resolver is None:
        return

    lens = [len(t) for t in texts]
    starts, pos = [], 0
    for n in lens:
        starts.append(pos)
        pos += n

    changed = set()
    # Xu ly tu cuoi ve dau de cac vi tri phia truoc khong bi lech
    for m in reversed(matches):
        value = resolver(m.group(0))
        if value is None:
            continue
        s, e = m.span()
        i0 = next(i for i in range(len(runs)) if starts[i] + lens[i] > s)
        i1 = next(i for i in range(len(runs)) if starts[i] + lens[i] >= e)
        off0, off1 = s - starts[i0], e - starts[i1]
        if i0 == i1:
            texts[i0] = texts[i0][:off0] + value + texts[i0][off1:]
        else:
            texts[i0] = texts[i0][:off0] + value
            for k in range(i0 + 1, i1):
                texts[k] = ""
                changed.add(k)
            texts[i1] = texts[i1][off1:]
            changed.add(i1)
        changed.add(i0)

    for idx in sorted(changed):
        _set_run_text(runs[idx], texts[idx])


# ---------------------------------------------------------------------------
#  API cong khai
# ---------------------------------------------------------------------------
def scan_tags(docx_path: str) -> List[str]:
    """Danh sach nguyen van cac the {{...}} theo thu tu xuat hien (co the trung)."""
    doc = Document(str(docx_path))
    found: List[str] = []
    for part in _iter_text_parts(doc):
        root, _ = _get_root(part)
        for p in root.iter(_W_P):
            _process_paragraph(p, None, found)
    return found


def replace_tags(src_path: str, dst_path: str, resolver: Resolver) -> Dict:
    """
    Doc src_path, thay moi the bang resolver(raw_tag) -> str (None = giu nguyen the),
    ghi ra dst_path. Tra ve {'replaced': [the da thay], 'missing': [the chua co gia tri]}.
    """
    replaced, missing = set(), set()

    def _wrapped(raw: str) -> Optional[str]:
        v = resolver(raw)
        (missing if v is None else replaced).add(raw)
        return v

    doc = Document(str(src_path))
    for part in _iter_text_parts(doc):
        root, is_raw = _get_root(part)
        for p in root.iter(_W_P):
            _process_paragraph(p, _wrapped, None)
        if is_raw:
            _save_raw_part(part, root)

    Path(dst_path).parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dst_path))
    missing -= replaced
    return {"replaced": sorted(replaced), "missing": sorted(missing)}


# ---------------------------------------------------------------------------
#  Resolver chuan: tu dien khoa-chuan -> gia tri, ap dung tuy chon cua the
# ---------------------------------------------------------------------------
def _format_money(text: str) -> str:
    digits = re.sub(r"[.\s,]", "", text)
    if digits.lstrip("-").isdigit():
        return f"{int(digits):,}".replace(",", ".")
    return text


def apply_options(value: str, opts: List[str]) -> str:
    if "hoa" in opts:
        value = value.upper()
    if "tien" in opts:
        value = _format_money(value)
    return value


def make_resolver(context: Dict[str, str]) -> Resolver:
    """context: {khoa_chuan_hoa: gia_tri}. The khong co trong context -> None."""
    ctx = {normalize_key(k): v for k, v in context.items()}

    def resolver(raw: str) -> Optional[str]:
        name, opts = split_tag(raw)
        key = normalize_key(name)
        if not key or key not in ctx:
            return None
        v = ctx[key]
        return apply_options("" if v is None else str(v), opts)

    return resolver
