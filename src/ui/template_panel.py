# -*- coding: utf-8 -*-
"""
Template Panel v4.0 - Quản lý mẫu văn bản
SRS v4.0: Upload, scan, configure fields (Source Value/Output Text), versioning
"""
import logging
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox,
    QMessageBox, QFileDialog, QDialog,
    QAbstractItemView, QMenu
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon

from templates import (
    upload_template, get_all_templates, get_template,
    get_template_fields, get_template_field_defaults,
    update_template_field_config, delete_template,
    create_template_version, get_template_versions,
    TEMPLATES_DIR
)
from ui.template_config_dialog import TemplateConfigDialog
from config import CONFIG

logger = logging.getLogger('htst.ui.template')


class TemplatePanel(QWidget):
    """Panel quản lý kho mẫu văn bản v4.0"""
    
    template_saved = Signal(int)  # template_id
    
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self._template_ids = {}  # Store IDs by row
        self.init_ui()
        self.load_data()
        
        logger.info("TemplatePanel initialized v4.0")
    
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
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_button)
        search_layout.addStretch()
        layout.addLayout(search_layout)
        
        # Action buttons
        action_layout = QHBoxLayout()
        self.upload_button = QPushButton("Nạp mẫu mới")
        self.upload_button.clicked.connect(self.show_upload_dialog)
        
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.clicked.connect(self.load_data)
        
        action_layout.addWidget(self.upload_button)
        action_layout.addWidget(self.refresh_button)
        action_layout.addStretch()
        layout.addLayout(action_layout)
        
        # Template table
        self.template_table = QTableWidget()
        self.template_table.setColumnCount(6)
        self.template_table.setHorizontalHeaderLabels([
            "Tên mẫu", "Phiên bản", "Số trường", "Trạng thái", "Thao tác", "ID"
        ])
        self.template_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.template_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.template_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.template_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.template_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.template_table.setColumnWidth(1, 80)
        self.template_table.setColumnWidth(2, 80)
        self.template_table.setColumnWidth(3, 120)
        self.template_table.setColumnWidth(4, 160)
        self.template_table.setColumnHidden(5, True)  # Hide ID
        self.template_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.template_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.template_table.doubleClicked.connect(self.show_template_details)
        self.template_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.template_table.customContextMenuRequested.connect(self.show_context_menu)
        
        layout.addWidget(self.template_table)
    
    def load_data(self):
        """Load template data into the table"""
        try:
            templates = get_all_templates()
            self._populate_table(templates)
            self.parent_window.update_status(f"Đã tải {len(templates)} mẫu")
        except Exception as e:
            logger.error(f"Error loading templates: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải danh sách mẫu: {e}")
    
    def search_templates(self):
        """Search templates based on input"""
        query = self.search_input.text().strip().lower()
        if not query:
            self.load_data()
            return
        
        try:
            all_templates = get_all_templates()
            filtered = [t for t in all_templates if query in t['name'].lower()]
            self._populate_table(filtered)
        except Exception as e:
            logger.error(f"Error searching templates: {e}")
    
    def _populate_table(self, templates):
        """Populate the table with template data"""
        self.template_table.setRowCount(len(templates))
        self._template_ids.clear()
        
        for row, template in enumerate(templates):
            self.template_table.setItem(row, 0, QTableWidgetItem(template['name']))
            self.template_table.setItem(row, 1, QTableWidgetItem(f"v{template['version']}"))
            self.template_table.setItem(row, 2, QTableWidgetItem(str(template['fields_count'])))
            
            status = "Đang sử dụng"  # All active for now
            self.template_table.setItem(row, 3, QTableWidgetItem(status))
            
            # Actions widget
            actions_widget = QWidget()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(4, 2, 4, 2)
            actions_layout.setSpacing(4)
            
            btn_config = QPushButton("Cấu hình")
            btn_config.setFixedWidth(80)
            btn_config.clicked.connect(lambda _, r=row: self._on_config_template(r))
            actions_layout.addWidget(btn_config)
            
            btn_version = QPushButton("Phiên bản")
            btn_version.setFixedWidth(80)
            btn_version.clicked.connect(lambda _, r=row: self._on_versions(r))
            actions_layout.addWidget(btn_version)
            
            btn_delete = QPushButton("Xóa")
            btn_delete.setFixedWidth(60)
            btn_delete.setStyleSheet("color: #e74c3c;")
            btn_delete.clicked.connect(lambda _, r=row: self._on_delete_template(r))
            actions_layout.addWidget(btn_delete)
            
            self.template_table.setCellWidget(row, 4, actions_widget)
            
            # Store template ID
            id_item = QTableWidgetItem(str(template['id']))
            self.template_table.setItem(row, 5, id_item)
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
        
        # Ask for template name
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "Tên mẫu", "Nhập tên cho mẫu mới:", text=Path(file_path).stem)
        if not ok or not name.strip():
            return
        
        try:
            # Upload and scan
            self.parent_window.update_status("Đang quét mẫu...")
            result = upload_template(file_path, name.strip())
            
            QMessageBox.information(
                self, "Thành công",
                f"Đã nạp mẫu: {result['name']}\n"
                f"Phát hiện {len(result['fields'])} trường"
            )
            
            self.load_data()
            self.template_saved.emit(result['id'])
            self.parent_window.update_status(f"Đã lưu mẫu mới: {result['name']}")
            
        except Exception as e:
            logger.error(f"Error uploading template: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể nạp mẫu: {e}")
    
    def _on_config_template(self, row: int):
        """Open template configuration dialog"""
        template_id = self._template_ids.get(row)
        if not template_id:
            return
        
        template = get_template(template_id)
        if not template:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy mẫu")
            return
        
        fields = get_template_fields(template_id)
        defaults = get_template_field_defaults(template_id)
        
        configs = TemplateConfigDialog.show_dialog(
            template_id, template['name'], fields, defaults, self
        )
        
        if configs:
            try:
                update_template_field_config(template_id, configs)
                QMessageBox.information(self, "Thành công", "Đã cập nhật cấu hình trường")
                self.load_data()
                self.template_saved.emit(template_id)
            except Exception as e:
                logger.error(f"Error saving config: {e}")
                QMessageBox.critical(self, "Lỗi", f"Không thể lưu cấu hình: {e}")
    
    def _on_versions(self, row: int):
        """Show template versions dialog"""
        template_id = self._template_ids.get(row)
        if not template_id:
            return
        
        template = get_template(template_id)
        if not template:
            return
        
        versions = get_template_versions(template_id)
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Lịch sử phiên bản: {template['name']}")
        dialog.resize(600, 400)
        
        layout = QVBoxLayout(dialog)
        
        from PySide6.QtWidgets import QTableWidget as QTableWidget2
        table = QTableWidget2()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["Phiên bản", "Ngày tạo", "Ghi chú", "Thao tác"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        table.setColumnWidth(0, 80)
        table.setColumnWidth(1, 160)
        table.setColumnWidth(3, 100)
        
        table.setRowCount(len(versions))
        for row, v in enumerate(versions):
            table.setItem(row, 0, QTableWidgetItem(f"v{v['version']}"))
            created = v['created_at']
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
                created = dt.strftime('%d/%m/%Y %H:%M')
            except:
                pass
            table.setItem(row, 1, QTableWidgetItem(created))
            table.setItem(row, 2, QTableWidgetItem(v['change_log'] or ''))
            
            btn_restore = QPushButton("Khôi phục")
            btn_restore.setFixedWidth(80)
            btn_restore.setEnabled(False)  # TODO: implement restore
            table.setCellWidget(row, 3, btn_restore)
        
        layout.addWidget(table)
        
        btn_close = QPushButton("Đóng")
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)
        
        dialog.exec()
    
    def _on_delete_template(self, row: int):
        """Delete template"""
        template_id = self._template_ids.get(row)
        if not template_id:
            return
        
        template = get_template(template_id)
        if not template:
            return
        
        reply = QMessageBox.question(
            self, "Xóa mẫu",
            f"Xóa mẫu '{template['name']}' và tất cả dữ liệu liên quan?\nHành động này không thể hoàn tác.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                delete_template(template_id)
                self.load_data()
                self.template_saved.emit(-1)  # Signal refresh
                self.parent_window.update_status(f"Đã xóa mẫu: {template['name']}")
            except Exception as e:
                logger.error(f"Error deleting template: {e}")
                QMessageBox.critical(self, "Lỗi", f"Không thể xóa: {e}")
    
    def show_template_details(self, index):
        """Show details of selected template (double-click)"""
        if hasattr(index, 'row'):
            row = index.row()
        else:
            selected = self.template_table.selectedItems()
            if not selected:
                return
            row = selected[0].row()
        
        template_id = self._template_ids.get(row)
        if not template_id:
            return
        
        self._on_config_template(row)
    
    def show_context_menu(self, pos):
        """Show context menu when right-clicking on a template row"""
        row = self.template_table.rowAt(pos.y())
        if row < 0:
            return
        
        template_id = self._template_ids.get(row)
        if not template_id:
            return
        
        menu = QMenu(self)
        act_config = menu.addAction("⚙️ Cấu hình trường")
        act_config.triggered.connect(lambda: self._on_config_template(row))
        
        act_version = menu.addAction("📜 Xem phiên bản")
        act_version.triggered.connect(lambda: self._on_versions(row))
        
        menu.addSeparator()
        
        act_delete = menu.addAction("🗑️ Xóa")
        act_delete.triggered.connect(lambda: self._on_delete_template(row))
        
        menu.exec(self.template_table.viewport().mapToGlobal(pos))
    
    def new_template(self):
        """Called from main window to trigger new template creation"""
        self.show_upload_dialog()
    
    def load_template(self, template_id: int):
        """Load and show template config"""
        # Find row with this template_id
        for row, tid in self._template_ids.items():
            if tid == template_id:
                self._on_config_template(row)
                break
    
    def refresh(self):
        """Refresh template list"""
        self.load_data()


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    panel = TemplatePanel(None)
    panel.resize(900, 600)
    panel.show()
    sys.exit(app.exec())