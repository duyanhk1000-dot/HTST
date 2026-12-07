#!/usr/bin/env python3
"""
Migration script: v3.1 -> v4.0
Bổ sung bảng HTST 4.0 (SRS v4.0 §10.3-10.7):
- template_fields
- template_field_defaults
- document_drafts
- draft_field_values
- export_history

Đặc tính:
- Import DB_PATH từ config (thống nhất source & EXE, KHÔNG dùng __file__).
- Idempotent: chỉ tạo bảng / thêm cột còn thiếu, không xóa dữ liệu cũ.
- Ghi nhận phiên bản migration đã chạy (bảng schema_migrations).
- Backup database trước khi migrate (không ghi đè backup cũ).
- Rollback / ghi log nếu thất bại.

Chạy độc lập (chỉ dùng cho dev):  python src/migrate_v4.py
"""
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import DB_PATH, BACKUPS_DIR


def _table_exists(conn, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def _table_columns(conn, table: str):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]


def _backup_database():
    """Backup database sang BACKUPS_DIR, không ghi đè backup cũ."""
    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = BACKUPS_DIR / f"database_backup_{ts}.sqlite"
    i = 1
    while backup_path.exists():
        backup_path = BACKUPS_DIR / f"database_backup_{ts}_{i}.sqlite"
        i += 1
    src = sqlite3.connect(str(DB_PATH))
    dst = sqlite3.connect(str(backup_path))
    with dst:
        src.backup(dst)
    dst.close()
    src.close()
    print(f"[backup] {backup_path}")
    return backup_path


def run_migration() -> bool:
    print(f"Connecting to: {DB_PATH}")
    if not DB_PATH.exists():
        print(f"ERROR: Database not found at {DB_PATH}. Run init_database() first.")
        return False

    already_migrated = False
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    try:
        # 1. Kiểm tra đã migrate chưa
        if _table_exists(conn, "schema_migrations"):
            row = conn.execute(
                "SELECT 1 FROM schema_migrations WHERE version='v4.0'"
            ).fetchone()
            already_migrated = row is not None
            if already_migrated:
                print("[skip] Migration v4.0 đã chạy - bỏ qua (idempotent)")

        # 2. Backup trước khi đổi schema (chỉ khi chưa migrate)
        if not already_migrated:
            _backup_database()

        # 3. Tạo bảng (idempotent)
        from db import V4_TABLES_SQL, V4_COLUMN_PATCHES
        conn.executescript(V4_TABLES_SQL)

        # 4. Bổ sung cột còn thiếu (idempotent)
        for table, column, col_type in V4_COLUMN_PATCHES:
            if _table_exists(conn, table) and column not in _table_columns(conn, table):
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
                print(f"[patch] Added {table}.{column}")

        # 5. Ghi nhận phiên bản migration
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                executed_at TEXT NOT NULL
            )
        """)
        conn.execute(
            "INSERT OR IGNORE INTO schema_migrations (version, executed_at) VALUES (?, ?)",
            ("v4.0", datetime.now().isoformat())
        )
        conn.commit()

        # 6. Kiểm tra kết quả
        required = ['template_fields', 'template_field_defaults',
                    'document_drafts', 'draft_field_values', 'export_history']
        missing = [t for t in required if not _table_exists(conn, t)]
        if missing:
            print(f"ERROR: Tables missing after migration: {missing}")
            return False
        print(f"OK: {', '.join(required)}")

        # Kiểm tra dữ liệu cũ được bảo toàn
        count_templates = conn.execute("SELECT COUNT(*) FROM templates").fetchone()[0]
        print(f"[verify] templates rows preserved: {count_templates}")
        return True

    except Exception as e:
        conn.rollback()
        print(f"ERROR: Migration failed (rolled back, DB gốc không đổi): {e}")
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    ok = run_migration()
    exit(0 if ok else 1)
