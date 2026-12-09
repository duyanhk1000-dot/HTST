#!/usr/bin/env python3
"""
document_panel.py - Draft list panel (Create Document tab)
SRS v4.0 §11.3: Draft list with search/filter, new/clone buttons
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QHeaderView, QAbstractItemView, QLineEdit,
    QComboBox, QMessageBox, QMenu, QInputDialog, QDialog
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QAction, QCursor
from typing import List, Dict, Optional, Callable
from datetime import datetime

from documents import get_document_manager, DocumentManager


class DocumentPanel(QWidget):
    """Panel for managing document drafts: list, search, new, clone, open editor."""
    
    open_editor_requested = Signal(int, int)  # draft_id, template_id
    template_selected = Signal(int)  # template_id
    
    def __init__(self, document_manager: DocumentManager = None, parent=None):
        super().__init__(parent)
        self.document_manager = document_manager or get_document_manager()
        self._current_template_id = None
        self._templates_cache = []
        
        self._setup_ui()
        self._load_templates()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        
        # Toolbar - Template selector
        toolbar1 = QHBoxLayout()
        toolbar1.addWidget(QLabel("Mẫu:"))
        
        self.template_combo = QComboBox()
        self.template_combo.setMinimumWidth(300)
        self.template_combo.currentIndexChanged.connect(self._on_template_changed)
        toolbar1.addWidget(self.template_combo)
        
        self.btn_new_template = QPushButton("Tạo mẫu mới")
        self.btn_new_template.clicked.connect(self._on_new_template)
        toolbar1.addWidget(self.btn_new_template)
        
        toolbar1.addStretch()
        layout.addLayout(toolbar1)
        
        # Toolbar - Search & Actions
        toolbar2 = QHBoxLayout()
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Tìm kiếm bản nháp...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._on_search)
        toolbar2.addWidget(self.search_edit)
        
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Tất cả", "Đang soạn", "Hoàn thành", "Lưu trữ"])
        self.status_filter.currentTextChanged.connect(self._on_filter_changed)
        toolbar2.addWidget(self.status_filter)
        
        toolbar2.addStretch()
        
        self.btn_new_draft = QPushButton("Tạo bản nháp mới")
        self.btn_new_draft.setStyleSheet("background-color: #3498db; color: white; font-weight: bold; padding: 6px 16px;")
        self.btn_new_draft.clicked.connect(self._on_new_draft)
        toolbar2.addWidget(self.btn_new_draft)
        
        layout.addLayout(toolbar2)
        
        # Drafts table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Tên bản nháp", "Trạng thái", "Cập nhật lần cuối", "Thao tác", "ID"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 100)
        self.table.setColumnWidth(2, 160)
        self.table.setColumnWidth(3, 120)
        self.table.setColumnHidden(4, True)  # Hide ID column
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.doubleClicked.connect(self._on_double_click)
        layout.addWidget(self.table)
        
        # Status bar
        self.status_label = QLabel("Chọn mẫu để xem bản nháp")
        self.status_label.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(self.status_label)
    
    def _load_templates(self):
        """Load templates from database."""
        try:
            from templates import get_all_templates
            self._templates_cache = get_all_templates()
            keep_id = self._current_template_id  # giữ mẫu đang chọn khi làm mới
            
            # Chặn tín hiệu khi dựng lại combo: tránh gọi _on_template_changed nhiều lần
            self.template_combo.blockSignals(True)
            try:
                self.template_combo.clear()
                self.template_combo.addItem("-- Chọn mẫu --", None)
                for t in self._templates_cache:
                    self.template_combo.addItem(f"{t['name']} (v{t['version']}, {t['fields_count']} fields)", t['id'])
                
                target = 0
                if self._templates_cache:
                    idx = self.template_combo.findData(keep_id) if keep_id else -1
                    target = idx if idx >= 0 else 1  # không có mẫu cũ -> chọn mẫu đầu
                self.template_combo.setCurrentIndex(target)
            finally:
                self.template_combo.blockSignals(False)
            
            if self._templates_cache:
                self._on_template_changed(self.template_combo.currentIndex())
            else:
                self._current_template_id = None
                self.table.setRowCount(0)
                self.status_label.setText("Chưa có mẫu nào. Hãy tạo mẫu mới.")
        except Exception as e:
            self.status_label.setText(f"Lỗi tải mẫu: {e}")
    
    def _on_template_changed(self, index: int):
        template_id = self.template_combo.currentData()
        if template_id:
            self._current_template_id = template_id
            self._load_drafts()
            # KHÔNG phát template_selected ở đây: MainWindow nối tín hiệu đó với việc
            # mở hộp thoại "Cấu hình mẫu" -> gây vòng lặp vô hạn mỗi lần refresh().
        else:
            self._current_template_id = None
            self.table.setRowCount(0)
            self.status_label.setText("Chọn mẫu để xem bản nháp")
    
    def _load_drafts(self):
        """Load drafts for current template."""
        if not self._current_template_id:
            self.table.setRowCount(0)
            return
        
        try:
            drafts = self.document_manager.get_drafts_by_template(self._current_template_id)
            
            # Apply search filter
            search_text = self.search_edit.text().lower()
            status_filter = self.status_filter.currentText()
            
            filtered = []
            for d in drafts:
                if search_text and search_text not in d.name.lower():
                    continue
                if status_filter != "Tất cả":
                    status_map = {"Đang soạn": "draft", "Hoàn thành": "completed", "Lưu trữ": "archived"}
                    if d.status != status_map.get(status_filter, ""):
                        continue
                filtered.append(d)
            
            self.table.setRowCount(len(filtered))
            
            for row, draft in enumerate(filtered):
                # Name
                name_item = QTableWidgetItem(draft.name)
                name_item.setData(Qt.ItemDataRole.UserRole, draft.id)
                self.table.setItem(row, 0, name_item)
                
                # Status
                status_map = {'draft': 'Đang soạn', 'completed': 'Hoàn thành', 'archived': 'Lưu trữ'}
                status_text = status_map.get(draft.status, draft.status)
                status_item = QTableWidgetItem(status_text)
                status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if draft.status == 'draft':
                    status_item.setBackground(Qt.GlobalColor.yellow)
                elif draft.status == 'completed':
                    status_item.setBackground(Qt.GlobalColor.green)
                self.table.setItem(row, 1, status_item)
                
                # Updated
                updated = draft.updated_at
                try:
                    dt = datetime.fromisoformat(updated.replace('Z', '+00:00'))
                    updated_display = dt.strftime('%d/%m/%Y %H:%M')
                except:
                    updated_display = updated
                updated_item = QTableWidgetItem(updated_display)
                updated_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, 2, updated_item)
                
                # Actions
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(4, 2, 4, 2)
                actions_layout.setSpacing(4)
                
                btn_edit = QPushButton("Mở")
                btn_edit.setFixedWidth(50)
                btn_edit.clicked.connect(lambda _, d=draft: self._open_editor(d.id))
                actions_layout.addWidget(btn_edit)
                
                btn_clone = QPushButton("Nhân bản")
                btn_clone.setFixedWidth(70)
                btn_clone.clicked.connect(lambda _, d=draft: self._clone_draft(d.id, d.name))
                actions_layout.addWidget(btn_clone)
                
                self.table.setCellWidget(row, 3, actions_widget)
                
                # Hidden ID
                id_item = QTableWidgetItem(str(draft.id))
                self.table.setItem(row, 4, id_item)
            
            self.status_label.setText(f"{len(filtered)} bản nháp")
            
        except Exception as e:
            self.status_label.setText(f"Lỗi tải bản nháp: {e}")
    
    def _on_search(self):
        self._load_drafts()
    
    def _on_filter_changed(self):
        self._load_drafts()
    
    def _on_new_draft(self):
        if not self._current_template_id:
            QMessageBox.warning(self, "Chưa chọn mẫu", "Vui lòng chọn một mẫu trước.")
            return
        
        name, ok = QInputDialog.getText(self, "Tạo bản nháp mới", "Tên bản nháp:")
        if ok and name.strip():
            try:
                draft_id = self.document_manager.create_draft(self._current_template_id, name.strip())
                self._load_drafts()
                self._open_editor(draft_id)
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể tạo bản nháp: {e}")
    
    def _clone_draft(self, draft_id: int, name: str):
        new_name, ok = QInputDialog.getText(self, "Nhân bản bản nháp", "Tên bản nháp mới:", text=f"{name} (Copy)")
        if ok and new_name.strip():
            try:
                new_id = self.document_manager.clone_draft(draft_id, new_name.strip())
                self._load_drafts()
                self._open_editor(new_id)
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể nhân bản: {e}")
    
    def _open_editor(self, draft_id: int):
        self.open_editor_requested.emit(draft_id, self._current_template_id)
    
    def _on_double_click(self, index):
        draft_id = self.table.item(index.row(), 4).text()
        if draft_id:
            self._open_editor(int(draft_id))
    
    def _show_context_menu(self, pos):
        index = self.table.indexAt(pos)
        if not index.isValid():
            return
        
        row = index.row()
        draft_id = int(self.table.item(row, 4).text())
        draft_name = self.table.item(row, 0).text()
        
        menu = QMenu(self)
        
        act_edit = QAction("Mở soạn thảo", self)
        act_edit.triggered.connect(lambda: self._open_editor(draft_id))
        menu.addAction(act_edit)
        
        act_clone = QAction("Nhân bản", self)
        act_clone.triggered.connect(lambda: self._clone_draft(draft_id, draft_name))
        menu.addAction(act_clone)
        
        menu.addSeparator()
        
        act_rename = QAction("Đổi tên", self)
        act_rename.triggered.connect(lambda: self._rename_draft(draft_id, draft_name))
        menu.addAction(act_rename)
        
        act_delete = QAction("Xóa", self)
        act_delete.triggered.connect(lambda: self._delete_draft(draft_id, draft_name))
        menu.addAction(act_delete)
        
        menu.exec(QCursor.pos())
    
    def _rename_draft(self, draft_id: int, current_name: str):
        new_name, ok = QInputDialog.getText(self, "Đổi tên", "Tên mới:", text=current_name)
        if ok and new_name.strip() and new_name != current_name:
            try:
                self.document_manager.update_draft(draft_id, name=new_name.strip())
                self._load_drafts()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể đổi tên: {e}")
    
    def _delete_draft(self, draft_id: int, name: str):
        reply = QMessageBox.question(
            self, "Xóa bản nháp",
            f"Xóa bản nháp '{name}'?\nHành động này không thể hoàn tác.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.document_manager.delete_draft(draft_id)
                self._load_drafts()
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xóa: {e}")
    
    def _on_new_template(self):
        # Signal to main window to open template panel
        self.template_selected.emit(-1)  # Special signal for new template
    
    def refresh(self):
        """Refresh templates and drafts."""
        self._load_templates()


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    panel = DocumentPanel()
    panel.resize(900, 600)
    panel.show()
    
    sys.exit(app.exec())