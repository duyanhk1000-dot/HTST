# -*- coding: utf-8 -*-
"""
Templates Module v4.0 - Template management with field schema persistence
SRS v4.0: Upload, scan, version, configure fields
"""
import os
import shutil
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import sqlite3

from field_parser import FieldParser, parse_template_fields
from word_converter import convert_doc_to_docx

logger = logging.getLogger('htst.templates')

TEMPLATES_DIR = Path(__file__).parent.parent / "data" / "templates"
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = Path(__file__).parent.parent / "data" / "database.sqlite"


class TemplateError(Exception):
    """Template operation error"""
    pass


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ==================== TEMPLATE FILE OPERATIONS ====================

def upload_template(source_path: str, template_name: str = "") -> Dict:
    """
    Upload template: copy to data/templates, convert .doc to .docx if needed,
    scan fields, create template record with version 1.
    
    Returns: template dict with id, name, file_path, fields
    """
    source = Path(source_path).resolve()
    if not source.exists():
        raise TemplateError(f"File not found: {source}")
    
    # Determine target filename
    if not template_name:
        template_name = source.stem
    
    # Clean name for filesystem
    safe_name = "".join(c for c in template_name if c.isalnum() or c in "._- ").strip()
    if not safe_name:
        safe_name = "template"
    
    ext = source.suffix.lower()
    target_path = TEMPLATES_DIR / f"{safe_name}{ext}"
    
    # Handle duplicates
    counter = 1
    original_target = target_path
    while target_path.exists():
        target_path = TEMPLATES_DIR / f"{original_target.stem}_{counter}{ext}"
        counter += 1
    
    # Convert .doc to .docx if needed
    final_path = target_path
    if ext == '.doc':
        success, result = convert_doc_to_docx(str(source), str(TEMPLATES_DIR))
        if success:
            final_path = Path(result)
            logger.info(f"Converted .doc to .docx: {final_path}")
        else:
            # Fallback: copy as-is, user will be warned
            shutil.copy2(source, target_path)
            logger.warning(f".doc conversion failed, copied as-is: {result}")
    else:
        shutil.copy2(source, target_path)
        final_path = target_path
    
    # Scan fields using new run-level parser
    fields = parse_template_fields(str(final_path))
    logger.info(f"Scanned {len(fields)} fields from {final_path}")
    
    # Create template in database
    template_id = _create_template_record(
        name=template_name,
        file_path=str(final_path.relative_to(TEMPLATES_DIR.parent)),
        original_filename=source.name,
        fields=fields
    )
    
    return get_template(template_id)


def _create_template_record(name: str, file_path: str, original_filename: str, fields: List[Dict]) -> int:
    """Create template with version 1 and field schema."""
    conn = get_db_connection()
    try:
        now = datetime.now().isoformat()
        fields_json = json.dumps(fields, ensure_ascii=False)
        
        # Insert template
        cursor = conn.execute(
            """INSERT INTO templates (name, file_path, original_filename, fields_schema, version, created_at, updated_at)
               VALUES (?, ?, ?, ?, 1, ?, ?)""",
            (name, file_path, original_filename, fields_json, now, now)
        )
        template_id = cursor.lastrowid
        
        # Insert template_fields records
        for idx, field in enumerate(fields):
            conn.execute(
                """INSERT INTO template_fields (template_id, label, internal_key, field_type, required, visible, sort_order, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (template_id, field['label'], field['internal_key'], 
                 field.get('field_type', 'text'), 
                 field.get('required', 0), field.get('visible', 1), 
                 field.get('sort_order', idx), now)
            )
        
        # Insert initial version record
        conn.execute(
            """INSERT INTO template_versions (template_id, version, file_path, fields_schema, change_log, created_at)
               VALUES (?, 1, ?, ?, 'Initial version', ?)""",
            (template_id, file_path, fields_json, now)
        )
        
        conn.commit()
        return template_id
    finally:
        conn.close()


# ==================== TEMPLATE QUERIES ====================

def get_template(template_id: int) -> Optional[Dict]:
    """Get template with fields."""
    conn = get_db_connection()
    try:
        row = conn.execute("SELECT * FROM templates WHERE id = ?", (template_id,)).fetchone()
        if not row:
            return None
        
        template = dict(row)
        # Parse fields schema
        template['fields'] = json.loads(template.get('fields_schema', '[]')) if template.get('fields_schema') else []
        # Get full file path
        template['full_path'] = str(TEMPLATES_DIR.parent / template['file_path'])
        return template
    finally:
        conn.close()


def get_all_templates() -> List[Dict]:
    """Get all templates with basic info."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """SELECT id, name, file_path, version, created_at, updated_at 
               FROM templates ORDER BY updated_at DESC"""
        ).fetchall()
        templates = []
        for row in rows:
            t = dict(row)
            t['full_path'] = str(TEMPLATES_DIR.parent / t['file_path'])
            t['fields_count'] = len(json.loads(t.get('fields_schema', '[]'))) if t.get('fields_schema') else 0
            templates.append(t)
        return templates
    finally:
        conn.close()


def get_template_fields(template_id: int) -> List[Dict]:
    """Get detailed field info for a template (from template_fields table)."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """SELECT * FROM template_fields WHERE template_id = ? ORDER BY sort_order""",
            (template_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_template_field_defaults(template_id: int) -> List[Dict]:
    """Get Source Value / Output Text defaults for template fields."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """SELECT tfd.*, tf.label, tf.internal_key, tf.field_type
               FROM template_field_defaults tfd
               JOIN template_fields tf ON tfd.field_id = tf.id
               WHERE tfd.template_id = ?
               ORDER BY tf.sort_order""",
            (template_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== TEMPLATE VERSIONING ====================

def create_template_version(template_id: int, new_file_path: str, change_log: str = "") -> int:
    """Create new version of template."""
    conn = get_db_connection()
    try:
        # Get current template
        template = conn.execute("SELECT * FROM templates WHERE id = ?", (template_id,)).fetchone()
        if not template:
            raise TemplateError("Template not found")
        
        new_version = template['version'] + 1
        now = datetime.now().isoformat()
        
        # Scan new file
        full_path = TEMPLATES_DIR.parent / new_file_path
        fields = parse_template_fields(str(full_path))
        fields_json = json.dumps(fields, ensure_ascii=False)
        
        # Update template
        conn.execute(
            """UPDATE templates SET file_path = ?, fields_schema = ?, version = ?, updated_at = ?
               WHERE id = ?""",
            (new_file_path, fields_json, new_version, now, template_id)
        )
        
        # Update template_fields (replace)
        conn.execute("DELETE FROM template_fields WHERE template_id = ?", (template_id,))
        for idx, field in enumerate(fields):
            conn.execute(
                """INSERT INTO template_fields (template_id, label, internal_key, field_type, required, visible, sort_order, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (template_id, field['label'], field['internal_key'],
                 field.get('field_type', 'text'), field.get('required', 0),
                 field.get('visible', 1), field.get('sort_order', idx), now)
            )
        
        # Insert version record
        conn.execute(
            """INSERT INTO template_versions (template_id, version, file_path, fields_schema, change_log, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (template_id, new_version, new_file_path, fields_json, change_log, now)
        )
        
        conn.commit()
        return new_version
    finally:
        conn.close()


def get_template_versions(template_id: int) -> List[Dict]:
    """Get all versions of a template."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM template_versions WHERE template_id = ? ORDER BY version DESC",
            (template_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== FIELD CONFIGURATION ====================

def update_template_field_config(template_id: int, field_configs: List[Dict]) -> bool:
    """
    Update field configuration (type, required, visible, sort_order, defaults).
    
    field_configs: list of dicts with field_id, field_type, required, visible, sort_order,
                   source_value, output_text
    """
    conn = get_db_connection()
    try:
        now = datetime.now().isoformat()
        for fc in field_configs:
            field_id = fc['field_id']
            # Update template_fields
            conn.execute(
                """UPDATE template_fields 
                   SET field_type = ?, required = ?, visible = ?, sort_order = ?
                   WHERE id = ? AND template_id = ?""",
                (fc.get('field_type', 'text'), fc.get('required', 0),
                 fc.get('visible', 1), fc.get('sort_order', 0),
                 field_id, template_id)
            )
            # Update defaults
            if 'source_value' in fc or 'output_text' in fc:
                conn.execute(
                    """INSERT OR REPLACE INTO template_field_defaults 
                       (template_id, field_id, source_value, output_text, updated_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (template_id, field_id,
                     fc.get('source_value', ''), fc.get('output_text', ''), now)
                )
        conn.commit()
        return True
    finally:
        conn.close()


def delete_template(template_id: int) -> bool:
    """Delete template and all associated data."""
    conn = get_db_connection()
    try:
        # Get file path to delete physical file
        row = conn.execute("SELECT file_path FROM templates WHERE id = ?", (template_id,)).fetchone()
        if row:
            file_path = TEMPLATES_DIR.parent / row['file_path']
            if file_path.exists():
                file_path.unlink()
        
        # Cascade deletes via FK constraints
        conn.execute("DELETE FROM templates WHERE id = ?", (template_id,))
        conn.commit()
        return True
    finally:
        conn.close()


# ==================== LEGACY COMPATIBILITY ====================

def scan_template_variables(file_path: str) -> Tuple[List[Dict], int]:
    """Legacy function - uses new parser but returns old format."""
    try:
        fields = parse_template_fields(file_path)
        # Convert to old format
        variables = []
        for f in fields:
            variables.append({
                'key': f['internal_key'],
                'label': f['label'].replace('{{', '').replace('}}', ''),
                'type': f['field_type'].upper(),
                'required': bool(f.get('required', 0)),
                'default_value': None
            })
        return variables, 0
    except Exception as e:
        logger.error(f"Error scanning template: {e}")
        raise TemplateError(f"Không thể đọc file Word: {e}")


def generate_field_schema(variables: List[Dict]) -> str:
    """Legacy function."""
    schema = {'fields': variables}
    return json.dumps(schema, ensure_ascii=False)


def validate_template_fields(template_path: str, values: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Legacy function."""
    errors = []
    try:
        variables, _ = scan_template_variables(template_path)
        for var in variables:
            key = var['key']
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
    import sys
    if len(sys.argv) > 1:
        if sys.argv[1] == "test_upload":
            # Test upload
            result = upload_template(sys.argv[2])
            print(f"Uploaded template ID: {result['id']}")
            print(f"Fields: {len(result['fields'])}")
        elif sys.argv[1] == "list":
            for t in get_all_templates():
                print(f"{t['id']}: {t['name']} (v{t['version']}, {t['fields_count']} fields)")
        else:
            # Test scan
            fields = parse_template_fields(sys.argv[1])
            print(f"Found {len(fields)} fields:")
            for f in fields:
                print(f"  {f['label']} -> {f['internal_key']} ({f['field_type']})")