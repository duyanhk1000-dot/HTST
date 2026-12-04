# -*- coding: utf-8 -*-
"""
Workflow Panel - Quản lý quy trình công việc
"""
import logging
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox,
    QMessageBox, QDialog, QFormLayout,
    QListWidget, QListWidgetItem, QSpinBox,
    QCheckBox, QGroupBox, QScrollArea
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon

from db import (
    get_workflows, get_workflow_with_steps,
    create_workflow, add_workflow_step,
    reorder_workflow_steps, get_templates
)
from db import update_workflow

logger = logging.getLogger('htst.ui.workflow')


class WorkflowPanel(QWidget):
    """Panel quản lý quy trình công việc"""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.init_ui()
        self.load_workflows()
        
        logger.info("WorkflowPanel initialized")

    def init_ui(self):
        """Initialize the UI components"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        self.setLayout(layout)
        
        # Title
        title_label = QLabel("Quản lý quy trình")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm quy trình...")
        self.search_input.setFixedHeight(36)
        self.search_input.textChanged.connect(self.search_workflows)
        
        search_button = QPushButton("🔍")
        search_button.setFixedSize(36, 36)
        search_button.clicked.connect(self.search_workflows)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_button)
        layout.addLayout(search_layout)
        
        # Action buttons
        action_layout = QHBoxLayout()
        self.new_button = QPushButton("Tạo quy trình mới")
        self.new_button.setIcon(QIcon(":/icons/add.png"))
        self.new_button.clicked.connect(self.show_new_workflow_dialog)
        
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.setIcon(QIcon(":/icons/refresh.png"))
        self.refresh_button.clicked.connect(self.load_workflows)
        
        action_layout.addWidget(self.new_button)
        action_layout.addWidget(self.refresh_button)
        action_layout.addStretch()
        layout.addLayout(action_layout)
        
        # Workflow table
        self.workflow_table = QTableWidget()
        self.workflow_table.setColumnCount(2)
        self.workflow_table.setHorizontalHeaderLabels(["Tên quy trình", "Mô tả"])
        self.workflow_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.workflow_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.workflow_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.workflow_table.doubleClicked.connect(self.show_workflow_details)
        
        layout.addWidget(self.workflow_table)

    def load_workflows(self):
        """Load workflows into the table"""
        try:
            workflows = get_workflows()
            self._populate_workflow_table(workflows)
            self.parent_window.update_status(f"Đã tải {len(workflows)} quy trình")
        except Exception as e:
            logger.error(f"Error loading workflows: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải danh sách quy trình: {e}")

    def search_workflows(self):
        """Search workflows based on input"""
        query = self.search_input.text().strip()
        if not query:
            self.load_workflows()
            return
        
        # In a real app, implement proper search
        self.load_workflows()

    def _populate_workflow_table(self, workflows):
        """Populate the table with workflow data"""
        self.workflow_table.setRowCount(len(workflows))
        # Dictionary to store workflow IDs by row
        self._workflow_ids = {}
        
        for row, workflow in enumerate(workflows):
            self.workflow_table.setItem(row, 0, QTableWidgetItem(workflow['name']))
            self.workflow_table.setItem(row, 1, QTableWidgetItem(workflow.get('description', "-")))
            
            # Store workflow ID using item userData (Qt.UserRole)
            id_item = QTableWidgetItem(str(workflow['id']))
            id_item.setData(Qt.UserRole, workflow['id'])
            self.workflow_table.setCellWidget(row, 0, None)  # Clear existing
            
            self._workflow_ids[row] = workflow['id']

    def show_new_workflow_dialog(self):
        """Show dialog to create new workflow"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Tạo quy trình mới")
        dialog.setMinimumWidth(500)
        
        layout = QVBoxLayout()
        form_layout = QFormLayout()
        
        # Form fields
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Nhập tên quy trình...")
        
        self.description_input = QLineEdit()
        self.description_input.setPlaceholderText("Mô tả quy trình...")
        
        # Add to form
        form_layout.addRow("Tên quy trình:", self.name_input)
        form_layout.addRow("Mô tả:", self.description_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Lưu")
        save_button.clicked.connect(lambda: self.create_workflow(dialog))
        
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

    def create_workflow(self, dialog: QDialog):
        """Create new workflow from dialog"""
        name = self.name_input.text().strip()
        description = self.description_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên quy trình")
            return
        
        try:
            workflow_id = create_workflow(name, description)
            
            dialog.accept()
            self.load_workflows()
            self.parent_window.update_status(f"Đã tạo quy trình mới: {name}")
            
            # Open workflow editor
            self.edit_workflow(workflow_id)
        except Exception as e:
            logger.error(f"Error creating workflow: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tạo quy trình: {e}")

    def show_workflow_details(self, index=None):
        """Show details of selected workflow"""
        # If called from doubleClicked, extract row from QModelIndex
        if hasattr(index, 'row'):
            row = index.row()
        else:
            selected = self.workflow_table.selectedItems()
            if not selected:
                return
            row = selected[0].row()
        
        workflow_id = self._workflow_ids.get(row)
        
        if not workflow_id:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy quy trình")
            return
            
        self.edit_workflow(workflow_id)

    def edit_workflow(self, workflow_id: int):
        """Edit workflow steps"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Chỉnh sửa quy trình: {workflow_id}")
        dialog.setMinimumSize(600, 400)
        
        layout = QVBoxLayout()
        
        # Load workflow data
        try:
            workflow = get_workflow_with_steps(workflow_id)
            
            # Workflow info
            info_group = QGroupBox("Thông tin quy trình")
            info_layout = QFormLayout()
            
            self.name_edit = QLineEdit(workflow['name'])
            self.description_edit = QLineEdit(workflow.get('description', ""))
            
            info_layout.addRow("Tên:", self.name_edit)
            info_layout.addRow("Mô tả:", self.description_edit)
            
            info_group.setLayout(info_layout)
            layout.addWidget(info_group)
            
            # Steps list
            steps_group = QGroupBox("Các bước trong quy trình")
            steps_layout = QVBoxLayout()
            
            self.steps_list = QListWidget()
            for step in workflow.get('steps', []):
                item = QListWidgetItem(f"{step['sort_order']}. {step['step_name']}")
                item.setData(Qt.UserRole, step['id'])
                self.steps_list.addItem(item)
            
            steps_layout.addWidget(self.steps_list)
            
            # Add step button
            add_button = QPushButton("Thêm bước")
            add_button.clicked.connect(self.add_new_step)
            
            steps_layout.addWidget(add_button)
            
            steps_group.setLayout(steps_layout)
            layout.addWidget(steps_group)
            
            # Buttons
            button_layout = QHBoxLayout()
            save_button = QPushButton("Lưu")
            save_button.clicked.connect(lambda: self.save_workflow(workflow_id, dialog))
            
            cancel_button = QPushButton("Hủy")
            cancel_button.clicked.connect(dialog.reject)
            
            button_layout.addStretch()
            button_layout.addWidget(save_button)
            button_layout.addWidget(cancel_button)
            
            layout.addLayout(button_layout)
            dialog.setLayout(layout)
            
            dialog.exec()
        except Exception as e:
            logger.error(f"Error loading workflow details: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải thông tin quy trình: {e}")

    def add_new_step(self):
        """Add a new step to the workflow"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Thêm bước mới")
        dialog.setMinimumWidth(400)
        
        layout = QVBoxLayout()
        form_layout = QFormLayout()
        
        # Form fields
        self.step_name_input = QLineEdit()
        self.step_name_input.setPlaceholderText("Nhập tên bước...")
        
        # Add to form
        form_layout.addRow("Tên bước:", self.step_name_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Thêm")
        save_button.clicked.connect(lambda: self._add_step_to_workflow(dialog))
        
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

    def _add_step_to_workflow(self, dialog: QDialog):
        """Add a new step to the workflow and update UI"""
        step_name = self.step_name_input.text().strip()
        
        if not step_name:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập tên bước")
            return
        
        # Get current workflow ID from parent
        try:
            selected = self.workflow_table.selectedItems()
            if not selected:
                QMessageBox.warning(self, "Lỗi", "Vui lòng chọn quy trình")
                return
                
            row = selected[0].row()
            workflow_id = self._workflow_ids.get(row)
            
            if not workflow_id:
                QMessageBox.warning(self, "Lỗi", "Không tìm thấy quy trình")
                return
            
            # Add step to database
            step_id = add_workflow_step(workflow_id, step_name)
            
            # Update UI
            item = QListWidgetItem(f"{len(self.steps_list) + 1}. {step_name}")
            item.setData(Qt.UserRole, step_id)
            self.steps_list.addItem(item)
            
            dialog.accept()
            self.parent_window.update_status(f"Đã thêm bước: {step_name}")
        except Exception as e:
            logger.error(f"Error adding step: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể thêm bước: {e}")

    def save_workflow(self, workflow_id: int, dialog: QDialog):
        """Save workflow changes"""
        # Update workflow name and description
        try:
            # Get current workflow data
            workflow = get_workflow_with_steps(workflow_id)
            
            # Update workflow info
            new_name = self.name_edit.text().strip()
            new_description = self.description_edit.text().strip()
            
            # Update in database
            from db import update_workflow
            update_workflow(workflow_id, name=new_name, description=new_description)
            
            # Reorder steps
            self._reorder_workflow_steps(workflow_id)
            
            dialog.accept()
            self.load_workflows()
            self.parent_window.update_status(f"Đã lưu quy trình: {new_name}")
        except Exception as e:
            logger.error(f"Error saving workflow: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể lưu quy trình: {e}")

    def _reorder_workflow_steps(self, workflow_id: int):
        """Reorder workflow steps based on UI"""
        step_orders = []
        
        for i in range(self.steps_list.count()):
            item = self.steps_list.item(i)
            step_id = item.data(Qt.UserRole)
            step_orders.append((step_id, i))
        
        try:
            reorder_workflow_steps(workflow_id, step_orders)
        except Exception as e:
            logger.error(f"Error reordering steps: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể sắp xếp lại bước: {e}")
