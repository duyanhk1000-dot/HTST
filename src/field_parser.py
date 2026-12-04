#!/usr/bin/env python3
"""
field_parser.py - Template field detection & normalization
SRS v4.0 §4.3: Run-level scanning for split placeholders
"""
import re
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn


class FieldParser:
    """Detect and normalize template placeholders from DOCX files."""
    
    # Pattern: {{key}} or {{ key }} with optional whitespace
    PLACEHOLDER_PATTERN = re.compile(r'\{\{\s*([^{}]+?)\s*\}\}')
    
    def __init__(self):
        self._fields: List[Dict] = []
    
    def parse_document(self, docx_path: str) -> List[Dict]:
        """
        Scan DOCX for placeholders at run-level (handles split runs).
        Returns list of unique fields with normalized keys.
        """
        doc = Document(docx_path)
        self._fields = []
        
        # Collect all text runs with their parent paragraph info
        runs_data = []
        for para_idx, para in enumerate(doc.paragraphs):
            for run_idx, run in enumerate(para.runs):
                if run.text:
                    runs_data.append({
                        'text': run.text,
                        'para_idx': para_idx,
                        'run_idx': run_idx,
                        'element': run._element
                    })
        
        # Also check tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para_idx, para in enumerate(cell.paragraphs):
                        for run_idx, run in enumerate(para.runs):
                            if run.text:
                                runs_data.append({
                                    'text': run.text,
                                    'para_idx': para_idx,
                                    'run_idx': run_idx,
                                    'element': run._element,
                                    'in_table': True
                                })
        
        # Concatenate runs that might be split and find placeholders
        full_text = ''.join(r['text'] for r in runs_data)
        matches = list(self.PLACEHOLDER_PATTERN.finditer(full_text))
        
        if not matches:
            return []
        
        # Map matches back to run positions for potential highlighting
        # For now, just deduplicate and normalize
        seen_keys = set()
        fields = []
        
        for match in matches:
            raw_label = match.group(0)          # {{ten_doanh_nghiep}}
            internal_key = match.group(1).strip()  # ten_doanh_nghiep
            
            # Normalize: lowercase, underscores, remove special chars
            normalized_key = self._normalize_key(internal_key)
            
            if normalized_key not in seen_keys:
                seen_keys.add(normalized_key)
                fields.append({
                    'label': raw_label,
                    'internal_key': normalized_key,
                    'original_key': internal_key,
                    'field_type': self._infer_type(internal_key),
                    'required': 0,
                    'visible': 1,
                    'sort_order': len(fields)
                })
        
        self._fields = fields
        return fields
    
    def _normalize_key(self, key: str) -> str:
        """Normalize placeholder key to valid identifier."""
        # Replace spaces with underscore, remove non-alphanumeric except underscore
        normalized = re.sub(r'[^\w\s]', '', key)
        normalized = re.sub(r'\s+', '_', normalized.strip())
        return normalized.lower()
    
    def _infer_type(self, key: str) -> str:
        """Infer field type from key name."""
        key_lower = key.lower()
        if any(x in key_lower for x in ['date', 'ngay', 'thang', 'nam']):
            return 'date'
        if any(x in key_lower for x in ['num', 'so_', 'count', 'amount', 'tien', 'gia']):
            return 'number'
        if any(x in key_lower for x in ['select', 'chọn', 'loai', 'type']):
            return 'select'
        if any(x in key_lower for x in ['bool', 'check', 'có', 'khong', 'yes', 'no']):
            return 'checkbox'
        return 'text'
    
    def get_fields_json(self) -> str:
        """Return fields as JSON string for storage."""
        return json.dumps(self._fields, ensure_ascii=False, indent=2)
    
    @staticmethod
    def load_fields_json(json_str: str) -> List[Dict]:
        """Load fields from JSON string."""
        return json.loads(json_str) if json_str else []


def parse_template_fields(docx_path: str) -> List[Dict]:
    """Convenience function to parse template fields."""
    parser = FieldParser()
    return parser.parse_document(docx_path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        fields = parse_template_fields(sys.argv[1])
        print(f"Found {len(fields)} fields:")
        for f in fields:
            print(f"  {f['label']} -> {f['internal_key']} ({f['field_type']})")
    else:
        print("Usage: python field_parser.py <docx_file>")