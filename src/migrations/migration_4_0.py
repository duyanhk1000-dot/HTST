# migration_4_0.py
from config import DB_PATH
import sqlite3
from datetime import datetime
import logging

logger = logging.getLogger('htst.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    try:
        # Tạo bảng template_versions nếu chưa tồn tại
        conn.execute("""
            CREATE TABLE IF NOT EXISTS template_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_id INTEGER NOT NULL,
                version_number INTEGER NOT NULL,
                file_path TEXT NOT NULL,
                field_schema TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE
            )
        """)
        
        # Tạo bảng template_fields nếu chưa tồn tại
        conn.execute("""
            CREATE TABLE IF NOT EXISTS template_fields (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_id INTEGER NOT NULL,
                label TEXT NOT NULL,
                internal_key TEXT NOT NULL,
                field_type TEXT DEFAULT 'text',
                required INTEGER DEFAULT 0,
                visible INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE
            )
        """)
        
        # Tạo bảng template_field_defaults nếu chưa tồn tại
        conn.execute("""
            CREATE TABLE IF NOT EXISTS template_field_defaults (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_id INTEGER NOT NULL,
                field_id INTEGER NOT NULL,
                source_value TEXT,
                output_text TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE,
                FOREIGN KEY (field_id) REFERENCES template_fields(id) ON DELETE CASCADE
            )
        """)
        
        # Tạo bảng document_drafts nếu chưa tồn tại
        conn.execute("""
            CREATE TABLE IF NOT EXISTS document_drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dossier_id INTEGER NOT NULL,
                template_version_id INTEGER NOT NULL,
                doc_title TEXT NOT NULL,
                status TEXT DEFAULT 'DRAFT',
                created_at TEXT NOT NULL,
                FOREIGN KEY (dossier_id) REFERENCES dossiers(id) ON DELETE CASCADE,
                FOREIGN KEY (template_version_id) REFERENCES template_versions(id) ON DELETE CASCADE
            )
        """)
        
        # Tạo bảng draft_field_values nếu chưa tồn tại
        conn.execute("""
            CREATE TABLE IF NOT EXISTS draft_field_values (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                field_key TEXT NOT NULL,
                field_value TEXT,
                field_type TEXT DEFAULT 'TEXT',
                is_required INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES document_drafts(id) ON DELETE CASCADE
            )
        """)
        
        # Tạo bảng export_history nếu chưa tồn tại
        conn.execute("""
            CREATE TABLE IF NOT EXISTS export_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                export_path TEXT,
                export_time TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES document_drafts(id) ON DELETE CASCADE
            )
        """)
        
        # Tạo bảng _migrations nếu chưa tồn tại
        conn.execute("""
            CREATE TABLE IF NOT EXISTS _migrations (
                migration_name TEXT PRIMARY KEY,
                executed_at TEXT
            )
        """)
        
        conn.commit()
        logger.info("Migration v4 completed successfully")
        
    except Exception as e:
        conn.rollback()
        raise Exception(f"Migration failed: {e}")
    finally:
        conn.close()