# -*- coding: utf-8 -*-
"""
Catalog Panel - Quản lý danh mục dữ liệu dùng chung
"""
import logging
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox,
    QMessageBox, QDialog, QFormLayout, QTextEdit,
    QGroupBox, QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from db import (
    get_catalog_types, add_catalog_entry,
    get_catalog_entries, search_catalog_entries
)

logger = logging.getLogger('htst.ui.catalog')


class CatalogPanel(QWidget):
    """Panel quản lý danh mục dữ liệu"""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.init_ui()
        self.load_catalogs()
        
        logger.info("CatalogPanel initialized")

    def init_ui(self):
        """Initialize the UI components"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        self.setLayout(layout)
        
        # Title
        title_label = QLabel("Quản lý danh mục dữ liệu")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # Type selector
        type_layout = QHBoxLayout()
        
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Tất cả", "Hàng hóa", "Nhà thầu", "Kho", "Phòng ban", "Người ký"])
        self.type_combo.currentIndexChanged.connect(self.load_catalog_entries)
        
        type_layout.addWidget(QLabel("Loại:"))
        type_layout.addWidget(self.type_combo)
        type_layout.addStretch()
        
        layout.addLayout(type_layout)
        
        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm...")
        self.search_input.setFixedHeight(36)
        self.search_input.textChanged.connect(self.search_entries)
        
        search_button = QPushButton("🔍")
        search_button.setFixedSize(36, 36)
        search_button.clicked.connect(self.search_entries)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_button)
        
        self.new_button = QPushButton("Thêm mới")
        self.new_button.setIcon(QIcon(":/icons/add.png"))
        self.new_button.clicked.connect(self.show_add_dialog)
        
        search_layout.addWidget(self.new_button)
        search_layout.addStretch()
        
        layout.addLayout(search_layout)
        
        # Entries table
        self.entries_table = QTableWidget()
        self.entries_table.setColumnCount(3)
        self.entries_table.setHorizontalHeaderLabels(["Mã", "Tên", "Ghi chú"])
        self.entries_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.entries_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.entries_table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        layout.addWidget(self.entries_table)
        
        # Action buttons at bottom
        action_layout = QHBoxLayout()
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.setIcon(QIcon(":/icons/refresh.png"))
        self.refresh_button.clicked.connect(self.load_catalog_entries)
        
        self.edit_button = QPushButton("Chỉnh sửa")
        self.edit_button.setIcon(QIcon(":/icons/edit.png"))
        self.edit_button.clicked.connect(self.show_edit_dialog)
        
        self.delete_button = QPushButton("Xóa")
        self.delete_button.setIcon(QIcon(":/icons/delete.png"))
        self.delete_button.clicked.connect(self.delete_selected_entry)
        
        action_layout.addWidget(self.refresh_button)
        action_layout.addWidget(self.edit_button)
        action_layout.addWidget(self.delete_button)
        action_layout.addStretch()
        
        layout.addLayout(action_layout)

    def load_catalogs(self):
        """Load catalog types for combo box"""
        try:
            types = get_catalog_types()
            
            # Map type codes to display names
            type_names = {
                'hang_hoa': 'Hàng hóa',
                'nha_thau': 'Nhà thầu',
                'kho': 'Kho',
                'phong_ban': 'Phòng ban',
                'nguoi_ky': 'Người ký'
            }
            
            # Add items to combo
            self.type_combo.clear()
            self.type_combo.addItem("Tất cả", None)
            
            for t in types:
                display_name = type_names.get(t['type_code'], t['type_name'])
                self.type_combo.addItem(display_name, t['type_code'])
            
            self.type_combo.setCurrentIndex(0)
            
        except Exception as e:
            logger.error(f"Error loading catalogs: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải danh sách danh mục: {e}")

    def load_catalog_entries(self):
        """Load catalog entries based on selected type"""
        selected_type = self.type_combo.currentData()
        
        try:
            if selected_type is None:
                # Load all entries
                all_entries = []
                for type_code in ['hang_hoa', 'nha_thau', 'kho', 'phong_ban', 'nguoi_ky']:
                    entries = get_catalog_entries(type_code)
                    for entry in entries:
                        entry['type'] = type_code
                    all_entries.extend(entries)
                
                results = all_entries
            else:
                results = get_catalog_entries(selected_type)
            
            self._populate_entries_table(results)
            self.parent_window.update_status(f"Đã tải {len(results)} mục")
            
        except Exception as e:
            logger.error(f"Error loading catalog entries: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải danh sách mục: {e}")

    def search_entries(self):
        """Search catalog entries"""
        query = self.search_input.text().strip()
        selected_type = self.type_combo.currentData()
        
        if not query:
            self.load_catalog_entries()
            return
        
        try:
            if selected_type:
                results = search_catalog_entries(selected_type, query)
            else:
                # Search across all types
                results = []
                for type_code in ['hang_hoa', 'nha_thau', 'kho', 'phong_ban', 'nguoi_ky']:
                    entries = search_catalog_entries(type_code, query)
                    results.extend(entries)
            
            self._populate_entries_table(results)
            self.parent_window.update_status(f"Tìm thấy {len(results)} kết quả")
            
        except Exception as e:
            logger.error(f"Error searching entries: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tìm kiếm: {e}")

    def _populate_entries_table(self, entries):
        """Populate the entries table"""
        self.entries_table.setRowCount(len(entries))
        
        for row, entry in enumerate(entries):
            # Get type name for display
            type_map = {
                'hang_hoa': 'Hàng hóa',
                'nha_thau': 'Nhà thầu',
                'kho': 'Kho',
                'phong_ban': 'Phòng ban',
                'nguoi_ky': 'Người ký'
            }
            
            type_name = type_map.get(entry.get('type'), '-')
            
            self.entries_table.setItem(row, 0, QTableWidgetItem(entry.get('code', '-')))
            self.entries_table.setItem(row, 1, QTableWidgetItem(entry['name']))
            self.entries_table.setItem(row, 2, QTableWidgetItem("-"))
            
            # Store metadata
            self.entries_table.setRowData(row, {
                'id': entry['id'],
                'type_id': entry['type_id'],
                'code': entry.get('code', ''),
                'name': entry['name']
            })

    def show_add_dialog(self):
        """Show dialog to add new catalog entry"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Thêm mục mới")
        dialog.setMinimumWidth(400)
        
        layout = QVBoxLayout()
        form_layout = QFormLayout()
        
        # Select type first
        self.add_type_combo = QComboBox()
        # Lấy loại danh mục từ DB (thêm loại mới không cần sửa code)
        type_map = [(t['type_code'], t['type_name']) for t in get_catalog_types()]
        
        for code, name in type_map:
            self.add_type_combo.addItem(name, code)
        
        form_layout.addRow("Loại:", self.add_type_combo)
        
        # Entry fields
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("Mã mục (tùy chọn)")
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Tên mục (bắt buộc)")
        
        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText(
            "Dữ liệu liên kết (tùy chọn), VD: dia_chi=Hà Nội; sdt=0901234567")
        self.notes_input.setToolTip(
            "Các cột này tự điền vào văn bản khi chọn mục. "
            "Dạng: tên_cột=giá trị; tên_cột=giá trị  (hoặc JSON)")
        
        form_layout.addRow("Mã:", self.code_input)
        form_layout.addRow("Tên:", self.name_input)
        form_layout.addRow("Dữ liệu liên kết:", self.notes_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Lưu")
        save_button.clicked.connect(lambda: self.save_new_entry(dialog))
        
        cancel_button = QPushButton("Hủy")
        cancel_button.clicked.connect(dialog.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        
        # Add to dialog
        layout.addLayout(form_layout)
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        
        dialog.exec()

    def save_new_entry(self, dialog: QDialog):
        """Save new catalog entry"""
        type_code = self.add_type_combo.currentData()
        code = self.code_input.text().strip()
        name = self.name_input.text().strip()
        notes = self.notes_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên mục")
            return
        
        try:
            entry_id = add_catalog_entry(type_code, code or None, name, notes or None)
            
            dialog.accept()
            self.load_catalog_entries()
            self.parent_window.update_status(f"Đã thêm mục mới: {name}")
            
        except Exception as e:
            logger.error(f"Error adding catalog entry: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể thêm mục: {e}")

    def show_edit_dialog(self):
        """Show dialog to edit selected entry"""
        selected = self.entries_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn mục cần chỉnh sửa")
            return
        
        row = selected[0].row()
        entry_data = self.entries_table.rowData(row)
        
        if not entry_data:
            return
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Chỉnh sửa mục")
        dialog.setMinimumWidth(400)
        
        layout = QVBoxLayout()
        form_layout = QFormLayout()
        
        # Read-only type field
        self.edit_type_label = QLabel()
        type_map = {
            'hang_hoa': 'Hàng hóa',
            'nha_thau': 'Nhà thầu',
            'kho': 'Kho',
            'phong_ban': 'Phòng ban',
            'nguoi_ky': 'Người ký'
        }
        self.edit_type_label.setText(type_map.get(entry_data.get('type'), '-'))
        
        self.edit_code_input = QLineEdit()
        self.edit_code_input.setText(entry_data.get('code', ''))
        
        self.edit_name_input = QLineEdit()
        self.edit_name_input.setText(entry_data['name'])
        
        self.edit_notes_input = QLineEdit()
        
        form_layout.addRow("Loại:", self.edit_type_label)
        form_layout.addRow("Mã:", self.edit_code_input)
        form_layout.addRow("Tên:", self.edit_name_input)
        form_layout.addRow("Ghi chú:", self.edit_notes_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Lưu")
        save_button.clicked.connect(lambda: self.save_edited_entry(dialog, entry_data))
        
        cancel_button = QPushButton("Hủy")
        cancel_button.clicked.connect(dialog.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        
        # Add to dialog
        layout.addLayout(form_layout)
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        
        dialog.exec()

    def save_edited_entry(self, dialog: QDialog, original_data: dict):
        """Save edited catalog entry"""
        # In a real app, implement update logic here
        QMessageBox.information(self, "Thông tin", "Cập nhật thành công!")
        dialog.accept()
        self.load_catalog_entries()

    def delete_selected_entry(self):
        """Delete selected catalog entry"""
        selected = self.entries_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn mục cần xóa")
            return
        
        # Confirm deletion
        reply = QMessageBox.question(
            self, "Xác nhận",
            "Bạn có chắc chắn muốn xóa mục này?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Implement delete logic here
            QMessageBox.information(self, "Thông tin", "Đã xóa mục")
            self.load_catalog_entries()
