#!/usr/bin/env python3
"""
documents.py - Document draft management core module
SRS v4.0 §10.5-10.7: document_drafts, draft_field_values, export_history
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
import uuid


@dataclass
class DocumentDraft:
    id: int = 0
    template_id: int = 0
    name: str = ""
    status: str = "draft"
    created_at: str = ""
    updated_at: str = ""


@dataclass
class DraftFieldValue:
    id: int = 0
    draft_id: int = 0
    field_id: int = 0
    source_value: str = ""
    output_text: str = ""
    output_is_customized: int = 0
    created_at: str = ""
    updated_at: str = ""


@dataclass
class ExportHistory:
    id: int = 0
    draft_id: int = 0
    template_id: int = 0
    output_path: str = ""
    exported_at: str = ""


class DocumentManager:
    """Manage document drafts, field values, and export history."""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path).resolve()
        self._ensure_connection()
    
    def _ensure_connection(self):
        """Test database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.close()
    
    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    # ==================== DRAFT MANAGEMENT ====================
    
    def create_draft(self, template_id: int, name: str = "") -> int:
        """Create a new draft for a template. Returns draft_id."""
        if not name:
            name = f"Bản nháp {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        
        now = datetime.now().isoformat()
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """INSERT INTO document_drafts (template_id, name, status, created_at, updated_at)
                   VALUES (?, ?, 'draft', ?, ?)""",
                (template_id, name, now, now)
            )
            conn.commit()
            draft_id = cursor.lastrowid
            self._init_draft_field_values(draft_id, template_id)
            return draft_id
        finally:
            conn.close()
    
    def _init_draft_field_values(self, draft_id: int, template_id: int):
        """Initialize draft field values from template defaults."""
        conn = self._get_connection()
        try:
            # Get template fields with defaults
            rows = conn.execute(
                """SELECT tf.id as field_id, tf.internal_key, 
                          COALESCE(tfd.source_value, '') as source_value,
                          COALESCE(tfd.output_text, '') as output_text
                   FROM template_fields tf
                   LEFT JOIN template_field_defaults tfd ON tf.id = tfd.field_id AND tfd.template_id = tf.template_id
                   WHERE tf.template_id = ?""",
                (template_id,)
            ).fetchall()
            
            now = datetime.now().isoformat()
            for row in rows:
                conn.execute(
                    """INSERT INTO draft_field_values (draft_id, field_id, source_value, output_text, output_is_customized, created_at, updated_at)
                       VALUES (?, ?, ?, ?, 0, ?, ?)""",
                    (draft_id, row['field_id'], row['source_value'], row['output_text'], now, now)
                )
            conn.commit()
        finally:
            conn.close()
    
    def get_draft(self, draft_id: int) -> Optional[DocumentDraft]:
        """Get draft by ID."""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM document_drafts WHERE id = ?", (draft_id,)
            ).fetchone()
            return DocumentDraft(**dict(row)) if row else None
        finally:
            conn.close()
    
    def get_drafts_by_template(self, template_id: int) -> List[DocumentDraft]:
        """Get all drafts for a template."""
        conn = self._get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM document_drafts WHERE template_id = ? ORDER BY updated_at DESC",
                (template_id,)
            ).fetchall()
            return [DocumentDraft(**dict(r)) for r in rows]
        finally:
            conn.close()
    
    def update_draft(self, draft_id: int, name: Optional[str] = None, status: Optional[str] = None) -> bool:
        """Update draft name/status."""
        updates = []
        params = []
        if name is not None:
            updates.append("name = ?")
            params.append(name)
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if not updates:
            return False
        
        updates.append("updated_at = ?")
        params.append(datetime.now().isoformat())
        params.append(draft_id)
        
        conn = self._get_connection()
        try:
            conn.execute(f"UPDATE document_drafts SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
            return True
        finally:
            conn.close()
    
    def delete_draft(self, draft_id: int) -> bool:
        """Delete a draft (cascades to field values and exports)."""
        conn = self._get_connection()
        try:
            conn.execute("DELETE FROM document_drafts WHERE id = ?", (draft_id,))
            conn.commit()
            return True
        finally:
            conn.close()
    
    def clone_draft(self, draft_id: int, new_name: str = "") -> int:
        """Clone an existing draft with all field values."""
        conn = self._get_connection()
        try:
            # Get original draft
            draft = conn.execute("SELECT * FROM document_drafts WHERE id = ?", (draft_id,)).fetchone()
            if not draft:
                raise ValueError("Draft not found")
            
            template_id = draft['template_id']
            name = new_name or f"{draft['name']} (Copy)"
            now = datetime.now().isoformat()
            
            # Create new draft
            cursor = conn.execute(
                """INSERT INTO document_drafts (template_id, name, status, created_at, updated_at)
                   VALUES (?, ?, 'draft', ?, ?)""",
                (template_id, name, now, now)
            )
            new_draft_id = cursor.lastrowid
            
            # Copy field values
            field_values = conn.execute(
                "SELECT * FROM draft_field_values WHERE draft_id = ?", (draft_id,)
            ).fetchall()
            
            for fv in field_values:
                conn.execute(
                    """INSERT INTO draft_field_values (draft_id, field_id, source_value, output_text, output_is_customized, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (new_draft_id, fv['field_id'], fv['source_value'], fv['output_text'], fv['output_is_customized'], now, now)
                )
            
            conn.commit()
            return new_draft_id
        finally:
            conn.close()
    
    # ==================== FIELD VALUES ====================
    
    def get_draft_field_values(self, draft_id: int) -> List[Dict]:
        """Get all field values for a draft with field metadata."""
        conn = self._get_connection()
        try:
            rows = conn.execute(
                """SELECT dfv.*, tf.label, tf.internal_key, tf.field_type, tf.required, tf.visible, tf.sort_order
                   FROM draft_field_values dfv
                   JOIN template_fields tf ON dfv.field_id = tf.id
                   WHERE dfv.draft_id = ?
                   ORDER BY tf.sort_order""",
                (draft_id,)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
    
    def update_field_value(self, draft_id: int, field_id: int, 
                          source_value: Optional[str] = None,
                          output_text: Optional[str] = None,
                          output_is_customized: Optional[int] = None) -> bool:
        """Update a single field value in a draft."""
        updates = []
        params = []
        
        if source_value is not None:
            updates.append("source_value = ?")
            params.append(source_value)
        if output_text is not None:
            updates.append("output_text = ?")
            params.append(output_text)
        if output_is_customized is not None:
            updates.append("output_is_customized = ?")
            params.append(output_is_customized)
        
        if not updates:
            return False
        
        updates.append("updated_at = ?")
        params.append(datetime.now().isoformat())
        params.extend([draft_id, field_id])
        
        conn = self._get_connection()
        try:
            conn.execute(
                f"UPDATE draft_field_values SET {', '.join(updates)} WHERE draft_id = ? AND field_id = ?",
                params
            )
            conn.commit()
            return True
        finally:
            conn.close()
    
    def bulk_update_field_values(self, draft_id: int, values: Dict[int, Dict[str, Any]]) -> bool:
        """Bulk update field values for a draft."""
        conn = self._get_connection()
        try:
            now = datetime.now().isoformat()
            for field_id, val in values.items():
                conn.execute(
                    """UPDATE draft_field_values 
                       SET source_value = ?, output_text = ?, output_is_customized = ?, updated_at = ?
                       WHERE draft_id = ? AND field_id = ?""",
                    (val.get('source_value', ''), val.get('output_text', ''),
                     val.get('output_is_customized', 0), now, draft_id, field_id)
                )
            conn.commit()
            return True
        finally:
            conn.close()
    
    # ==================== EXPORT HISTORY ====================
    
    def log_export(self, draft_id: int, template_id: int, output_path: str) -> int:
        """Log an export event."""
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                """INSERT INTO export_history (draft_id, template_id, output_path, exported_at)
                   VALUES (?, ?, ?, ?)""",
                (draft_id, template_id, output_path, datetime.now().isoformat())
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()
    
    def get_export_history(self, draft_id: int) -> List[ExportHistory]:
        """Get export history for a draft."""
        conn = self._get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM export_history WHERE draft_id = ? ORDER BY exported_at DESC",
                (draft_id,)
            ).fetchall()
            return [ExportHistory(**dict(r)) for r in rows]
        finally:
            conn.close()
    
    # ==================== TEMPLATE FIELD DEFAULTS ====================
    
    def set_template_field_defaults(self, template_id: int, defaults: List[Dict]) -> bool:
        """Set default Source Value / Output Text for template fields."""
        conn = self._get_connection()
        try:
            now = datetime.now().isoformat()
            for d in defaults:
                conn.execute(
                    """INSERT OR REPLACE INTO template_field_defaults 
                       (template_id, field_id, source_value, output_text, updated_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (template_id, d['field_id'], d.get('source_value', ''),
                     d.get('output_text', ''), now)
                )
            conn.commit()
            return True
        finally:
            conn.close()
    
    def get_template_field_defaults(self, template_id: int) -> List[Dict]:
        """Get template field defaults."""
        conn = self._get_connection()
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


def get_document_manager() -> DocumentManager:
    """Get DocumentManager instance with default database path."""
    db_path = Path(__file__).parent.parent / "data" / "database.sqlite"
    return DocumentManager(str(db_path))


if __name__ == "__main__":
    # Quick test
    dm = get_document_manager()
    print("DocumentManager initialized")
    print(f"DB: {dm.db_path}")