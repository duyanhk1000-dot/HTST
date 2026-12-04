# -*- coding: utf-8 -*-
"""
Export module - Generate Word documents from templates
"""
import logging
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

from docx import Document as DocxDocument
from docxtpl import DocxTemplate

from db import get_document, get_dossier_fields
from config import OUTPUTS_DIR

logger = logging.getLogger('htst.export')


class ExportError(Exception):
    """Lỗi khi xuất văn bản"""
    pass


def generate_word_document(
    document_id: int,
    dossier_id: int,
    output_filename: str = None
) -> Path:
    """
    Xuất văn bản Word từ template
    
    Args:
        document_id: ID của văn bản
        dossier_id: ID của hồ sơ
        output_filename: Tên file xuất (tùy chọn)
        
    Returns:
        Đường dẫn đến file đã xuất
    """
    # Get document and template info
    doc_info = get_document(document_id)
    if not doc_info:
        raise ExportError(f"Không tìm thấy văn bản với ID {document_id}")
    
    template_path = Path(doc_info['template_path'])
    if not template_path.exists():
        raise ExportError(f"Template không tồn tại: {template_path}")
    
    # Get field values for this dossier
    field_values = get_dossier_fields(dossier_id)
    
    # Load template context with computed fields
    context = build_context(field_values, doc_info.get('field_schema'))
    
    # Generate output filename if not provided
    if not output_filename:
        output_filename = generate_default_filename(doc_info, dossier_id)
    
    output_path = OUTPUTS_DIR / output_filename
    
    try:
        # Render template with docxtpl
        tpl = DocxTemplate(str(template_path))
        tpl.render(context)
        tpl.save(str(output_path))
        
        logger.info(f"Exported document to: {output_path}")
        
        return output_path
        
    except Exception as e:
        logger.error(f"Error exporting document: {e}")
        raise ExportError(f"Không thể xuất văn bản: {e}")


def build_context(field_values: Dict[str, Any], schema_json: str = None) -> Dict[str, Any]:
    """
    Xây dựng ngữ cảnh cho template rendering
    
    Args:
        field_values: Dictionary các giá trị trường
        schema_json: JSON schema của template
        
    Returns:
        Context dictionary cho docxtpl
    """
    context = {}
    
    # Add all field values
    for key, value in field_values.items():
        context[key] = value
    
    # Parse schema to add derived fields
    if schema_json:
        try:
            schema = json.loads(schema_json)
            
            # Find date and currency fields for derivation
            for field in schema.get('fields', []):
                key = field['key']
                
                # Calculate derived fields
                if key.endswith('_chu') and key.replace('_chu', '') in context:
                    source_key = key.replace('_chu', '')
                    context[key] = number_to_vi_text(context[source_key])
                
                elif key.endswith('_dai'):
                    source_key = key.replace('_dai', '')
                    if source_key in context:
                        context[key] = format_date_long(context[source_key])
                
                elif key.endswith('_fmt'):
                    source_key = key.replace('_fmt', '')
                    if source_key in context:
                        context[key] = format_date_short(context[source_key])
                        
        except Exception as e:
            logger.warning(f"Could not parse field schema: {e}")
    
    return context


def generate_default_filename(doc_info: Dict, dossier_id: int) -> str:
    """
    Tạo tên file mặc định theo quy tắc:
    {{ten_van_ban}}_{{ma_ho_so}}_{{ngay_xuat}}.docx
    """
    from db import get_dossier
    from config import CONFIG
    
    dossier = get_dossier(dossier_id)
    if not dossier:
        folder_code = "HS_UNKNOWN"
    else:
        folder_code = dossier['code']
    
    today = datetime.now().strftime("%Y%m%d")
    doc_title = doc_info.get('doc_title', 'Van ban')
    
    # Sanitize filename (remove invalid characters)
    safe_title = ''.join(c if c.isalnum() or c in '-_ ' else '' for c in doc_title)
    safe_title = safe_title.strip()[:50]  # Limit length
    
    return f"{safe_title}_{folder_code}_{today}.docx"


def validate_required_fields(template_schema: str, field_values: Dict) -> tuple[bool, List[str]]:
    """
    Kiểm tra các trường bắt buộc trong template
    
    Args:
        template_schema: JSON schema của template
        field_values: Giá trị các trường hiện có
        
    Returns:
        (is_valid, list_of_errors)
    """
    errors = []
    
    try:
        schema = json.loads(template_schema)
        
        for field in schema.get('fields', []):
            key = field['key']
            
            # Skip derived fields
            if any(key.endswith(suf) for suf in ('_chu', '_dai', '_fmt')):
                continue
                
            is_required = field.get('required', False)
            value = field_values.get(key)
            
            if is_required and not value:
                label = field.get('label', key)
                errors.append(f"Thiếu trường bắt buộc: {label}")
                
    except Exception as e:
        logger.error(f"Error validating fields: {e}")
        errors.append("Lỗi kiểm tra trường dữ liệu")
        return False, errors
    
    return len(errors) == 0, errors


def number_to_vi_text(number: Any) -> str:
    """
    Chuyển số thành chữ tiếng Việt
    """
    try:
        num = float(number) if isinstance(number, str) else number
        # In a real app, implement full number-to-text conversion
        # For now, return simple representation
        return f"{num:,.0f} đồng"
    except:
        return str(number)


def format_date_long(date_str: str) -> str:
    """
    Định dạng ngày dài tiếng Việt
    Ví dụ: "ngày 15 tháng 12 năm 2026"
    """
    try:
        months = ['', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 
                  'bảy', 'tám', 'chín', 'mười', 'mười một', 'mười hai']
        
        parts = date_str.split('/')
        if len(parts) != 3:
            return date_str
            
        day = int(parts[0])
        month = int(parts[1])
        year = int(parts[2])
        
        return f"ngày {day} tháng {months[month]} năm {year}"
    except:
        return date_str


def format_date_short(date_str: str) -> str:
    """
    Định dạng ngày ngắn (giữ nguyên hoặc chuyển đổi sang ISO)
    """
    return date_str


def batch_export_documents(
    dossier_id: int,
    document_ids: List[int] = None
) -> List[Dict]:
    """
    Xuất nhiều văn bản cùng lúc
    
    Args:
        dossier_id: ID của hồ sơ
        document_ids: Danh sách ID văn bản cần xuất (None = tất cả)
        
    Returns:
        List of results: [{'id': int, 'filename': str, 'status': str, 'error': str}]
    """
    from db import get_document as _get_doc, get_dossier_documents
    
    results = []
    
    if document_ids:
        docs = [_get_doc(doc_id) for doc_id in document_ids]
    else:
        docs = get_dossier_documents(dossier_id)
    
    for doc_info in docs:
        if not doc_info:
            continue
            
        result = {
            'id': doc_info['id'],
            'filename': None,
            'status': 'SUCCESS',
            'error': None
        }
        
        try:
            output_path = generate_word_document(
                doc_info['id'],
                dossier_id,
                doc_info.get('doc_title')
            )
            result['filename'] = output_path.name
            
            # Update database status
            from db import update_document_status
            update_document_status(doc_info['id'], 'EXPORTED', str(output_path))
            
        except ExportError as e:
            result['status'] = 'ERROR'
            result['error'] = str(e)
            
        results.append(result)
    
    return results
