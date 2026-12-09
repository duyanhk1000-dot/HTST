# -*- coding: utf-8 -*-
"""
field_links.py - Lien ket truong <-> danh muc (tuong duong DanhMuc.txt cua ban VBA).

Hai cach khai bao (khong can them bang DB, doc thang tu nhan the {{...}} da luu):

1) Tuong minh (khuyen dung, cho phep nhieu kho trong 1 van ban):
     {{khonhap|ds:kho}}                      o chon, lay danh sach tu danh muc loai 'kho'
     {{diachi-khonhap|lay:khonhap.dia_chi}}  tu dien theo muc da chon o o 'khonhap',
                                             cot 'dia_chi' trong du lieu lien ket cua muc

2) Theo quy uoc (khong can tuy chon):
     truong co ten == ma loai danh muc  (vd {{kho}})            -> o chon
     truong co ten == ten cot du lieu lien ket (vd {{dia_chi}}) -> tu dien

Du lieu lien ket cua moi muc luu o catalog_entries.extra_data (o "Ghi chu" tren man hinh
Danh muc), dang JSON  {"dia_chi": "Ha Noi", "sdt": "090"}  hoac  dia_chi=Ha Noi; sdt=090
Cot dac biet: 'ten' = ten muc, 'ma' = ma muc.
"""
import json
import logging
import re
from typing import Callable, Dict, List, Optional

from docx_engine import normalize_key, split_tag

logger = logging.getLogger("htst.field_links")

_RESERVED_ATTRS = {"ten", "ma"}


def parse_attrs(extra: Optional[str]) -> Dict[str, str]:
    """extra_data -> {cot_chuan_hoa: gia_tri}. Chap nhan JSON hoac 'a=b; c=d'."""
    if not extra:
        return {}
    s = extra.strip()
    if s.startswith("{"):
        try:
            d = json.loads(s)
            if isinstance(d, dict):
                return {normalize_key(str(k)): "" if v is None else str(v) for k, v in d.items()}
        except ValueError:
            pass
    out: Dict[str, str] = {}
    for part in re.split(r"[;\n]+", s):
        if "=" in part:
            k, v = part.split("=", 1)
            k = normalize_key(k)
            if k:
                out[k] = v.strip()
    return out


def _default_sources():
    from db import get_catalog_types, get_catalog_entries  # import tre de de test
    return get_catalog_types, get_catalog_entries


def resolve_links(
    fields: List[Dict],
    get_types: Optional[Callable[[], List[Dict]]] = None,
    get_entries: Optional[Callable[[str], List[Dict]]] = None,
) -> Dict:
    """
    fields: cac dong template_fields (can 'internal_key' va 'label').
    Tra ve {'combos': {key: {'type_code', 'entries': [{'name','attrs'}]}},
            'deps':   {key_phu_thuoc: (key_chon, cot)}}
    """
    if get_types is None or get_entries is None:
        get_types, get_entries = _default_sources()

    types = get_types()
    type_by_norm: Dict[str, str] = {}
    for t in types:
        type_by_norm[normalize_key(t["type_code"])] = t["type_code"]
        type_by_norm.setdefault(normalize_key(t.get("type_name", "")), t["type_code"])

    combos: Dict[str, Dict] = {}
    deps: Dict[str, tuple] = {}

    # 1) tuy chon tuong minh
    for f in fields:
        key = f["internal_key"]
        _, opts = split_tag(f.get("label") or "")
        for o in opts:
            if o.startswith("ds:"):
                code = type_by_norm.get(normalize_key(o[3:]))
                if code:
                    combos[key] = {"type_code": code}
                else:
                    logger.warning("Truong %s: khong co loai danh muc '%s'", key, o[3:])
            elif o.startswith("lay:"):
                kf, _, col = o[4:].partition(".")
                if kf.strip() and col.strip():
                    deps[key] = (normalize_key(kf), normalize_key(col))

    # 2) quy uoc: ten truong == ma loai danh muc
    for f in fields:
        key = f["internal_key"]
        if key not in combos and key not in deps and key in type_by_norm:
            combos[key] = {"type_code": type_by_norm[key]}

    # nap muc cua tung o chon
    for key, c in list(combos.items()):
        entries = []
        for e in get_entries(c["type_code"]):
            attrs = parse_attrs(e.get("extra_data"))
            attrs.setdefault("ten", e.get("name", ""))
            if e.get("code"):
                attrs.setdefault("ma", e["code"])
            entries.append({"name": e.get("name", ""), "attrs": attrs})
        c["entries"] = entries

    # quy uoc cho truong phu thuoc: ten truong == ten cot (chi khi khong mo ho)
    for f in fields:
        key = f["internal_key"]
        if key in combos or key in deps or key in _RESERVED_ATTRS:
            continue
        owners = [k for k, c in combos.items() if any(key in e["attrs"] for e in c["entries"])]
        if len(owners) == 1:
            deps[key] = (owners[0], key)

    # bo cac lien ket tro toi o chon khong ton tai
    deps = {k: v for k, v in deps.items() if v[0] in combos and k != v[0]}
    return {"combos": combos, "deps": deps}


def lookup(links: Dict, key_field: str, selected_text: str) -> Dict[str, str]:
    """Khi o chon `key_field` doi thanh `selected_text` -> {truong_phu_thuoc: gia_tri}."""
    combo = links.get("combos", {}).get(key_field)
    if not combo:
        return {}
    want = (selected_text or "").strip().casefold()
    entry = next((e for e in combo["entries"] if e["name"].strip().casefold() == want), None)
    if entry is None:
        return {}
    return {dep: entry["attrs"].get(col, "")
            for dep, (kf, col) in links["deps"].items() if kf == key_field}
