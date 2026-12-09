#!/usr/bin/env python3
"""
template_config_dialog.py - Configure template fields (Source Value / Output Text)
SRS v4.0 §8: Field configuration dialog
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QHeaderView, QAbstractItemView, QComboBox,
    QCheckBox, QSpinBox, QLineEdit, QMessageBox, QDialogButtonBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from typing import List, Dict, Optional
import json


class TemplateConfigDialog(QDialog):
    """Dialog for configuring template fields: Label, Source Value, Output Text, Type, Required, Visible, Sort."""
    
    config_saved = Signal(list)  # Emits list of field configs
    
    FIELD_TYPES = ['text', 'multiline', 'number', 'date', 'select', 'checkbox']
    
    def __init__(self, template_id: int, template_name: str, fields: List[Dict], 
                 defaults: List[Dict], parent=None):
        super().__init__(parent)
        self.template_id = template_id
        self.template_name = template_name
        self.fields = fields  # From template_fields table
        self.defaults = {d['field_id']: d for d in defaults}  # From template_field_defaults
        self._configs: List[Dict] = []  # Collected configs (read by caller after exec())
        self._last_error: Optional[str] = None
        
        self.setWindowTitle(f"Cau hinh mau: {template_name}")
        self.setModal(True)
        self.resize(900, 500)
        
        self._setup_ui()
        self._populate_table()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Header
        header = QLabel(f"Cau hinh cac truong cho mau: <b>{self.template_name}</b>")
        header.setWordWrap(True)
        layout.addWidget(header)
        
        # Instructions
        instr = QLabel(
            "<b>Source Value</b>: Gia tri goc (de trong = dung mac dinh)<br/>"
            "<b>Output Text</b>: Gia tri xuat ra van ban (de trong = dung Source Value)<br/>"
            "Neu Output Text khac Source Value -> danh dau 'Tuy chinh'"
        )
        instr.setWordWrap(True)
        instr.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(instr)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Nhan (Label)", "Source Value", "Output Text", "Kieu", "Bat buoc", "Hien thi", "Thu tu"
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(3, 80)
        self.table.setColumnWidth(4, 60)
        self.table.setColumnWidth(5, 60)
        self.table.setColumnWidth(6, 60)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self.btn_reset = QPushButton("Khoi phuc mac dinh")
        self.btn_reset.clicked.connect(self._reset_defaults)
        btn_layout.addWidget(self.btn_reset)
        
        btn_layout.addStretch()
        
        # Dedicated Save button (explicit, prominent, green) that persists the
        # Source Value / Output Text / config edits to the database immediately.
        self.btn_save = QPushButton("💾 Lưu cấu hình")
        self.btn_save.setStyleSheet(
            "QPushButton { background-color: #10b981; color: white; font-weight: bold; "
            "padding: 8px 16px; border-radius: 4px; } "
            "QPushButton:hover { background-color: #059669; }"
        )
        self.btn_save.clicked.connect(self._save_and_stay)
        btn_layout.addWidget(self.btn_save)
        
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.button_box.accepted.connect(self._on_accept)
        self.button_box.rejected.connect(self.reject)
        btn_layout.addWidget(self.button_box)
        
        layout.addLayout(btn_layout)
    
    def _populate_table(self):
        self.table.setRowCount(len(self.fields))
        
        for row, field in enumerate(self.fields):
            field_id = field['id']
            default = self.defaults.get(field_id, {})
            
            # 0: Label (read-only)
            label_item = QTableWidgetItem(field['label'])
            label_item.setFlags(label_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            label_item.setToolTip(f"Key: {field['internal_key']}")
            self.table.setItem(row, 0, label_item)
            
            # 1: Source Value
            source_val = default.get('source_value', '')
            source_item = QTableWidgetItem(source_val)
            source_item.setToolTip("Gia tri goc cho truong nay")
            self.table.setItem(row, 1, source_item)
            
            # 2: Output Text
            output_val = default.get('output_text', '')
            output_item = QTableWidgetItem(output_val)
            output_item.setToolTip("Gia tri xuat ra van ban (uu tien hon Source Value)")
            self.table.setItem(row, 2, output_item)
            
            # 3: Type (ComboBox)
            type_combo = QComboBox()
            type_combo.addItems(self.FIELD_TYPES)
            current_type = field.get('field_type', 'text')
            idx = type_combo.findText(current_type)
            if idx >= 0:
                type_combo.setCurrentIndex(idx)
            type_combo.setProperty("field_id", field_id)
            self.table.setCellWidget(row, 3, type_combo)
            
            # 4: Required (CheckBox)
            req_check = QCheckBox()
            req_check.setChecked(bool(field.get('required', 0)))
            req_check.setProperty("field_id", field_id)
            self.table.setCellWidget(row, 4, req_check)
            
            # 5: Visible (CheckBox)
            vis_check = QCheckBox()
            vis_check.setChecked(bool(field.get('visible', 1)))
            vis_check.setProperty("field_id", field_id)
            self.table.setCellWidget(row, 5, vis_check)
            
            # 6: Sort Order (SpinBox)
            sort_spin = QSpinBox()
            sort_spin.setRange(0, 999)
            sort_spin.setValue(field.get('sort_order', row))
            sort_spin.setProperty("field_id", field_id)
            self.table.setCellWidget(row, 6, sort_spin)
            
            # Store field_id in row for reference
            self.table.setVerticalHeaderItem(row, QTableWidgetItem(str(field_id)))
    
    def _reset_defaults(self):
        """Reset all values to empty (will use template defaults on save)."""
        reply = QMessageBox.question(
            self, "Khoi phuc mac dinh",
            "Xoa tat ca Source Value va Output Text? Se dung gia tri mac dinh cua mau.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            for row in range(self.table.rowCount()):
                self.table.item(row, 1).setText("")  # Source Value
                self.table.item(row, 2).setText("")  # Output Text
    
    def _collect_configs(self) -> List[Dict]:
        """Collect all field configurations from table."""
        configs = []
        for row in range(self.table.rowCount()):
            field_id = int(self.table.verticalHeaderItem(row).text())
            
            # Get values from cells
            source_value = self.table.item(row, 1).text().strip()
            output_text = self.table.item(row, 2).text().strip()
            
            # Get widgets
            type_combo = self.table.cellWidget(row, 3)
            req_check = self.table.cellWidget(row, 4)
            vis_check = self.table.cellWidget(row, 5)
            sort_spin = self.table.cellWidget(row, 6)
            
            config = {
                'field_id': field_id,
                'field_type': type_combo.currentText() if type_combo else 'text',
                'required': 1 if req_check.isChecked() else 0,
                'visible': 1 if vis_check.isChecked() else 0,
                'sort_order': sort_spin.value() if sort_spin else row,
            }
            
            # Always persist both values (even empty) so that clearing a cell
            # (e.g. via "Khoi phuc mac dinh") actually resets the stored default.
            config['source_value'] = source_value
            config['output_text'] = output_text
            
            configs.append(config)
        
        return configs
    
    def _on_accept(self):
        # Persist the edits to the database, then close.
        configs = self._collect_configs()
        self._configs = configs
        self._persist_configs(configs)
        if self._last_error is not None:
            # On save failure, keep the dialog open so the user can fix/retry.
            QMessageBox.critical(self, "Lỗi lưu", self._last_error)
            return
        self.accept()
    
    def _save_and_stay(self):
        """Explicit 'Lưu' button: persist edits and stay open for continued editing."""
        configs = self._collect_configs()
        self._configs = configs
        self._persist_configs(configs)
        if self._last_error is not None:
            QMessageBox.critical(self, "Lỗi lưu", self._last_error)
            return
        QMessageBox.information(self, "Thành công", "Đã lưu cấu hình trường vào database.")
    
    def _persist_configs(self, configs: List[Dict]):
        """Write configs to the database. Sets self._last_error on failure."""
        self._last_error = None
        if not configs:
            return
        try:
            from templates import update_template_field_config
            update_template_field_config(self.template_id, configs)
        except Exception as e:
            import logging
            logging.getLogger('htst.ui.template').error(f"Error saving config: {e}")
            self._last_error = str(e)
    
    @staticmethod
    def show_dialog(template_id: int, template_name: str, fields: List[Dict], 
                    defaults: List[Dict], parent=None) -> Optional[List[Dict]]:
        """Static method to show dialog and return the persisted configs if accepted.

        Persistence now happens inside _on_accept() (before exec() returns), so the
        caller simply reads dialog._configs - no signal timing race.
        """
        dialog = TemplateConfigDialog(template_id, template_name, fields, defaults, parent)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog._configs
        return None


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Mock data
    fields = [
        {'id': 1, 'label': '{{ten_doanh_nghiep}}', 'internal_key': 'ten_doanh_nghiep', 'field_type': 'text', 'required': 1, 'visible': 1, 'sort_order': 0},
        {'id': 2, 'label': '{{ma_so_thue}}', 'internal_key': 'ma_so_thue', 'field_type': 'text', 'required': 1, 'visible': 1, 'sort_order': 1},
        {'id': 3, 'label': '{{ngay_ky}}', 'internal_key': 'ngay_ky', 'field_type': 'date', 'required': 0, 'visible': 1, 'sort_order': 2},
    ]
    defaults = [
        {'field_id': 1, 'source_value': 'CONG TY TNHH ABC', 'output_text': ''},
        {'field_id': 2, 'source_value': '0123456789', 'output_text': ''},
    ]
    
    result = TemplateConfigDialog.show_dialog(1, "Mau hop dong", fields, defaults)
    print("Result:", result)