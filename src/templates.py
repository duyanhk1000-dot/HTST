# -*- coding: utf-8 -*-
"""
Template Scanner - Quét biến trong file Word
"""
import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from docx import Document as DocxDocument

logger = logging.getLogger('htst.templates')


class TemplateScanError(Exception):
    """Lỗi khi quét template"""
    pass


def scan_template_variables(file_path: str) -> Tuple[List[Dict], int]:
    """
    Quét các biến trong template Word
    
    Returns:
        (list_of_variables, error_count)
        
    Each variable has:
        - key: tên biến (vd: ten_goi_thau)
        - label: nhãn hiển thị (tự động từ tên biến)
        - type: kiểu dữ liệu mặc định (TEXT)
        - required: có bắt buộc không
        - location: vị trí trong tài liệu
    """
    variables = []
    errors = 0
    
    try:
        doc = DocxDocument(file_path)
        all_text = _extract_all_text(doc)
        
        # Pattern for {{variable}} syntax - allow letters, digits, underscores and hyphens
        pattern = r'\{\{([a-zA-Z0-9_-]+)\}\}'
        matches = list(re.finditer(pattern, all_text))
        
        seen_keys = set()
        for match in matches:
            key = match.group(1)
            if key not in seen_keys:
                seen_keys.add(key)
                variables.append({
                    'key': key,
                    'label': _generate_label(key),
                    'type': 'TEXT',
                    'required': False,
                    'default_value': None
                })
        
        logger.info(f"Found {len(variables)} unique variables in {file_path}")
        
    except Exception as e:
        errors += 1
        logger.error(f"Error scanning template: {e}")
        raise TemplateScanError(f"Không thể đọc file Word: {e}")
    
    return variables, errors


def _extract_all_text(doc: DocxDocument) -> str:
    """Trích xuất toàn bộ văn bản từ document"""
    text_parts = []
    
    # Text trong các đoạn
    for para in doc.paragraphs:
        text_parts.append(para.text)
    
    # Text trong bảng
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text_parts.append(cell.text)
    
    # Header/Footer
    for section in doc.sections:
        if section.header:
            for para in section.header.paragraphs:
                text_parts.append(para.text)
        if section.footer:
            for para in section.footer.paragraphs:
                text_parts.append(para.text)
    
    return '\n'.join(text_parts)


def _generate_label(variable_key: str) -> str:
    """Tạo nhãn hiển thị từ tên biến"""
    # Convert snake_case to Vietnamese-like labels
    translations = {
        'ten': 'Tên',
        'so': 'Số',
        'ngay': 'Ngày',
        'nam': 'Năm',
        'gioi_tinh': 'Giới tính',
        'dia_chi': 'Địa chỉ',
        'dien_thoai': 'Điện thoại',
        'email': 'Email',
        'ghi_chu': 'Ghi chú',
        'noi_dung': 'Nội dung',
        'trang_thai': 'Trạng thái',
        'don_gia': 'Đơn giá',
        'so_luong': 'Số lượng',
        'gia_tri': 'Giá trị',
        'thanh_tien': 'Thành tiền',
        'tong_tien': 'Tổng tiền',
        'nguon_kinh_phi': 'Nguồn kinh phí',
        'loai_hang': 'Loại hàng',
        'hang_hoa': 'Hàng hóa',
        'dvi': 'ĐVT',
        'don_vi': 'Đơn vị',
        'kich_thuoc': 'Kích thước',
        'mota': 'Mô tả'
    }
    
    parts = variable_key.split('_')
    labels = []
    
    for part in parts:
        if part in translations:
            labels.append(translations[part])
        else:
            # Capitalize first letter
            labels.append(part.capitalize())
    
    return ' '.join(labels)


def generate_field_schema(variables: List[Dict]) -> str:
    """Tạo JSON schema từ danh sách biến"""
    schema = {
        'fields': []
    }
    
    for var in variables:
        field = {
            'key': var['key'],
            'label': var['label'],
            'type': var.get('type', 'TEXT'),
            'required': var.get('required', False),
            'default_value': var.get('default_value')
        }
        schema['fields'].append(field)
    
    import json
    return json.dumps(schema, ensure_ascii=False)


def validate_template_fields(template_path: str, values: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Kiểm tra các trường bắt buộc trong template
    
    Returns:
        (is_valid, list_of_errors)
    """
    errors = []
    
    try:
        variables, _ = scan_template_variables(template_path)
        
        for var in variables:
            key = var['key']
            # Bỏ qua các biến phái sinh
            if key.endswith(('_chu', '_dai', '_fmt')):
                continue
                
            is_required = var.get('required', False)
            value = values.get(key)
            
            if is_required and not value:
                errors.append(f"Thiếu trường bắt buộc: {var['label']} ({key})")
                
    except Exception as e:
        errors.append(f"Lỗi kiểm tra template: {e}")
        return False, errors
    
    return len(errors) == 0, errors


if __name__ == "__main__":
    # Test script
    import sys
    if len(sys.argv) > 1:
        var_path = sys.argv[1]
        vars, err = scan_template_variables(var_path)
        print(f"Found {len(vars)} variables:")
        for v in vars:
            print(f"  - {v['key']}: {v['label']} ({v['type']})")
        if err:
            print(f"Errors: {err}")
