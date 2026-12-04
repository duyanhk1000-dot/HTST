# -*- coding: utf-8 -*-
"""
Template Panel - Quản lý kho mẫu văn bản
"""
import logging
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox,
    QMessageBox, QFileDialog, QDialog,
    QFormLayout, QTextEdit, QCheckBox,
    QGroupBox, QListWidget, QListWidgetItem,
    QAbstractItemView, QMenu
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon

from db import (
    add_template, get_templates, update_template,
    get_template, update_template_field_schema, get_latest_template_version
)
from templates import scan_template_variables, generate_field_schema
from config import TEMPLATES_DIR, CONFIG

logger = logging.getLogger('htst.ui.template')


class TemplatePanel(QWidget):
    """Panel quản lý kho mẫu văn bản"""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self._template_ids = {}  # Store IDs by row
        self.init_ui()
        self.load_data()
        
        logger.info("TemplatePanel initialized")

    def init_ui(self):
        """Initialize the UI components"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        self.setLayout(layout)
        
        # Title
        title_label = QLabel("Kho mẫu văn bản")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm mẫu...")
        self.search_input.setFixedHeight(36)
        self.search_input.textChanged.connect(self.search_templates)
        
        search_button = QPushButton("🔍")
        search_button.setFixedSize(36, 36)
        search_button.clicked.connect(self.search_templates)
        
        self.category_combo = QComboBox()
        self.category_combo.addItems(["Tất cả", "Gói thầu", "Kho vận", "Hành chính", "Khác"])
        self.category_combo.currentIndexChanged.connect(self.load_data)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_button)
        search_layout.addWidget(QLabel("Nhóm:"))
        search_layout.addWidget(self.category_combo)
        layout.addLayout(search_layout)
        
        # Action buttons
        action_layout = QHBoxLayout()
        self.upload_button = QPushButton("Nạp mẫu mới")
        self.upload_button.setIcon(QIcon(":/icons/upload.png"))
        self.upload_button.clicked.connect(self.show_upload_dialog)
        
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.setIcon(QIcon(":/icons/refresh.png"))
        self.refresh_button.clicked.connect(self.load_data)
        
        action_layout.addWidget(self.upload_button)
        action_layout.addWidget(self.refresh_button)
        action_layout.addStretch()
        layout.addLayout(action_layout)
        
        # Template table
        self.template_table = QTableWidget()
        self.template_table.setColumnCount(5)
        self.template_table.setHorizontalHeaderLabels([
            "Tên mẫu", "Nhóm", "Số biến", "Trạng thái", "Thao tác"
        ])
        self.template_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.template_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.template_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.template_table.doubleClicked.connect(self.show_template_details)
        self.template_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.template_table.customContextMenuRequested.connect(self.show_context_menu)
        
        layout.addWidget(self.template_table)

    def load_data(self):
        """Load template data into the table"""
        category = self.category_combo.currentText()
        if category == "Tất cả":
            category = None
        
        try:
            templates = get_templates(category=category)
            self._populate_table(templates)
            self.parent_window.update_status(f"Đã tải {len(templates)} mẫu")
        except Exception as e:
            logger.error(f"Error loading templates: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải danh sách mẫu: {e}")

    def search_templates(self):
        """Search templates based on input"""
        query = self.search_input.text().strip()
        if not query:
            self.load_data()
            return
        
        # In a real app, implement proper search
        self.load_data()

    def _populate_table(self, templates):
        """Populate the table with template data"""
        self.template_table.setRowCount(len(templates))
        
        for row, template in enumerate(templates):
            self.template_table.setItem(row, 0, QTableWidgetItem(template['name']))
            self.template_table.setItem(row, 1, QTableWidgetItem(template['category'] or "-"))
            
            # Count variables
            var_count = 0
            if template['field_schema']:
                try:
                    import json
                    schema = json.loads(template['field_schema'])
                    var_count = len(schema.get('fields', []))
                except:
                    pass
            
            self.template_table.setItem(row, 2, QTableWidgetItem(str(var_count)))
            
            status = "Đang sử dụng" if template['is_active'] else "Đã vô hiệu hóa"
            self.template_table.setItem(row, 3, QTableWidgetItem(status))
            
            # Add edit button in 5th column
            edit_btn = QPushButton("✏️ Sửa")
            edit_btn.clicked.connect(lambda checked, r=row: self.show_edit_template_dialog(r))
            self.template_table.setCellWidget(row, 4, edit_btn)
            
            # Store template ID in row data
            self.template_table.setRowHidden(row, False)
            self._template_ids[row] = template['id']

    def show_upload_dialog(self):
        """Show dialog to upload new template"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Chọn file Word", str(Path.home()), "Word Files (*.docx *.doc)"
        )
        
        if not file_path:
            return
        
        # Check file size
        file_size = Path(file_path).stat().st_size
        max_size = CONFIG['max_template_size_mb'] * 1024 * 1024
        if file_size > max_size:
            QMessageBox.warning(self, "Lỗi", f"File quá lớn (tối đa {CONFIG['max_template_size_mb']}MB)")
            return
        
        # Scan variables
        try:
            variables, errors = scan_template_variables(file_path)
            if errors > 0:
                QMessageBox.warning(self, "Cảnh báo", f"Phát hiện {errors} lỗi khi quét file")
            
            self.show_variable_config_dialog(file_path, variables)
        except Exception as e:
            logger.error(f"Error scanning template: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể quét file: {e}")

    def show_variable_config_dialog(self, file_path: str, variables: list):
        """Show dialog to configure template variables"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Cấu hình biến trong mẫu")
        dialog.setMinimumSize(700, 600)
        
        layout = QVBoxLayout()
        
        # File info
        file_info = QLabel(f"📄 File: {Path(file_path).name}")
        file_info.setStyleSheet("""
            font-size: 14px; 
            font-weight: bold; 
            color: #1e40af;
            padding: 10px;
            background-color: #f0f9ff;
            border-radius: 4px;
        """)
        layout.addWidget(file_info)
        
        # Variable list with detailed info
        var_group = QGroupBox("Danh sách biến phát hiện được")
        var_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        var_layout = QVBoxLayout()
        
        # Create table to show variables
        self.var_table = QTableWidget()
        self.var_table.setColumnCount(5)
        self.var_table.setHorizontalHeaderLabels([
            "Tên biến", "Nhãn hiển thị", "Kiểu dữ liệu", "Bắt buộc", "Giá trị mặc định"
        ])
        self.var_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.var_table.setEditTriggers(QAbstractItemView.DoubleClicked)
        self.var_table.setSelectionBehavior(QTableWidget.SelectRows)
        
        # Populate table with variables
        for i, var in enumerate(variables):
            row = i
            self.var_table.insertRow(row)
            
            # Set data for each column
            key_item = QTableWidgetItem(var['key'])
            key_item.setFlags(key_item.flags() & ~Qt.ItemIsEditable)
            self.var_table.setItem(row, 0, key_item)
            
            label_item = QTableWidgetItem(var.get('label', ''))
            label_item.setFlags(label_item.flags() | Qt.ItemIsEditable)
            self.var_table.setItem(row, 1, label_item)
            
            type_item = QTableWidgetItem(var.get('type', 'TEXT'))
            type_item.setFlags(type_item.flags() | Qt.ItemIsEditable)
            type_combo = QComboBox()
            type_combo.addItems(["TEXT", "NUMBER", "CURRENCY", "DATE"])
            current_type = var.get('type', 'TEXT')
            # Kiểm tra xem kiểu có tồn tại trong danh sách không
            type_index = type_combo.findText(current_type)
            if type_index >= 0:
                type_combo.setCurrentIndex(type_index)
            self.var_table.setCellWidget(row, 2, type_combo)
            
            required_check = QCheckBox("Bắt buộc")
            required_check.setChecked(var.get('required', False))
            self.var_table.setCellWidget(row, 3, required_check)
            
            default_item = QTableWidgetItem(var.get('default_value', ''))
            default_item.setFlags(default_item.flags() | Qt.ItemIsEditable)
            self.var_table.setItem(row, 4, default_item)
        
        var_layout.addWidget(self.var_table)
        var_group.setLayout(var_layout)
        layout.addWidget(var_group)
        
        # Info label
        info_label = QLabel("💡 Nhấp đúp vào các ô để chỉnh sửa. Hệ thống đã tự động phát hiện các biến dạng {{tên_biến}}")
        info_label.setStyleSheet("color: #64748b; font-size: 12px; padding: 5px;")
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("✓ Lưu mẫu")
        save_button.setStyleSheet("""
            QPushButton {
                background-color: #10b981;
                color: white;
                font-weight: bold;
                padding: 8px 20px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #059669;
            }
        """)
        save_button.clicked.connect(lambda: self.save_template(file_path, dialog))
        
        cancel_button = QPushButton("✕ Hủy")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #ef4444;
                color: white;
                font-weight: bold;
                padding: 8px 20px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #dc2626;
            }
        """)
        cancel_button.clicked.connect(dialog.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        
        # Dialog executed and returns result
        result = dialog.exec()
        return result == QDialog.Accepted

    def save_template(self, file_path: str, dialog: QDialog):
        """Save the template with configured variables from table"""
        # Read variables from table
        variables = []
        for row in range(self.var_table.rowCount()):
            key_item = self.var_table.item(row, 0)
            label_item = self.var_table.item(row, 1)
            type_widget = self.var_table.cellWidget(row, 2)
            required_widget = self.var_table.cellWidget(row, 3)
            default_item = self.var_table.item(row, 4)
            
            if key_item:
                var = {
                    'key': key_item.text(),
                    'label': label_item.text() if label_item else '',
                    'type': type_widget.currentText() if type_widget else 'TEXT',
                    'required': required_widget.isChecked() if required_widget else False,
                    'default_value': default_item.text() if default_item else ''
                }
                variables.append(var)
        
        if not variables:
            QMessageBox.warning(self, "Cảnh báo", "Không có biến nào được cấu hình!")
            return
        
        # Generate field schema
        field_schema = generate_field_schema(variables)
        
        # Copy file to templates directory
        dest_path = TEMPLATES_DIR / Path(file_path).name
        try:
            import shutil
            shutil.copy2(file_path, dest_path)
        except Exception as e:
            logger.error(f"Error copying template file: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể sao chép file: {e}")
            return
        
        # Save to database
        try:
            template_id = add_template(
                name=Path(file_path).stem,
                category=self.category_combo.currentText(),
                file_path=str(dest_path.relative_to(TEMPLATES_DIR)),
                field_schema=field_schema
            )
            
            dialog.accept()
            self.load_data()
            self.parent_window.update_status(f"Đã lưu mẫu mới: {Path(file_path).name}")
        except Exception as e:
            logger.error(f"Error saving template: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể lưu mẫu: {e}")

    def show_template_details(self, index=None):
        """Show details of selected template"""
        # If called from doubleClicked, extract row from QModelIndex
        if hasattr(index, 'row'):
            row = index.row()
        else:
            selected = self.template_table.selectedItems()
            if not selected:
                return
            row = selected[0].row()
        
        template_id = self._template_ids.get(row)
        
        if not template_id:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy mẫu")
            return
        
        try:
            template = get_template(template_id)
            if not template:
                QMessageBox.warning(self, "Lỗi", "Không tìm thấy mẫu")
                return
            
            # In a real app, show detailed view
            QMessageBox.information(self, "Thông tin", f"Mẫu: {template['name']}\nNhóm: {template['category']}\nFile: {template['file_path']}")
        except Exception as e:
            logger.error(f"Error loading template details: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải thông tin mẫu: {e}")
    
    def show_context_menu(self, pos):
        """Show context menu when right-clicking on a template row"""
        row = self.template_table.rowAt(pos.y())
        if row < 0:
            return
        
        template_id = self._template_ids.get(row)
        if not template_id:
            return
        
        menu = QMenu(self)
        edit_action = menu.addAction("✏️ Sửa mẫu")
        edit_action.triggered.connect(lambda: self.show_edit_template_dialog(row))
        menu.exec_(self.template_table.viewport().mapToGlobal(pos))
    
    def show_edit_template_dialog(self, row: int):
        """Show dialog to edit existing template's variables"""
        template_id = self._template_ids.get(row)
        if not template_id:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy mẫu")
            return
        
        try:
            template = get_template(template_id)
            if not template:
                QMessageBox.warning(self, "Lỗi", "Không tìm thấy mẫu")
                return
            
            # Parse current field schema
            current_variables = []
            if template['field_schema']:
                try:
                    import json
                    schema = json.loads(template['field_schema'])
                    current_variables = schema.get('fields', [])
                except:
                    pass
            
            # Create dialog
            dialog = QDialog(self)
            dialog.setWindowTitle(f"Chỉnh sửa mẫu: {template['name']}")
            dialog.setMinimumSize(700, 600)
            
            layout = QVBoxLayout()
            
            # File info
            file_info = QLabel(f"📄 File: {template['name']}")
            file_info.setStyleSheet("""
                font-size: 14px; 
                font-weight: bold; 
                color: #1e40af;
                padding: 10px;
                background-color: #f0f9ff;
                border-radius: 4px;
            """)
            layout.addWidget(file_info)
            
            # Variable list
            var_group = QGroupBox("Danh sách biến phát hiện được")
            var_group.setStyleSheet("""
                QGroupBox {
                    font-weight: bold;
                    border: 1px solid #cbd5e1;
                    border-radius: 4px;
                    margin-top: 10px;
                    padding-top: 10px;
                }
            """)
            var_layout = QVBoxLayout()
            
            # Create table to show variables
            var_table = QTableWidget()
            var_table.setColumnCount(5)
            var_table.setHorizontalHeaderLabels([
                "Tên biến", "Nhãn hiển thị", "Kiểu dữ liệu", "Bắt buộc", "Giá trị mặc định"
            ])
            var_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            var_table.setEditTriggers(QAbstractItemView.DoubleClicked)
            var_table.setSelectionBehavior(QTableWidget.SelectRows)
            
            # Populate table with current variables
            for i, var in enumerate(current_variables):
                var_table.insertRow(i)
                
                key_item = QTableWidgetItem(var.get('key', ''))
                key_item.setFlags(key_item.flags() & ~Qt.ItemIsEditable)
                var_table.setItem(i, 0, key_item)
                
                label_item = QTableWidgetItem(var.get('label', ''))
                label_item.setFlags(label_item.flags() | Qt.ItemIsEditable)
                var_table.setItem(i, 1, label_item)
                
                type_combo = QComboBox()
                type_combo.addItems(["TEXT", "NUMBER", "CURRENCY", "DATE"])
                current_type = var.get('type', 'TEXT')
                type_index = type_combo.findText(current_type)
                if type_index >= 0:
                    type_combo.setCurrentIndex(type_index)
                var_table.setCellWidget(i, 2, type_combo)
                
                required_check = QCheckBox("Bắt buộc")
                required_check.setChecked(var.get('required', False))
                var_table.setCellWidget(i, 3, required_check)
                
                default_item = QTableWidgetItem(var.get('default_value', '') or '')
                default_item.setFlags(default_item.flags() | Qt.ItemIsEditable)
                var_table.setItem(i, 4, default_item)
            
            var_layout.addWidget(var_table)
            var_group.setLayout(var_layout)
            layout.addWidget(var_group)
            
            # Info label
            info_label = QLabel("💡 Nhấp đúp vào các ô để chỉnh sửa. Có thể thêm/bớt biến bằng cách thay đổi danh sách.")
            info_label.setStyleSheet("color: #64748b; font-size: 12px; padding: 5px;")
            info_label.setWordWrap(True)
            layout.addWidget(info_label)
            
            # Buttons
            button_layout = QHBoxLayout()
            save_button = QPushButton("✓ Lưu thay đổi")
            save_button.setStyleSheet("""
                QPushButton {
                    background-color: #10b981;
                    color: white;
                    font-weight: bold;
                    padding: 8px 20px;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #059669;
                }
            """)
            save_button.clicked.connect(lambda: self.save_template_edits(template_id, var_table, dialog))
            
            cancel_button = QPushButton("✕ Hủy")
            cancel_button.setStyleSheet("""
                QPushButton {
                    background-color: #ef4444;
                    color: white;
                    font-weight: bold;
                    padding: 8px 20px;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #dc2626;
                }
            """)
            cancel_button.clicked.connect(dialog.reject)
            
            button_layout.addStretch()
            button_layout.addWidget(save_button)
            button_layout.addWidget(cancel_button)
            
            layout.addLayout(button_layout)
            dialog.setLayout(layout)
            
            # Dialog executed and returns result
            result = dialog.exec()
            if result == QDialog.Accepted:
                self.load_data()
                self.parent_window.update_status(f"Đã cập nhật mẫu: {template['name']}")
                
        except Exception as e:
            logger.error(f"Error loading template for editing: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể mở dialog sửa mẫu: {e}")
    
    def save_template_edits(self, template_id: int, var_table: QTableWidget, dialog: QDialog):
        """Save edited template variables"""
        # Read variables from table
        variables = []
        for row in range(var_table.rowCount()):
            key_item = var_table.item(row, 0)
            label_item = var_table.item(row, 1)
            type_widget = var_table.cellWidget(row, 2)
            required_widget = var_table.cellWidget(row, 3)
            default_item = var_table.item(row, 4)
            
            if key_item and key_item.text():
                var = {
                    'key': key_item.text(),
                    'label': label_item.text() if label_item else '',
                    'type': type_widget.currentText() if type_widget else 'TEXT',
                    'required': required_widget.isChecked() if required_widget else False,
                    'default_value': default_item.text() if default_item else None
                }
                variables.append(var)
        
        if not variables:
            QMessageBox.warning(self, "Cảnh báo", "Không có biến nào được cấu hình!")
            return
        
        # Generate field schema
        field_schema = generate_field_schema(variables)
        
        # Save to database
        try:
            new_version_id = update_template_field_schema(template_id, field_schema)
            
            dialog.accept()
            self.parent_window.update_status(f"Đã lưu thay đổi cho mẫu (version {new_version_id})")
        except Exception as e:
            logger.error(f"Error saving template edits: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể lưu thay đổi: {e}")
