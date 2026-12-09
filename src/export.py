# -*- coding: utf-8 -*-
"""
Export module v4.1 - Generate Word documents from drafts
SRS v4.0: Use Output Text for rendering, preserve formatting, log export_history

v4.1: bo docxtpl/Jinja2. Thay the {{...}} bang docx_engine (giong co che macro VBA):
  - ten the tu do ({{diachi-khonhap}}, {{Ten don vi}}, co dau...) khong con gay loi;
  - phu than bai, bang long nhau, textbox, header, footer, footnote, endnote;
  - the chua co gia tri duoc giu nguyen trong van ban va ghi canh bao;
  - khong bao gio ghi de len file mau.
"""
import logging
import json
import shutil
from dataclasses import asdict
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

from docx_engine import make_resolver, replace_tags
from templates import get_template, get_template_fields
from documents import get_document_manager, DocumentManager
from config import OUTPUTS_DIR

logger = logging.getLogger('htst.export')


class ExportError(Exception):
    """Lỗi khi xuất văn bản"""
    pass


def export_draft(
    draft_id: int,
    template_id: int = None,
    output_filename: str = None,
    document_manager: DocumentManager = None
) -> Path:
    """
    Xuất văn bản Word từ bản nháp (draft)
    
    SRS v4.0: 
    - Uses Output Text (ưu tiên) thay vì Source Value
    - Preserves formatting (docx_engine)
    - Logs to export_history
    
    Args:
        draft_id: ID của bản nháp
        template_id: ID mẫu (optional, will be loaded from draft)
        output_filename: Tên file xuất (tùy chọn)
        document_manager: DocumentManager instance
        
    Returns:
        Đường dẫn đến file đã xuất
    """
    dm = document_manager or get_document_manager()
    
    # Get draft info
    draft = dm.get_draft(draft_id)
    if not draft:
        raise ExportError(f"Khong tim thay ban nhap voi ID {draft_id}")
    
    # Get template
    if template_id is None:
        template_id = draft.template_id
    
    template = get_template(template_id)
    if not template:
        raise ExportError(f"Khong tim thay mau voi ID {template_id}")
    
    template_path = Path(template['full_path'])
    if not template_path.exists():
        raise ExportError(f"Template file khong ton tai: {template_path}")
    
    # Get field values for this draft (using Output Text)
    field_values = dm.get_draft_field_values(draft_id)
    
    # Build context with Output Text
    context = build_context_from_draft(field_values)
    
    # Generate output filename ({{TenFile}} neu co, nguoc lai theo mau + ban nhap)
    if not output_filename:
        output_filename = generate_draft_filename(draft, template, context)
    
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = _unique_path(OUTPUTS_DIR / output_filename)
    
    try:
        # Thay the the bang docx_engine (giu dinh dang, khong sua file mau)
        report = replace_tags(str(template_path), str(output_path), make_resolver(context))
        if report['missing']:
            logger.warning(f"Draft {draft_id}: the chua co gia tri, giu nguyen: {report['missing']}")
        
        logger.info(f"Exported draft {draft_id} to: {output_path}")
        
        # Log to export_history
        dm.log_export(draft_id, template_id, str(output_path))
        
        # Update draft status to completed
        dm.update_draft(draft_id, status='completed')
        
        return output_path
        
    except Exception as e:
        logger.error(f"Error exporting draft {draft_id}: {e}")
        raise ExportError(f"Khong the xuat van ban: {e}")


def build_context_from_draft(field_values: List[Dict]) -> Dict[str, Any]:
    """
    Xay dung ngu canh cho template rendering tu draft field values.
    
    SRS v4.0: Uu tien Output Text, fallback ve Source Value
    
    Args:
        field_values: List of dicts from draft_field_values with field metadata
        
    Returns:
        Context dictionary {internal_key: value}
    """
    context = {}
    
    for fv in field_values:
        internal_key = fv.get('internal_key')
        if not internal_key:
            continue
        
        # Use Output Text if customized and not empty, else Source Value
        output_text = fv.get('output_text', '')
        source_value = fv.get('source_value', '')
        output_is_customized = fv.get('output_is_customized', 0)
        
        if output_is_customized and output_text:
            value = output_text
        elif output_text:
            value = output_text
        else:
            value = source_value
        
        context[internal_key] = value
    
    return context


def _unique_path(path: Path) -> Path:
    """Neu file da ton tai (hoac dang mo trong Word) thi them hau to _01, _02..."""
    if not path.exists():
        return path
    n = 1
    while True:
        cand = path.with_name(f"{path.stem}_{n:02d}{path.suffix}")
        if not cand.exists():
            return cand
        n += 1


def _clean_filename(name: str, max_len: int = 50) -> str:
    bad = '\\/:*?"<>|'
    name = ''.join(c for c in name if c not in bad and ord(c) >= 32).strip()
    return name.rstrip('. ')[:max_len].strip()


def generate_draft_filename(draft: Any, template: Dict, context: Dict[str, Any] = None) -> str:
    """
    Tao ten file mac dinh cho draft export.
    
    Neu mau co the {{TenFile}} va co gia tri -> {TenFile}_{timestamp}.docx
    Nguoc lai: {template_name}_{draft_name}_{date}.docx
    """
    today = datetime.now().strftime("%Y%m%d")
    
    custom = _clean_filename(str((context or {}).get('tenfile', '') or ''))
    if custom:
        return f"{custom}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
    
    # Sanitize template name
    safe_template = ''.join(c if c.isalnum() or c in '-_ ' else '' for c in template['name'])
    safe_template = safe_template.strip()[:50]
    
    # Sanitize draft name
    safe_draft = ''.join(c if c.isalnum() or c in '-_ ' else '' for c in draft.name)
    safe_draft = safe_draft.strip()[:50]
    
    return f"{safe_template}_{safe_draft}_{today}.docx"


def validate_draft_fields(draft_id: int, document_manager: DocumentManager = None) -> tuple[bool, List[str]]:
    """
    Kiem tra cac truong bat buoc trong draft.
    
    Returns:
        (is_valid, list_of_errors)
    """
    dm = document_manager or get_document_manager()
    
    errors = []
    
    try:
        field_values = dm.get_draft_field_values(draft_id)
        
        for fv in field_values:
            # Skip derived fields (handled automatically)
            internal_key = fv.get('internal_key', '')
            if any(internal_key.endswith(suf) for suf in ('_chu', '_dai', '_fmt')):
                continue
                
            is_required = fv.get('required', 0)
            
            # Check if has value (Output Text preferred, then Source Value)
            output_text = fv.get('output_text', '')
            source_value = fv.get('source_value', '')
            has_value = bool(output_text or source_value)
            
            if is_required and not has_value:
                label = fv.get('label', internal_key)
                errors.append(f"Thieu truong bat buoc: {label}")
                
    except Exception as e:
        logger.error(f"Error validating draft fields: {e}")
        errors.append("Loi kiem tra truong du lieu")
        return False, errors
    
    return len(errors) == 0, errors


def batch_export_drafts(
    draft_ids: List[int],
    document_manager: DocumentManager = None
) -> List[Dict]:
    """
    Xuat nhieu ban nhap cung luc.
    
    Returns:
        List of results: [{'draft_id': int, 'filename': str, 'status': str, 'error': str, 'path': Path}]
    """
    dm = document_manager or get_document_manager()
    results = []
    
    for draft_id in draft_ids:
        result = {
            'draft_id': draft_id,
            'filename': None,
            'status': 'SUCCESS',
            'error': None,
            'path': None
        }
        
        try:
            output_path = export_draft(draft_id, document_manager=dm)
            result['filename'] = output_path.name
            result['path'] = output_path
            
        except ExportError as e:
            result['status'] = 'ERROR'
            result['error'] = str(e)
            
        results.append(result)
    
    return results


def get_export_history(draft_id: int, document_manager: DocumentManager = None) -> List[Dict]:
    """Get export history for a draft."""
    dm = document_manager or get_document_manager()
    return [asdict(e) for e in dm.get_export_history(draft_id)]


# ==================== LEGACY COMPATIBILITY ====================

def generate_word_document(
    document_id: int,
    dossier_id: int,
    output_filename: str = None
) -> Path:
    """Legacy function - kept for backward compatibility."""
    raise ExportError("Legacy export not supported in v4.0. Use export_draft() instead.")


def build_context(field_values: Dict[str, Any], schema_json: str = None) -> Dict[str, Any]:
    """Legacy function."""
    return field_values


def generate_default_filename(doc_info: Dict, dossier_id: int) -> str:
    """Legacy function."""
    today = datetime.now().strftime("%Y%m%d")
    return f"legacy_{today}.docx"


def validate_required_fields(template_schema: str, field_values: Dict) -> tuple[bool, List[str]]:
    """Legacy function."""
    return True, []


def number_to_vi_text(number: Any) -> str:
    """Legacy function."""
    return str(number)


def format_date_long(date_str: str) -> str:
    """Legacy function."""
    return date_str


def format_date_short(date_str: str) -> str:
    """Legacy function."""
    return date_str


def batch_export_documents(
    dossier_id: int,
    document_ids: List[int] = None
) -> List[Dict]:
    """Legacy function."""
    return []


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        draft_id = int(sys.argv[1])
        try:
            path = export_draft(draft_id)
            print(f"Exported to: {path}")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("Usage: python export.py <draft_id>")