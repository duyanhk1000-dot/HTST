#!/usr/bin/env python3
"""
document_editor.py - Two-column form editor for document drafts
SRS v4.0 §9: Source Value | Output Text, auto-save debounce 500ms
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QHeaderView, QAbstractItemView, QLineEdit,
    QMessageBox, QSplitter, QTextEdit, QComboBox, QCheckBox, QSpinBox,
    QScrollArea, QFrame, QSizePolicy, QPlainTextEdit
)
from PySide6.QtCore import Qt, Signal, QTimer, QObject
from PySide6.QtGui import QFont, QColor
from typing import List, Dict, Optional, Callable
import json
import logging

from docx_engine import split_tag
import field_links

logger = logging.getLogger('htst.document_editor')


# ---------------------------------------------------------------------------
# Cac o nhap co chung giao dien: text() / setText() / setPlaceholderText()
# va tin hieu edited(str) -> FieldRowWidget dung chung cho moi loai o.
# ---------------------------------------------------------------------------
class _LineEdit(QLineEdit):
    edited = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.textChanged.connect(self.edited)


class _MultiEdit(QPlainTextEdit):
    """O nhieu dong cho the {{ten|ml}}."""
    edited = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTabChangesFocus(True)
        self.setFixedHeight(72)
        self.textChanged.connect(lambda: self.edited.emit(self.toPlainText()))

    def text(self) -> str:
        return self.toPlainText()

    def setText(self, value: str):
        self.setPlainText(value)


class _ComboEdit(QComboBox):
    """O chon co the go tay, danh sach lay tu danh muc ({{ten|ds:loai}})."""
    edited = Signal(str)

    def __init__(self, items: List[str], parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.addItems(items)
        self.setCurrentIndex(-1)
        self.editTextChanged.connect(self.edited)

    def text(self) -> str:
        return self.currentText()

    def setText(self, value: str):
        self.setEditText(value)

    def setPlaceholderText(self, value: str):
        if self.lineEdit() is not None:
            self.lineEdit().setPlaceholderText(value)


def _display_name(field: Dict) -> str:
    """'{{khonhap|ds:kho}}' -> 'khonhap' (khong hien dau {{ }} va tuy chon)."""
    label = field.get('label') or ''
    if label.startswith('{{'):
        name, _ = split_tag(label)
        if name:
            return name
    return field.get('internal_key', label)


class FieldRowWidget(QWidget):
    """Single row widget for Source Value | Output Text editing."""
    
    value_changed = Signal(int, str, str, bool)  # field_id, source, output, output_customized
    
    def __init__(self, field: Dict, parent=None, items: Optional[List[str]] = None):
        super().__init__(parent)
        self.field = field
        self._items = items  # != None -> o chon tu danh muc
        self.field_id = field['id']
        self._output_customized = False
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(8)
        
        # Label column
        label = QLabel(_display_name(self.field))
        label.setMinimumWidth(180)
        label.setMaximumWidth(220)
        label.setWordWrap(True)
        label.setStyleSheet("font-weight: bold; color: #333;")
        label.setToolTip(f"Key: {self.field['internal_key']}\nType: {self.field['field_type']}")
        layout.addWidget(label)
        
        # Source Value
        multiline = self.field.get('field_type') == 'multiline'
        if self._items is not None:
            self.source_edit = _ComboEdit(self._items)
        elif multiline:
            self.source_edit = _MultiEdit()
        else:
            self.source_edit = _LineEdit()
        self.source_edit.setPlaceholderText("Source Value")
        self.source_edit.setToolTip("Giá trị gốc")
        self.source_edit.edited.connect(self._on_source_changed)
        layout.addWidget(self.source_edit, 1)
        
        # Output Text
        self.output_edit = _MultiEdit() if multiline else _LineEdit()
        self.output_edit.setPlaceholderText("Output Text (để trống = dùng Source)")
        self.output_edit.setToolTip("Giá trị xuất ra văn bản. Nếu khác Source Value → tự động đánh dấu tùy chỉnh")
        self.output_edit.edited.connect(self._on_output_changed)
        layout.addWidget(self.output_edit, 1)
        
        # Customized indicator
        self.custom_label = QLabel()
        self.custom_label.setFixedWidth(24)
        self.custom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.custom_label.setStyleSheet("color: #e67e22; font-weight: bold;")
        layout.addWidget(self.custom_label)
    
    def set_values(self, source_value: str, output_text: str, output_is_customized: int = 0):
        """Set field values without triggering signals."""
        self.source_edit.blockSignals(True)
        self.output_edit.blockSignals(True)
        
        self.source_edit.setText(source_value)
        self.output_edit.setText(output_text)
        self._output_customized = bool(output_is_customized)
        self._update_custom_indicator()
        
        self.source_edit.blockSignals(False)
        self.output_edit.blockSignals(False)
    
    def apply_linked_value(self, value: str):
        """Duoc goi khi o khoa (lien ket danh muc) doi: dat ca Source va Output, luu 1 lan."""
        self.set_values(value, value, 0)
        self._emit_change()

    def _on_source_changed(self, text: str):
        # If output is empty and not customized, mirror source to output
        if not self._output_customized and not self.output_edit.text():
            self.output_edit.blockSignals(True)
            self.output_edit.setText(text)
            self.output_edit.blockSignals(False)
        self._emit_change()
    
    def _on_output_changed(self, text: str):
        # Mark as customized if output differs from source
        source = self.source_edit.text()
        was_customized = self._output_customized
        self._output_customized = (text != source)
        if self._output_customized != was_customized:
            self._update_custom_indicator()
        self._emit_change()
    
    def _update_custom_indicator(self):
        if self._output_customized:
            self.custom_label.setText("✎")
            self.custom_label.setToolTip("Output Text đã được tùy chỉnh")
            self.output_edit.setStyleSheet("background-color: #fffbe6; border: 1px solid #e67e22;")
        else:
            self.custom_label.setText("")
            self.custom_label.setToolTip("")
            self.output_edit.setStyleSheet("")
    
    def _emit_change(self):
        self.value_changed.emit(
            self.field_id,
            self.source_edit.text(),
            self.output_edit.text(),
            self._output_customized
        )
    
    def get_values(self) -> Dict:
        return {
            'field_id': self.field_id,
            'source_value': self.source_edit.text(),
            'output_text': self.output_edit.text(),
            'output_is_customized': 1 if self._output_customized else 0
        }


class DocumentEditor(QWidget):
    """Main document editor widget with two-column form."""
    
    draft_saved = Signal()  # Emitted after auto-save
    export_requested = Signal(str)  # Emitted with output path when user clicks Export
    
    def __init__(self, draft_id: int, template_id: int, template_name: str, 
                 fields: List[Dict], field_values: List[Dict],
                 document_manager, export_func: Callable,
                 parent=None):
        super().__init__(parent)
        self.draft_id = draft_id
        self.template_id = template_id
        self.template_name = template_name
        self.fields = fields
        self.field_values = {fv['field_id']: fv for fv in field_values}
        self.document_manager = document_manager
        self.export_func = export_func
        
        # Auto-save timer (500ms debounce)
        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(500)
        self._save_timer.timeout.connect(self._auto_save)
        
        self._dirty_fields = {}  # field_id -> values dict
        self._row_widgets = {}  # field_id -> FieldRowWidget
        self._key_by_id = {f['id']: f.get('internal_key') for f in fields}
        self._row_by_key = {}  # internal_key -> FieldRowWidget
        self._links = self._load_links()
        
        self._setup_ui()
        self._populate_fields()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        title = QLabel(f"<b>Soạn thảo:</b> {self.template_name}")
        title.setStyleSheet("font-size: 14px;")
        toolbar.addWidget(title)
        
        toolbar.addStretch()
        
        self.status_label = QLabel("Sẵn sàng")
        self.status_label.setStyleSheet("color: #666; font-size: 11px;")
        toolbar.addWidget(self.status_label)
        
        self.btn_save = QPushButton("Lưu ngay")
        self.btn_save.clicked.connect(self._manual_save)
        self.btn_save.setEnabled(False)
        toolbar.addWidget(self.btn_save)
        
        self.btn_export = QPushButton("Xuất Word")
        self.btn_export.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 6px 16px;")
        self.btn_export.clicked.connect(self._on_export)
        toolbar.addWidget(self.btn_export)
        
        layout.addLayout(toolbar)
        
        # Scroll area for fields
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.fields_container = QWidget()
        self.fields_layout = QVBoxLayout(self.fields_container)
        self.fields_layout.setContentsMargins(0, 0, 0, 0)
        self.fields_layout.setSpacing(4)
        self.fields_layout.addStretch()
        
        scroll.setWidget(self.fields_container)
        layout.addWidget(scroll)
    
    def _load_links(self) -> Dict:
        """Lien ket truong <-> danh muc; loi danh muc khong duoc lam hong form."""
        try:
            return field_links.resolve_links(self.fields)
        except Exception as e:
            logger.warning(f"Khong nap duoc lien ket danh muc: {e}")
            return {'combos': {}, 'deps': {}}

    def _populate_fields(self):
        # Clear existing
        for widget in self._row_widgets.values():
            widget.deleteLater()
        self._row_widgets.clear()
        self._row_by_key.clear()
        
        # Add fields in sort_order
        sorted_fields = sorted(self.fields, key=lambda f: f.get('sort_order', 0))
        
        for field in sorted_fields:
            if not field.get('visible', 1):
                continue
            
            field_id = field['id']
            fv = self.field_values.get(field_id, {})
            
            combo = self._links['combos'].get(field.get('internal_key'))
            items = [e['name'] for e in combo['entries']] if combo else None
            row = FieldRowWidget(field, items=items)
            row.value_changed.connect(self._on_field_changed)
            
            row.set_values(
                fv.get('source_value', ''),
                fv.get('output_text', ''),
                fv.get('output_is_customized', 0)
            )
            
            self.fields_layout.insertWidget(self.fields_layout.count() - 1, row)
            self._row_widgets[field_id] = row
            self._row_by_key[field.get('internal_key')] = row
    
    def _apply_links(self, field_id: int, source: str):
        """Nguoi dung doi o khoa -> tu dien cac o phu thuoc theo danh muc."""
        key = self._key_by_id.get(field_id)
        if key not in self._links['combos']:
            return
        for dep_key, value in field_links.lookup(self._links, key, source).items():
            row = self._row_by_key.get(dep_key)
            if row is not None:
                row.apply_linked_value(value)

    def _on_field_changed(self, field_id: int, source: str, output: str, customized: bool):
        """Track dirty fields for auto-save."""
        self._dirty_fields[field_id] = {
            'source_value': source,
            'output_text': output,
            'output_is_customized': 1 if customized else 0
        }
        self._apply_links(field_id, source)
        self._save_timer.start()
        self.btn_save.setEnabled(True)
        self.status_label.setText("Đã thay đổi - tự động lưu sau 0.5s...")
        self.status_label.setStyleSheet("color: #e67e22; font-size: 11px;")
    
    def _auto_save(self):
        """Auto-save dirty fields to database."""
        if not self._dirty_fields:
            return
        
        try:
            self.document_manager.bulk_update_field_values(self.draft_id, self._dirty_fields)
            self._dirty_fields.clear()
            self.btn_save.setEnabled(False)
            self.status_label.setText("Đã lưu tự động")
            self.status_label.setStyleSheet("color: #27ae60; font-size: 11px;")
            self.draft_saved.emit()
            
            # Reset status after 2s
            QTimer.singleShot(2000, lambda: self._reset_status())
        except Exception as e:
            self.status_label.setText(f"Lỗi lưu: {e}")
            self.status_label.setStyleSheet("color: #e74c3c; font-size: 11px;")
    
    def _manual_save(self):
        """Force immediate save."""
        self._save_timer.stop()
        self._auto_save()
    
    def _reset_status(self):
        if not self._dirty_fields:
            self.status_label.setText("Sẵn sàng")
            self.status_label.setStyleSheet("color: #666; font-size: 11px;")
    
    def _on_export(self):
        """Trigger export - will be handled by parent."""
        self.export_func(self.draft_id)
    
    def get_all_values(self) -> Dict[int, Dict]:
        """Get current values from all field widgets."""
        values = {}
        for field_id, widget in self._row_widgets.items():
            values[field_id] = widget.get_values()
        return values
    
    def closeEvent(self, event):
        """Save on close if dirty."""
        if self._dirty_fields:
            self._save_timer.stop()
            self._auto_save()
        event.accept()


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Mock test
    fields = [
        {'id': 1, 'label': '{{ten_doanh_nghiep}}', 'internal_key': 'ten_doanh_nghiep', 'field_type': 'text', 'required': 1, 'visible': 1, 'sort_order': 0},
        {'id': 2, 'label': '{{ma_so_thue}}', 'internal_key': 'ma_so_thue', 'field_type': 'text', 'required': 1, 'visible': 1, 'sort_order': 1},
        {'id': 3, 'label': '{{ngay_ky}}', 'internal_key': 'ngay_ky', 'field_type': 'date', 'required': 0, 'visible': 1, 'sort_order': 2},
    ]
    field_values = [
        {'field_id': 1, 'source_value': 'CÔNG TY TNHH ABC', 'output_text': 'CÔNG TY TNHH ABC', 'output_is_customized': 0},
        {'field_id': 2, 'source_value': '0123456789', 'output_text': '0123456789', 'output_is_customized': 0},
    ]
    
    class MockDM:
        def bulk_update_field_values(self, draft_id, values):
            print("Saved:", values)
    
    editor = DocumentEditor(1, 1, "Test Template", fields, field_values, MockDM(), lambda x: print("Export", x))
    editor.resize(800, 500)
    editor.show()
    
    sys.exit(app.exec())