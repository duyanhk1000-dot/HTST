# -*- coding: utf-8 -*-
"""
Dialog nhập giá trị trường với hỗ trợ định dạng văn bản.
Sử dụng khi tạo văn bản mới từ mẫu.
"""
import json
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QComboBox, QPushButton, QGroupBox, QFormLayout, QSpinBox,
    QCheckBox, QMessageBox, QWidget, QScrollArea
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from db import get_templates


class FieldValueDialog(QDialog):
    """Dialog nhập giá trị trường cho từng biến trong template."""
    
    def __init__(self, parent, dossier_id: int = None, existing_fields: dict = None):
        super().__init__(parent)
        self.dossier_id = dossier_id
        self.existing_fields = existing_fields or {}
        self.field_widgets = {}  # key -> widget dict
        self.selected_template_info = None
        
        self.setWindowTitle("Nhập giá trị - Tạo văn bản mới")
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)
        
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # === Section 1: Template & Title ===
        header_group = QGroupBox("📋 Thông tin văn bản")
        header_layout = QFormLayout()
        
        # Template selector
        self.template_combo = QComboBox()
        templates = get_templates()
        for t in templates:
            self.template_combo.addItem(f"{t['name']} ({t.get('category', 'Khác')})", t['id'])
        self.template_combo.currentIndexChanged.connect(self.on_template_changed)
        header_layout.addRow("Chọn mẫu:", self.template_combo)
        
        # Document title
        self.doc_title_input = QLineEdit()
        self.doc_title_input.setPlaceholderText("VD: Tờ trình số 01/TTr-KHLCNT")
        header_layout.addRow("Tiêu đề:", self.doc_title_input)
        
        header_group.setLayout(header_layout)
        layout.addWidget(header_group)
        
        # === Section 2: Field values ===
        fields_label = QLabel("<b>💡 Giá trị các trường:</b>")
        fields_label.setStyleSheet("color: #1e40af; font-size: 12px;")
        layout.addWidget(fields_label)
        
        # Instructions
        instr = QLabel("Nhập giá trị và chọn định dạng (đậm/nghiêng/gạch chân/cỡ chữ) cho từng trường:")
        instr.setStyleSheet("color: #64748b; font-size: 11px;")
        instr.setWordWrap(True)
        layout.addWidget(instr)
        
        # Scrollable fields area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QScrollArea.NoFrame)
        
        self.fields_container = QWidget()
        self.fields_layout = QVBoxLayout()
        self.fields_layout.setSpacing(8)
        self.fields_layout.setContentsMargins(0, 0, 0, 0)
        self.fields_container.setLayout(self.fields_layout)
        
        self.scroll_area.setWidget(self.fields_container)
        layout.addWidget(self.scroll_area)
        
        # Add stretch to push content up
        layout.addStretch()
        
        # === Buttons ===
        btn_layout = QHBoxLayout()
        
        create_btn = QPushButton("✓ Tạo văn bản")
        create_btn.setStyleSheet("""
            QPushButton {
                background-color: #10b981;
                color: white;
                font-weight: bold;
                padding: 10px 20px;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #059669; }
        """)
        create_btn.clicked.connect(self.accept)
        
        cancel_btn = QPushButton("✕ Hủy")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #64748b;
                color: white;
                padding: 10px 20px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #475569; }
        """)
        cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addStretch()
        btn_layout.addWidget(create_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
    
    def on_template_changed(self):
        """Clear and rebuild field widgets when template changes."""
        # Clear existing widgets
        while self.fields_layout.count():
            child = self.fields_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.field_widgets.clear()
        
        # Get selected template
        template_id = self.template_combo.currentData()
        if not template_id:
            return
        
        from db import get_template
        template = get_template(template_id)
        if not template:
            return
        
        self.selected_template_info = template
        self.setWindowTitle(f"Nhập giá trị - {template['name']}")
        
        # Parse schema
        schema_json = template.get('field_schema', '')
        if not schema_json:
            no_fields = QLabel("⚠️ Mẫu này chưa có trường nào được định nghĩa.")
            no_fields.setStyleSheet("color: #dc2626; padding: 10px;")
            self.fields_layout.addWidget(no_fields)
            return
        
        try:
            schema = json.loads(schema_json)
            fields = schema.get('fields', [])
        except:
            no_fields = QLabel("⚠️ Không thể đọc schema của mẫu.")
            no_fields.setStyleSheet("color: #dc2626; padding: 10px;")
            self.fields_layout.addWidget(no_fields)
            return
        
        if not fields:
            no_fields = QLabel("⚠️ Không tìm thấy biến nào trong mẫu này.")
            no_fields.setStyleSheet("color: #dc2626; padding: 10px;")
            self.fields_layout.addWidget(no_fields)
        else:
            for field in fields:
                key = field['key']
                label = field.get('label', key)
                required = field.get('required', False)
                
                row_widget = self._create_field_row(key, label, required)
                self.fields_layout.addWidget(row_widget)
            
            self.fields_layout.addStretch()
    
    def _create_field_row(self, key: str, label: str, required: bool) -> QWidget:
        """Tạo widget cho 1 trường với định dạng."""
        row = QWidget()
        row_layout = QHBoxLayout()
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(10)
        
        # Label
        req_mark = " *" if required else ""
        lbl = QLabel(f"<b>{label}</b>{req_mark}")
        lbl.setMaximumWidth(140)
        row_layout.addWidget(lbl)
        
        # Input value
        input_edit = QLineEdit()
        input_edit.setPlaceholderText(f"Nhập {label}...")
        input_edit.setMinimumWidth(180)
        
        # Load existing value if any
        existing = self.existing_fields.get(key, {})
        if existing:
            input_edit.setText(existing.get('value', ''))
        
        row_layout.addWidget(input_edit)
        
        # Format group
        fmt_group = QGroupBox("")
        fmt_layout = QHBoxLayout()
        fmt_layout.setContentsMargins(5, 2, 5, 2)
        
        # Bold checkbox
        bold_cb = QCheckBox("B")
        bold_cb.setToolTip("In đậm")
        existing_fmt = existing.get('format')
        if isinstance(existing_fmt, str):
            try:
                existing_fmt = json.loads(existing_fmt)
            except:
                existing_fmt = None
        if existing_fmt and existing_fmt.get('bold'):
            bold_cb.setChecked(True)
        fmt_layout.addWidget(bold_cb)
        
        # Italic checkbox
        italic_cb = QCheckBox("I")
        italic_cb.setToolTip("In nghiêng")
        if existing_fmt and existing_fmt.get('italic'):
            italic_cb.setChecked(True)
        fmt_layout.addWidget(italic_cb)
        
        # Underline checkbox
        underline_cb = QCheckBox("U")
        underline_cb.setToolTip("Gạch chân")
        if existing_fmt and existing_fmt.get('underline'):
            underline_cb.setChecked(True)
        fmt_layout.addWidget(underline_cb)
        
        # Size combo
        size_cb = QComboBox()
        size_cb.addItems(['10', '11', '12', '14', '16', '18', '20', '24', '28', '32'])
        if existing_fmt and existing_fmt.get('size'):
            try:
                size_cb.setCurrentText(str(existing_fmt['size']))
            except:
                pass
        size_cb.setToolTip("Cỡ chữ")
        fmt_layout.addWidget(size_cb)
        
        fmt_group.setLayout(fmt_layout)
        row_layout.addWidget(fmt_group)
        
        row.setLayout(row_layout)
        
        # Store widgets
        self.field_widgets[key] = {
            'input': input_edit,
            'bold': bold_cb,
            'italic': italic_cb,
            'underline': underline_cb,
            'size': size_cb
        }
        
        return row
    
    def get_field_values(self):
        """Trả về dict giá trị các trường đã nhập kèm định dạng."""
        result = {}
        fields = self._get_current_fields()
        
        for field in fields:
            key = field['key']
            if key not in self.field_widgets:
                continue
            
            w = self.field_widgets[key]
            value = w['input'].text().strip()
            
            fmt = {}
            if w['bold'].isChecked():
                fmt['bold'] = True
            if w['italic'].isChecked():
                fmt['italic'] = True
            if w['underline'].isChecked():
                fmt['underline'] = True
            try:
                fmt['size'] = int(w['size'].currentText())
            except:
                pass
            
            result[key] = {
                'value': value,
                'type': field.get('type', 'TEXT'),
                'required': field.get('required', False),
                'format': fmt if fmt else None
            }
        
        return result
    
    def _get_current_fields(self):
        """Lấy danh sách trường từ template hiện tại."""
        if not self.selected_template_info:
            return []
        
        schema_json = self.selected_template_info.get('field_schema', '')
        if not schema_json:
            return []
        try:
            schema = json.loads(schema_json)
            return schema.get('fields', [])
        except:
            return []
    
    def validate(self) -> tuple:
        """Kiểm tra tính hợp lệ, trả về (ok: bool, error_msg: str)."""
        if not self.selected_template_info:
            return False, "Vui lòng chọn mẫu văn bản"
        
        if not self.doc_title_input.text().strip():
            return False, "Vui lòng nhập tiêu đề văn bản"
        
        values = self.get_field_values()
        fields = self._get_current_fields()
        
        for field in fields:
            key = field['key']
            required = field.get('required', False)
            if required and not values.get(key, {}).get('value'):
                return False, f"Trường bắt buộc '{field.get('label', key)}' chưa điền giá trị"
        
        return True, ""
