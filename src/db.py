# -*- coding: utf-8 -*-
"""
Database layer cho HTST
"""
import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

from config import DB_PATH, DATA_DIR, TEMPLATES_DIR

logger = logging.getLogger('htst.db')


class DatabaseError(Exception):
    """Custom exception for database errors"""
    pass


def get_connection() -> sqlite3.Connection:
    """Get database connection with foreign keys enabled"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """Initialize database schema"""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        logger.info("Database initialized successfully")
    except Exception as e:
        conn.rollback()
        raise DatabaseError(f"Failed to initialize database: {e}")
    finally:
        conn.close()


SCHEMA_SQL = """
-- Bảng hồ sơ công việc
CREATE TABLE IF NOT EXISTS dossiers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    fiscal_year INTEGER DEFAULT 2026,
    funding_source TEXT,
    workflow_id INTEGER,
    status TEXT DEFAULT 'ACTIVE',
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (workflow_id) REFERENCES workflows(id)
);

-- Bảng quy trình
CREATE TABLE IF NOT EXISTS workflows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    is_default INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Bảng bước trong quy trình
CREATE TABLE IF NOT EXISTS workflow_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workflow_id INTEGER NOT NULL,
    step_name TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,
    enabled INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    FOREIGN KEY (workflow_id) REFERENCES workflows(id) ON DELETE CASCADE
);

-- Bảng template Word
CREATE TABLE IF NOT EXISTS templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT,
    file_path TEXT NOT NULL,
    is_active INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Bảng phiên bản template
CREATE TABLE IF NOT EXISTS template_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    version_number INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    field_schema TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE
);

-- Bảng văn bản đã tạo
CREATE TABLE IF NOT EXISTS dossier_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dossier_id INTEGER NOT NULL,
    template_version_id INTEGER NOT NULL,
    doc_title TEXT NOT NULL,
    status TEXT DEFAULT 'DRAFT',
    rel_output_path TEXT,
    exported_at TEXT,
    snapshot_json TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (dossier_id) REFERENCES dossiers(id) ON DELETE CASCADE,
    FOREIGN KEY (template_version_id) REFERENCES template_versions(id)
);

-- Bảng giá trị trường (dữ liệu kế thừa)
CREATE TABLE IF NOT EXISTS dossier_field_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dossier_id INTEGER NOT NULL,
    field_key TEXT NOT NULL,
    field_value TEXT,
    field_type TEXT DEFAULT 'TEXT',
    is_required INTEGER DEFAULT 0,
    source_document_id INTEGER,
    field_format TEXT DEFAULT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(dossier_id, field_key),
    FOREIGN KEY (dossier_id) REFERENCES dossiers(id) ON DELETE CASCADE
);


-- Bảng căn cứ pháp lý
CREATE TABLE IF NOT EXISTS legal_bases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,
    document_number TEXT,
    issue_date TEXT,
    summary TEXT,
    sort_order INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

-- Bảng liên kết căn cứ với hồ sơ
CREATE TABLE IF NOT EXISTS dossier_legal_bases (
    dossier_id INTEGER NOT NULL,
    legal_base_id INTEGER NOT NULL,
    selected_for_document INTEGER DEFAULT 0,
    PRIMARY KEY (dossier_id, legal_base_id),
    FOREIGN KEY (dossier_id) REFERENCES dossiers(id) ON DELETE CASCADE,
    FOREIGN KEY (legal_base_id) REFERENCES legal_bases(id) ON DELETE CASCADE
);

-- Bảng danh mục
CREATE TABLE IF NOT EXISTS catalog_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_code TEXT NOT NULL UNIQUE,
    type_name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS catalog_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_id INTEGER NOT NULL,
    code TEXT,
    name TEXT NOT NULL,
    extra_data TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (type_id) REFERENCES catalog_types(id) ON DELETE CASCADE
);

-- Seed default workflows
INSERT OR IGNORE INTO workflows (name, description, is_default, created_at, updated_at)
VALUES 
('Quy trình mua sắm', 'Tờ trình → Quyết định → Hợp đồng → Biên bản', 1, datetime('now'), datetime('now')),
('Quy trình nhập kho', 'Biên bản bàn giao → Báo cáo kiểm tra → Phiếu nhập kho', 0, datetime('now'), datetime('now')),
('Quy trình thanh lý', 'Tờ trình → Quyết định → Biên bản thanh lý', 0, datetime('now'), datetime('now'));
"""


# ==================== DOSSIER OPERATIONS ====================

def create_dossier(code: str, title: str, fiscal_year: int, 
                   funding_source: str = None, workflow_id: int = None,
                   notes: str = None) -> int:
    """Tạo hồ sơ mới"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute("""
            INSERT INTO dossiers (code, title, fiscal_year, funding_source, 
                                 workflow_id, status, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?)
        """, (code, title, fiscal_year, funding_source, workflow_id, notes, now, now))
        conn.commit()
        dossier_id = cursor.lastrowid
        logger.info(f"Created dossier: {code} (id={dossier_id})")
        return dossier_id
    except sqlite3.IntegrityError as e:
        if "UNIQUE constraint failed: dossiers.code" in str(e):
            raise DatabaseError(f"Mã hồ sơ '{code}' đã tồn tại")
        raise DatabaseError(f"Lỗi tạo hồ sơ: {e}")
    finally:
        conn.close()


def get_dossier(dossier_id: int) -> Optional[Dict]:
    """Lấy thông tin hồ sơ theo ID"""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM dossiers WHERE id = ?", (dossier_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_all_dossiers(status: str = None) -> List[Dict]:
    """Lấy danh sách hồ sơ"""
    conn = get_connection()
    try:
        if status:
            cursor = conn.execute("""
                SELECT d.*, w.name as workflow_name 
                FROM dossiers d 
                LEFT JOIN workflows w ON d.workflow_id = w.id
                WHERE d.status = ?
                ORDER BY d.created_at DESC
            """, (status,))
        else:
            cursor = conn.execute("""
                SELECT d.*, w.name as workflow_name 
                FROM dossiers d 
                LEFT JOIN workflows w ON d.workflow_id = w.id
                ORDER BY d.created_at DESC
            """)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def update_dossier(dossier_id: int, **kwargs) -> bool:
    """Cập nhật hồ sơ"""
    allowed_fields = ['title', 'fiscal_year', 'funding_source', 'workflow_id', 
                      'notes', 'status']
    set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys() if k in allowed_fields])
    values = list(kwargs.values()) + [datetime.now().isoformat(), dossier_id]
    
    conn = get_connection()
    try:
        conn.execute(f"UPDATE dossiers SET {set_clause}, updated_at = ? WHERE id = ?", values)
        conn.commit()
        return True
    finally:
        conn.close()


def delete_dossier(dossier_id: int) -> bool:
    """Xóa hồ sơ"""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM dossiers WHERE id = ?", (dossier_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def search_dossiers(query: str) -> List[Dict]:
    """Tìm kiếm hồ sơ"""
    conn = get_connection()
    try:
        pattern = f"%{query}%"
        cursor = conn.execute("""
            SELECT d.*, w.name as workflow_name 
            FROM dossiers d 
            LEFT JOIN workflows w ON d.workflow_id = w.id
            WHERE d.code LIKE ? OR d.title LIKE ? OR CAST(d.fiscal_year AS TEXT) LIKE ?
            ORDER BY d.created_at DESC
        """, (pattern, pattern, pattern))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ==================== WORKFLOW OPERATIONS ====================

def get_workflows(is_default: bool = False) -> List[Dict]:
    """Lấy danh sách quy trình"""
    conn = get_connection()
    try:
        if is_default:
            cursor = conn.execute("SELECT * FROM workflows WHERE is_default = 1")
        else:
            cursor = conn.execute("SELECT * FROM workflows ORDER BY created_at DESC")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_workflow_with_steps(workflow_id: int) -> Dict:
    """Lấy quy trình kèm danh sách bước"""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM workflows WHERE id = ?", (workflow_id,))
        workflow = dict(cursor.fetchone())
        
        steps_cursor = conn.execute("""
            SELECT * FROM workflow_steps 
            WHERE workflow_id = ? ORDER BY sort_order
        """, (workflow_id,))
        workflow['steps'] = [dict(s) for s in steps_cursor.fetchall()]
        
        return workflow
    finally:
        conn.close()


def create_workflow(name: str, description: str = None) -> int:
    """Tạo quy trình mới"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute("""
            INSERT INTO workflows (name, description, is_default, created_at, updated_at)
            VALUES (?, ?, 0, ?, ?)
        """, (name, description, now, now))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def add_workflow_step(workflow_id: int, step_name: str, sort_order: int = 0) -> int:
    """Thêm bước vào quy trình"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute("""
            INSERT INTO workflow_steps (workflow_id, step_name, sort_order, enabled, created_at)
            VALUES (?, ?, ?, 1, ?)
        """, (workflow_id, step_name, sort_order, now))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def reorder_workflow_steps(workflow_id: int, step_orders: List[Tuple[int, int]]):
    """Sắp xếp lại thứ tự các bước (list of (step_id, new_order))"""
    conn = get_connection()
    try:
        for step_id, order in step_orders:
            conn.execute("""
                UPDATE workflow_steps SET sort_order = ? WHERE id = ? AND workflow_id = ?
            """, (order, step_id, workflow_id))
        conn.commit()
    finally:
        conn.close()


def update_workflow(workflow_id: int, **kwargs) -> bool:
    """Cập nhật quy trình"""
    allowed_fields = ['name', 'description', 'is_default']
    set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys() if k in allowed_fields])
    values = list(kwargs.values()) + [datetime.now().isoformat(), workflow_id]
    
    conn = get_connection()
    try:
        conn.execute(f"UPDATE workflows SET {set_clause}, updated_at = ? WHERE id = ?", values)
        conn.commit()
        return True
    finally:
        conn.close()


# ==================== TEMPLATE OPERATIONS ====================

def add_template(name: str, category: str, file_path: str, field_schema: str = None) -> int:
    """Thêm template mới"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        
        # Insert template
        cursor = conn.execute("""
            INSERT INTO templates (name, category, file_path, is_active, created_at, updated_at)
            VALUES (?, ?, ?, 1, ?, ?)
        """, (name, category, file_path, now, now))
        template_id = cursor.lastrowid
        
        # Create first version
        cursor = conn.execute("""
            INSERT INTO template_versions (template_id, version_number, file_path, field_schema, created_at)
            VALUES (?, 1, ?, ?, ?)
        """, (template_id, file_path, field_schema, now))
        
        conn.commit()
        logger.info(f"Added template: {name} (id={template_id})")
        return template_id
    finally:
        conn.close()


def get_templates(category: str = None, active_only: bool = True) -> List[Dict]:
    """Lấy danh sách template"""
    conn = get_connection()
    try:
        if category:
            cursor = conn.execute("""
                SELECT t.*, tv.field_schema
                FROM templates t
                LEFT JOIN template_versions tv ON t.id = tv.template_id
                WHERE t.category = ? AND t.is_active = 1
                ORDER BY t.created_at DESC
            """, (category,))
        else:
            cursor = conn.execute("""
                SELECT t.*, tv.field_schema
                FROM templates t
                LEFT JOIN template_versions tv ON t.id = tv.template_id
                WHERE t.is_active = 1
                ORDER BY t.created_at DESC
            """)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_template(template_id: int) -> Optional[Dict]:
    """Lấy thông tin template"""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT t.*, tv.field_schema, tv.file_path as version_file_path
            FROM templates t
            LEFT JOIN template_versions tv ON t.id = tv.template_id
            WHERE t.id = ?
        """, (template_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_template(template_id: int, **kwargs) -> bool:
    """Cập nhật template"""
    allowed_fields = ['name', 'category', 'is_active']
    set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys() if k in allowed_fields])
    values = list(kwargs.values()) + [datetime.now().isoformat(), template_id]
    
    conn = get_connection()
    try:
        conn.execute(f"UPDATE templates SET {set_clause}, updated_at = ? WHERE id = ?", values)
        conn.commit()
        return True
    finally:
        conn.close()


def update_template_field_schema(template_id: int, new_field_schema: str, version_number: int = None) -> int:
    """Cập nhật field_schema cho template (tạo version mới).
    
    Returns:
        template_version_id of the new version
    """
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        
        # Get current max version
        cursor = conn.execute("""
            SELECT COALESCE(MAX(version_number), 0) as max_ver
            FROM template_versions WHERE template_id = ?
        """, (template_id,))
        row = cursor.fetchone()
        current_max = row['max_ver'] if row else 0
        
        next_version = (version_number or current_max) + 1
        
        # Insert new version
        cursor = conn.execute("""
            INSERT INTO template_versions (template_id, version_number, file_path, field_schema, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (template_id, next_version, '', new_field_schema, now))
        new_version_id = cursor.lastrowid
        
        # Update is_active flag on old versions
        conn.execute("""
            UPDATE template_versions 
            SET is_active = 0 
            WHERE template_id = ? AND version_number != ?
        """, (template_id, next_version))
        
        conn.commit()
        logger.info(f"Updated field schema for template {template_id}, new version: {next_version}")
        return new_version_id
    finally:
        conn.close()


def get_latest_template_version(template_id: int) -> Optional[Dict]:
    """Lấy phiên bản mới nhất của template"""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT * FROM template_versions 
            WHERE template_id = ? 
            ORDER BY version_number DESC LIMIT 1
        """, (template_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ==================== DOCUMENT OPERATIONS ====================

def create_document(dossier_id: int, template_version_id: int, doc_title: str) -> int:
    """Tạo văn bản mới trong hồ sơ"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute("""
            INSERT INTO dossier_documents 
            (dossier_id, template_version_id, doc_title, status, created_at)
            VALUES (?, ?, ?, 'DRAFT', ?)
        """, (dossier_id, template_version_id, doc_title, now))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_dossier_documents(dossier_id: int) -> List[Dict]:
    """Lấy danh sách văn bản trong hồ sơ"""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT dd.*, t.name as template_name, tv.version_number
            FROM dossier_documents dd
            JOIN templates t ON dd.template_version_id = t.id
            JOIN template_versions tv ON dd.template_version_id = tv.id
            WHERE dd.dossier_id = ?
            ORDER BY dd.created_at ASC
        """, (dossier_id,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_document(document_id: int) -> Optional[Dict]:
    """Lấy thông tin văn bản"""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT dd.*, t.name as template_name, tv.field_schema, tv.file_path as template_path
            FROM dossier_documents dd
            JOIN templates t ON dd.template_version_id = t.id
            JOIN template_versions tv ON dd.template_version_id = tv.id
            WHERE dd.id = ?
        """, (document_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_document_status(document_id: int, status: str, exported_path: str = None):
    """Cập nhật trạng thái văn bản"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        if exported_path:
            conn.execute("""
                UPDATE dossier_documents 
                SET status = ?, rel_output_path = ?, exported_at = ?, updated_at = ?
                WHERE id = ?
            """, (status, exported_path, now, now, document_id))
        else:
            conn.execute("""
                UPDATE dossier_documents 
                SET status = ?, updated_at = ?
                WHERE id = ?
            """, (status, now, document_id))
        conn.commit()
    finally:
        conn.close()


# ==================== FIELD VALUES (INHERITANCE) ====================

def get_dossier_fields(dossier_id: int) -> Dict[str, Any]:
    """Lấy tất cả giá trị trường của hồ sơ (cho kế thừa)"""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT field_key, field_value, field_type, is_required, field_format
            FROM dossier_field_values
            WHERE dossier_id = ?
        """, (dossier_id,))
        fields = {}
        for row in cursor.fetchall():
            fields[row['field_key']] = {
                'value': row['field_value'],
                'type': row['field_type'],
                'required': row['is_required'],
                'format': row['field_format']
            }
        return fields
    finally:
        conn.close()


def save_field_value(dossier_id: int, field_key: str, field_value: str, 
                     field_type: str = 'TEXT', is_required: int = 0,
                     field_format: str = None):
    """Lưu giá trị trường (upsert)"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        conn.execute("""
            INSERT INTO dossier_field_values 
            (dossier_id, field_key, field_value, field_type, is_required, field_format, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(dossier_id, field_key) 
            DO UPDATE SET field_value = excluded.field_value,
                         field_type = excluded.field_type,
                         is_required = excluded.is_required,
                         field_format = excluded.field_format,
                         updated_at = excluded.updated_at
        """, (dossier_id, field_key, field_value, field_type, is_required, field_format, now, now))
        conn.commit()
    finally:
        conn.close()


def delete_dossier_fields(dossier_id: int):
    """Xóa tất cả giá trị trường của hồ sơ"""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM dossier_field_values WHERE dossier_id = ?", (dossier_id,))
        conn.commit()
    finally:
        conn.close()


# ==================== LEGAL BASES ====================

def add_legal_base(content: str, document_number: str = None, 
                   issue_date: str = None, summary: str = None) -> int:
    """Thêm căn cứ pháp lý"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute("""
            INSERT INTO legal_bases (content, document_number, issue_date, summary, sort_order, created_at)
            VALUES (?, ?, ?, ?, 0, ?)
        """, (content, document_number, issue_date, summary, now))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_legal_bases() -> List[Dict]:
    """Lấy danh sách căn cứ pháp lý"""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM legal_bases ORDER BY sort_order")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def attach_legal_base_to_dossier(dossier_id: int, legal_base_id: int):
    """Gắn căn cứ pháp lý vào hồ sơ"""
    conn = get_connection()
    try:
        conn.execute("""
            INSERT OR IGNORE INTO dossier_legal_bases (dossier_id, legal_base_id)
            VALUES (?, ?)
        """, (dossier_id, legal_base_id))
        conn.commit()
    finally:
        conn.close()


def get_dossier_legal_bases(dossier_id: int) -> List[Dict]:
    """Lấy danh sách căn cứ của hồ sơ"""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT lb.* FROM legal_bases lb
            JOIN dossier_legal_bases dlb ON lb.id = dlb.legal_base_id
            WHERE dlb.dossier_id = ?
            ORDER BY lb.sort_order
        """, (dossier_id,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ==================== CATALOG OPERATIONS ====================

def get_catalog_types() -> List[Dict]:
    """Lấy danh sách loại danh mục"""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM catalog_types ORDER BY type_code")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def add_catalog_entry(type_code: str, code: str, name: str, 
                      extra_data: str = None) -> int:
    """Thêm mục danh mục"""
    conn = get_connection()
    try:
        now = datetime.now().isoformat()
        cursor = conn.execute("""
            INSERT INTO catalog_entries (type_id, code, name, extra_data, created_at)
            VALUES ((SELECT id FROM catalog_types WHERE type_code = ?), ?, ?, ?, ?)
        """, (type_code, code, name, extra_data, now))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_catalog_entries(type_code: str) -> List[Dict]:
    """Lấy danh sách mục theo loại"""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT ce.* FROM catalog_entries ce
            JOIN catalog_types ct ON ce.type_id = ct.id
            WHERE ct.type_code = ?
            ORDER BY ce.name
        """, (type_code,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def search_catalog_entries(type_code: str, query: str) -> List[Dict]:
    """Tìm kiếm mục danh mục"""
    conn = get_connection()
    try:
        pattern = f"%{query}%"
        cursor = conn.execute("""
            SELECT ce.* FROM catalog_entries ce
            JOIN catalog_types ct ON ce.type_id = ct.id
            WHERE ct.type_code = ? AND (ce.name LIKE ? OR ce.code LIKE ?)
            ORDER BY ce.name
            LIMIT 20
        """, (type_code, pattern, pattern))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# --- Helper: tạo format dict cho field value ---
def _make_field_format(bold=False, italic=False, underline=False, size=None):
    """Tạo dict định dạng văn bản cho trường."""
    fmt = {}
    if bold:
        fmt['bold'] = True
    if italic:
        fmt['italic'] = True
    if underline:
        fmt['underline'] = True
    if size is not None:
        fmt['size'] = int(size)
    return json.dumps(fmt, ensure_ascii=False) if fmt else None
