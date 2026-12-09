#!/usr/bin/env python3
"""
field_parser.py - Phat hien & chuan hoa truong tu cac the {{...}} cua mau DOCX.

Thay doi so voi ban cu:
  * Quet qua docx_engine: phu than bai, bang long nhau, textbox, header, footer,
    footnote, endnote; the bi chia run van nhan dien; khong con "the ma" ghep
    qua nhieu doan; giu dung thu tu xuat hien.
  * Ho tro tuy chon trong the: {{ten|ml}}, {{ngay|date}}, {{tien|tien}}, {{x|bat}},
    {{kho|ds:kho}}, {{diachi|lay:kho.dia_chi}}.
  * Suy doan kieu truong theo TU (khong theo chuoi con) nen 'noi_dung' khong
    con bi coi la checkbox, 'nguoi_giao' khong con bi coi la so.
"""
import json
import re
from typing import Dict, List

from docx_engine import TAG_RE, normalize_key, scan_tags, split_tag, strip_accents

_DATE_TOKENS = {"ngay", "thang", "nam", "date"}
_NUMBER_TOKENS = {"tien", "gia", "dongia", "thanhtien", "soluong", "sl",
                  "amount", "count", "num", "number", "tong"}
_SELECT_TOKENS = {"loai", "type", "select", "chon"}
_CHECK_TOKENS = {"bool", "check", "co", "khong", "yes", "no"}


class FieldParser:
    """Phat hien va chuan hoa the tu file DOCX."""

    PLACEHOLDER_PATTERN = TAG_RE  # giu ten cu cho tuong thich

    def __init__(self):
        self._fields: List[Dict] = []

    def parse_document(self, docx_path: str) -> List[Dict]:
        by_key: Dict[str, Dict] = {}
        for raw in scan_tags(docx_path):
            name, opts = split_tag(raw)
            key = normalize_key(name)
            if not key:
                continue
            item = by_key.setdefault(key, {"name": name, "raw": raw, "opts": []})
            for o in opts:                      # gop tuy chon tu moi lan xuat hien
                if o not in item["opts"]:
                    item["opts"].append(o)

        fields: List[Dict] = []
        for key, item in by_key.items():
            opts = item["opts"]
            label = item["raw"] if not opts else "{{" + item["name"] + "|" + "|".join(opts) + "}}"
            fields.append({
                "label": label,
                "internal_key": key,
                "original_key": item["name"],
                "field_type": self._type_from_options(opts) or self._infer_type(item["name"]),
                "required": 1 if "bat" in opts else 0,
                "visible": 1,
                "sort_order": len(fields),
                "options": opts,
            })
        self._fields = fields
        return fields

    # ---- kieu truong ----
    @staticmethod
    def _type_from_options(opts: List[str]) -> str:
        for o in opts:
            if o == "ml":
                return "multiline"
            if o == "date":
                return "date"
            if o == "tien":
                return "number"
            if o.startswith("ds:"):
                return "select"
        return ""

    def _normalize_key(self, key: str) -> str:
        return normalize_key(key)

    def _infer_type(self, key: str) -> str:
        tokens = set(re.split(r"[^a-z0-9]+", strip_accents(key).lower()))
        if tokens & _DATE_TOKENS:
            return "date"
        if tokens & _NUMBER_TOKENS:
            return "number"
        if tokens & _SELECT_TOKENS:
            return "select"
        if tokens & _CHECK_TOKENS:
            return "checkbox"
        return "text"

    def get_fields_json(self) -> str:
        return json.dumps(self._fields, ensure_ascii=False, indent=2)

    @staticmethod
    def load_fields_json(json_str: str) -> List[Dict]:
        return json.loads(json_str) if json_str else []


def parse_template_fields(docx_path: str) -> List[Dict]:
    return FieldParser().parse_document(docx_path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        fs = parse_template_fields(sys.argv[1])
        print(f"Found {len(fs)} fields:")
        for f in fs:
            print(f"  {f['label']} -> {f['internal_key']} ({f['field_type']})")
    else:
        print("Usage: python field_parser.py <docx_file>")
