#!/usr/bin/env python3
"""
Migration script: v3.1 -> v4.0
Adds 5 new tables per SRS v4.0 §10.3-10.7:
- template_fields
- template_field_defaults
- document_drafts
- draft_field_values
- export_history
"""
import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "database.sqlite"

MIGRATION_SQL = """
-- ============================================================
-- v4.0 Migration: Template-centric document management
-- ============================================================

-- 1. template_fields: Stores detected placeholders from template
-- SRS §10.3
CREATE TABLE IF NOT EXISTS template_fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    label TEXT NOT NULL,              -- Original placeholder text (e.g. {{ten_doanh_nghiep}})
    internal_key TEXT NOT NULL,       -- Normalized key (e.g. ten_doanh_nghiep)
    field_type TEXT DEFAULT 'text',   -- text, number, date, select, checkbox
    required INTEGER DEFAULT 0,       -- 0/1
    visible INTEGER DEFAULT 1,        -- 0/1
    sort_order INTEGER DEFAULT 0,     -- Display order
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE,
    UNIQUE(template_id, internal_key)
);

-- 2. template_field_defaults: Default Source Value / Output Text per template
-- SRS §10.4
CREATE TABLE IF NOT EXISTS template_field_defaults (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    field_id INTEGER NOT NULL,
    source_value TEXT DEFAULT '',     -- Source Value (giá trị gốc)
    output_text TEXT DEFAULT '',      -- Output Text (giá trị xuất ra văn bản)
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES template_fields(id) ON DELETE CASCADE,
    UNIQUE(template_id, field_id)
);

-- 3. document_drafts: Independent drafts per template
-- SRS §10.5
CREATE TABLE IF NOT EXISTS document_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    name TEXT NOT NULL,               -- Draft name (e.g. "Lần 1", "Bản chỉnh sửa")
    status TEXT DEFAULT 'draft',      -- draft, completed, archived
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE
);

-- 4. draft_field_values: Per-draft field values (Source/Output separation)
-- SRS §10.6
CREATE TABLE IF NOT EXISTS draft_field_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_id INTEGER NOT NULL,
    field_id INTEGER NOT NULL,
    source_value TEXT DEFAULT '',     -- Source Value (giá trị gốc)
    output_text TEXT DEFAULT '',      -- Output Text (giá trị xuất ra)
    output_is_customized INTEGER DEFAULT 0,  -- 1 if user edited Output Text
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (draft_id) REFERENCES document_drafts(id) ON DELETE CASCADE,
    FOREIGN KEY (field_id) REFERENCES template_fields(id) ON DELETE CASCADE,
    UNIQUE(draft_id, field_id)
);

-- 5. export_history: Track all exports
-- SRS §10.7
CREATE TABLE IF NOT EXISTS export_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_id INTEGER NOT NULL,
    template_id INTEGER NOT NULL,
    output_path TEXT NOT NULL,
    exported_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (draft_id) REFERENCES document_drafts(id) ON DELETE CASCADE,
    FOREIGN KEY (template_id) REFERENCES templates(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_template_fields_template ON template_fields(template_id);
CREATE INDEX IF NOT EXISTS idx_template_field_defaults_template ON template_field_defaults(template_id);
CREATE INDEX IF NOT EXISTS idx_document_drafts_template ON document_drafts(template_id);
CREATE INDEX IF NOT EXISTS idx_draft_field_values_draft ON draft_field_values(draft_id);
CREATE INDEX IF NOT EXISTS idx_export_history_draft ON export_history(draft_id);
"""

def run_migration():
    print(f"Connecting to: {DB_PATH}")
    if not DB_PATH.exists():
        print(f"ERROR: Database not found at {DB_PATH}")
        return False
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Run migration
        cursor.executescript(MIGRATION_SQL)
        conn.commit()
        print("✅ Migration SQL executed successfully")
        
        # Verify tables exist
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name IN (
                'template_fields', 'template_field_defaults', 
                'document_drafts', 'draft_field_values', 'export_history'
            )
            ORDER BY name
        """)
        tables = [row[0] for row in cursor.fetchall()]
        print(f"✅ New tables created: {tables}")
        
        # Verify old tables still exist
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name IN (
                'templates', 'template_versions', 'dossiers', 'workflows',
                'workflow_steps', 'dossier_documents', 'dossier_field_values',
                'legal_bases', 'catalog_types', 'catalog_entries'
            )
            ORDER BY name
        """)
        old_tables = [row[0] for row in cursor.fetchall()]
        print(f"✅ Old tables preserved: {old_tables}")
        
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    success = run_migration()
    exit(0 if success else 1)