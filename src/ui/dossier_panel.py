# -*- coding: utf-8 -*-
"""
Dossier Panel - Quản lý hồ sơ công việc
"""
import logging
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QLineEdit, QComboBox,
    QMessageBox, QDialog, QFormLayout, QSpinBox,
    QTextEdit, QGroupBox, QListWidget, QListWidgetItem,
    QFrame, QTabWidget
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QIcon
import json

from db import (
    create_dossier, get_all_dossiers, update_dossier,
    delete_dossier, search_dossiers, get_workflows,
    get_dossier, save_field_value, get_dossier_fields,
    get_templates, get_template, get_document, create_document,
    get_latest_template_version
)
from templates import scan_template_variables, generate_field_schema
from config import CONFIG, OUTPUTS_DIR
from pathlib import Path
from ui.field_value_dialog import FieldValueDialog

logger = logging.getLogger('htst.ui.dossier')


class DossierPanel(QWidget):
    """Panel quản lý hồ sơ công việc"""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self._dossier_ids = {}  # Store IDs by row
        self.current_dossier_id = None
        self.init_ui()
        self.load_data()
        
        logger.info("DossierPanel initialized")

    def init_ui(self):
        """Initialize the UI components"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        self.setLayout(layout)
        
        # Title
        title_label = QLabel("Hồ sơ công việc")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm hồ sơ...")
        self.search_input.setFixedHeight(36)
        self.search_input.textChanged.connect(self.search_dossiers)
        
        search_button = QPushButton("🔍")
        search_button.setFixedSize(36, 36)
        search_button.clicked.connect(self.search_dossiers)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_button)
        layout.addLayout(search_layout)
        
        # Action buttons
        action_layout = QHBoxLayout()
        self.new_button = QPushButton("Tạo hồ sơ mới")
        self.new_button.setIcon(QIcon(":/icons/add.png"))
        self.new_button.clicked.connect(self.show_new_dossier_dialog)
        
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.setIcon(QIcon(":/icons/refresh.png"))
        self.refresh_button.clicked.connect(self.load_data)
        
        self.delete_button = QPushButton("🗑 Xóa")
        self.delete_button.setStyleSheet("""
            QPushButton {
                background-color: #ef4444;
                color: white;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #dc2626; }
            QPushButton:disabled { background-color: #9ca3af; }
        """)
        self.delete_button.clicked.connect(self.delete_selected_dossier)
        self.delete_button.setEnabled(False)
        
        action_layout.addWidget(self.new_button)
        action_layout.addWidget(self.refresh_button)
        action_layout.addWidget(self.delete_button)
        action_layout.addStretch()
        layout.addLayout(action_layout)
        
        # Dossier table
        self.dossier_table = QTableWidget()
        self.dossier_table.setColumnCount(5)
        self.dossier_table.setHorizontalHeaderLabels([
            "Mã hồ sơ", "Tên công việc", "Năm", "Quy trình", "Trạng thái"
        ])
        self.dossier_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.dossier_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.dossier_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.dossier_table.doubleClicked.connect(self.open_dossier_details)
        self.dossier_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.dossier_table.customContextMenuRequested.connect(self.show_context_menu)
        self.dossier_table.selectionModel().selectionChanged.connect(self.on_selection_changed)
        
        layout.addWidget(self.dossier_table)

    def load_data(self):
        """Load dossier data into the table"""
        try:
            dossiers = get_all_dossiers()
            self._populate_table(dossiers)
            self.parent_window.update_status(f"Đã tải {len(dossiers)} hồ sơ")
        except Exception as e:
            logger.error(f"Error loading dossiers: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tải danh sách hồ sơ: {e}")

    def search_dossiers(self):
        """Search dossiers based on input"""
        query = self.search_input.text().strip()
        if not query:
            self.load_data()
            return
        
        try:
            results = search_dossiers(query)
            self._populate_table(results)
            self.parent_window.update_status(f"Tìm thấy {len(results)} kết quả")
        except Exception as e:
            logger.error(f"Error searching dossiers: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tìm kiếm: {e}")

    def _populate_table(self, dossiers):
        """Populate the table with dossier data"""
        self.dossier_table.setRowCount(len(dossiers))
        
        for row, dossier in enumerate(dossiers):
            self.dossier_table.setItem(row, 0, QTableWidgetItem(dossier['code']))
            self.dossier_table.setItem(row, 1, QTableWidgetItem(dossier['title']))
            self.dossier_table.setItem(row, 2, QTableWidgetItem(str(dossier['fiscal_year'])))
            self.dossier_table.setItem(row, 3, QTableWidgetItem(dossier.get('workflow_name', "-")))
            
            status = "Đã hoàn thành" if dossier['status'] == "COMPLETED" else "Đang thực hiện"
            self.dossier_table.setItem(row, 4, QTableWidgetItem(status))
            
            # Store dossier ID in row data
            self.dossier_table.setRowHidden(row, False)
            self._dossier_ids[row] = dossier['id']

    def show_new_dossier_dialog(self):
        """Show dialog to create new dossier"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Tạo hồ sơ mới")
        dialog.setMinimumWidth(500)
        
        layout = QVBoxLayout()
        form_layout = QFormLayout()
        
        # Form fields
        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("HS-001")
        
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Nhập tên công việc...")
        
        self.year_input = QSpinBox()
        self.year_input.setRange(2000, 2100)
        self.year_input.setValue(CONFIG['default_year'])
        
        self.funding_input = QLineEdit()
        self.funding_input.setPlaceholderText("Ngân sách, Quỹ dự phòng...")
        
        self.workflow_combo = QComboBox()
        self._load_workflows()
        
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Ghi chú...")
        
        # Add to form
        form_layout.addRow("Mã hồ sơ:", self.code_input)
        form_layout.addRow("Tên công việc:", self.title_input)
        form_layout.addRow("Năm thực hiện:", self.year_input)
        form_layout.addRow("Nguồn kinh phí:", self.funding_input)
        form_layout.addRow("Quy trình:", self.workflow_combo)
        form_layout.addRow("Ghi chú:", self.notes_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Lưu")
        save_button.clicked.connect(lambda: self.create_dossier(dialog))
        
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

    def _load_workflows(self):
        """Load workflows into combo box"""
        try:
            workflows = get_workflows()
            self.workflow_combo.clear()
            
            # Add default option
            self.workflow_combo.addItem("Mặc định", None)
            
            for wf in workflows:
                self.workflow_combo.addItem(wf['name'], wf['id'])
        except Exception as e:
            logger.error(f"Error loading workflows: {e}")
            QMessageBox.warning(self, "Cảnh báo", f"Không thể tải danh sách quy trình: {e}")

    def create_dossier(self, dialog: QDialog):
        """Create new dossier from dialog"""
        code = self.code_input.text().strip()
        title = self.title_input.text().strip()
        year = self.year_input.value()
        funding = self.funding_input.text().strip()
        workflow_id = self.workflow_combo.currentData()
        notes = self.notes_input.toPlainText().strip()
        
        if not code or not title:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập mã hồ sơ và tên công việc")
            return
        
        try:
            dossier_id = create_dossier(
                code=code,
                title=title,
                fiscal_year=year,
                funding_source=funding,
                workflow_id=workflow_id,
                notes=notes
            )
            
            dialog.accept()
            self.load_data()
            self.parent_window.update_status(f"Đã tạo hồ sơ mới: {code}")
            
            # Open the new dossier details
            self.open_dossier_details(dossier_id)
        except Exception as e:
            logger.error(f"Error creating dossier: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể tạo hồ sơ: {e}")

    def open_dossier_details(self, index=None):
        """Open dossier details view with field values editor"""
        # If called from doubleClicked, extract row from QModelIndex
        if hasattr(index, 'row'):
            row = index.row()
        else:
            selected = self.dossier_table.selectedItems()
            if not selected:
                return
            row = selected[0].row()
        
        dossier_id = self._dossier_ids.get(row)
        
        if not dossier_id:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy hồ sơ")
            return
        
        # Reset previous selection
        if hasattr(self, 'detail_container'):
            self.detail_container.deleteLater()
        
        # Create detail container
        self.current_dossier_id = dossier_id
        self.detail_container = QFrame()
        self.detail_container.setObjectName("detailContainer")
        self.detail_container.setStyleSheet("""
            QFrame#detailContainer {
                background-color: #f8fafc;
                border: 2px solid #3b82f6;
                border-radius: 8px;
                margin-top: 10px;
            }
        """)
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(15, 15, 15, 15)
        self.detail_container.setLayout(main_layout)
        
        # Header with dossier info
        header_layout = QHBoxLayout()
        dossier_info = get_dossier(dossier_id)
        
        if dossier_info:
            info_label = QLabel(f"📁 Hồ sơ: {dossier_info['code']} - {dossier_info['title']}")
            info_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #1e40af; padding: 10px;")
            header_layout.addWidget(info_label)
            header_layout.addStretch()
        main_layout.addLayout(header_layout)
        
        # Tab widget for different sections
        tabs = QTabWidget()
        
        # Tab 1: Giá trị trường (Field Values)
        fields_tab = self._create_fields_tab(dossier_id)
        tabs.addTab(fields_tab, "💡 Giá trị trường")
        
        # Tab 2: Văn bản (Documents)
        docs_tab = self._create_documents_tab(dossier_id)
        tabs.addTab(docs_tab, "📄 Văn bản")
        
        # Tab 3: Thông tin (Info)
        info_tab = self._create_info_tab(dossier_id)
        tabs.addTab(info_tab, "ℹ️ Thông tin")
        
        main_layout.addWidget(tabs)
        
        self.layout().addWidget(self.detail_container)
        self.layout().addStretch()
        
        logger.info(f"Opened dossier details: {dossier_id}")

    def _create_fields_tab(self, dossier_id: int) -> QWidget:
        """Create tab for editing field values"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # Instructions
        instr_label = QLabel("💡 Nhập giá trị cho các trường của hồ sơ. Các trường này sẽ được điền vào mẫu văn bản khi xuất.")
        instr_label.setStyleSheet("color: #64748b; font-size: 12px; padding: 5px;")
        instr_label.setWordWrap(True)
        layout.addWidget(instr_label)
        
        # Load existing field values
        field_values = get_dossier_fields(dossier_id)
        
        # Form for field values
        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignLeft)
        
        # Group existing fields
        self.field_inputs = {}
        
        if field_values:
            for key, val_info in sorted(field_values.items()):
                label = val_info.get('label', key)
                value = val_info.get('value', '')
                
                input_widget = QLineEdit(value)
                input_widget.setObjectName(f'field_{key}')
                input_widget.setPlaceholderText(f"Nhập {label}...")
                self.field_inputs[key] = input_widget
                
                req_mark = " *" if val_info.get('required', False) else ""
                form_layout.addRow(f"{label}{req_mark} ({key}):", input_widget)
        else:
            no_vals_label = QLabel("Chưa có giá trị trường nào. Hãy tạo văn bản từ mẫu ở tab 'Văn bản' để tự động phát hiện các trường.")
            no_vals_label.setStyleSheet("color: #94a3b8; font-style: italic;")
            form_layout.addRow(no_vals_label)
        
        layout.addLayout(form_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        save_btn = QPushButton("💾 Lưu giá trị")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #10b981;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #059669; }
        """)
        save_btn.clicked.connect(lambda: self.save_field_values(dossier_id))
        
        refresh_btn = QPushButton("🔄 Làm mới")
        refresh_btn.clicked.connect(lambda: self.reload_fields_tab(dossier_id))
        
        btn_layout.addStretch()
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(refresh_btn)
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        return tab
    
    def reload_fields_tab(self, dossier_id: int):
        """Reload field values from database"""
        # For now, we'll just reload all values
        field_values = get_dossier_fields(dossier_id)
        
        if hasattr(self, 'field_inputs'):
            for key, input_widget in self.field_inputs.items():
                val_info = field_values.get(key, {})
                input_widget.setText(val_info.get('value', ''))

    def save_field_values(self, dossier_id: int):
        """Save all field values to database"""
        saved_count = 0
        for key, input_widget in self.field_inputs.items():
            value = input_widget.text().strip()
            # Save each field
            save_field_value(dossier_id, key, value)
            saved_count += 1
        
        self.parent_window.update_status(f"Đã lưu {saved_count} giá trị trường")
        QMessageBox.information(self, "Thành công", f"Đã lưu {saved_count} giá trị trường!")

    def _create_documents_tab(self, dossier_id: int) -> QWidget:
        """Create tab for managing documents"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        # Button to add new document
        add_btn_layout = QHBoxLayout()
        
        add_doc_btn = QPushButton("+ Thêm văn bản mới")
        add_doc_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b82f6;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #2563eb; }
        """)
        add_doc_btn.clicked.connect(lambda: self.add_document_from_template(dossier_id))
        
        add_btn_layout.addWidget(add_doc_btn)
        add_btn_layout.addStretch()
        layout.addLayout(add_btn_layout)
        
        # Document list
        self.doc_list = QListWidget()
        self.doc_list.itemDoubleClicked.connect(self.view_document)
        layout.addWidget(self.doc_list)
        
        # Load existing documents
        self._load_documents(dossier_id)
        
        layout.addStretch()
        return tab
    
    def _load_documents(self, dossier_id: int):
        """Load documents for dossier"""
        try:
            from db import get_dossier_documents
            docs = get_dossier_documents(dossier_id)
            self.doc_list.clear()
            
            for doc in docs:
                item = QListWidgetItem(f"📝 {doc['doc_title']}")
                item.setData(Qt.UserRole, doc)
                self.doc_list.addItem(item)
        except Exception as e:
            logger.error(f"Error loading documents: {e}")

    def add_document_from_template(self, dossier_id: int):
        """Show dialog to select template and create document with field values"""
        # Get existing fields for this dossier
        existing_fields = get_dossier_fields(dossier_id) if dossier_id else {}
        
        # Show field value dialog
        dialog = FieldValueDialog(self, dossier_id=dossier_id, existing_fields=existing_fields)
        
        if dialog.exec() == QDialog.Accepted:
            doc_title = dialog.doc_title_input.text().strip()
            
            if not dialog.selected_template_info:
                QMessageBox.warning(self, "Lỗi", "Vui lòng chọn mẫu văn bản")
                return
            
            try:
                self._create_document_with_values(dossier_id, dialog.selected_template_info, doc_title, dialog.get_field_values())
            except Exception as e:
                logger.error(f"Error creating document: {e}")
                QMessageBox.critical(self, "Lỗi", f"Không thể tạo văn bản: {e}")


    def create_document(self, dossier_id: int):
        """Create new document from selected template (legacy - uses old dialog)"""
        # This is now handled by add_document_from_template which shows the new dialog
        pass

    def _create_document_with_values(self, dossier_id: int, template_info: dict, doc_title: str, field_values: dict):
        """Create document and save all field values with formatting."""
        try:
            # Get template version
            template_version = get_latest_template_version(template_info['id'])
            if not template_version:
                raise Exception("Không tìm thấy phiên bản template")
            
            # Create document record
            doc_id = create_document(dossier_id, template_version['id'], doc_title)
            
            # Save field values with format
            for key, val_info in field_values.items():
                value = val_info.get('value', '')
                fmt = val_info.get('format')
                fmt_str = json.dumps(fmt) if fmt else None
                
                save_field_value(
                    dossier_id=dossier_id,
                    field_key=key,
                    field_value=value,
                    field_type=val_info.get('type', 'TEXT'),
                    is_required=1 if val_info.get('required', False) else 0,
                    field_format=fmt_str
                )
            
            logger.info(f"Created document '{doc_title}' with {len(field_values)} field values")
            
            QMessageBox.information(self, "Thành công", f"Đã tạo văn bản: {doc_title}\n\nCác giá trị trường đã được lưu.")
            
            self._load_documents(dossier_id)
            self.update_status(f"Đã tạo văn bản '{doc_title}'")
            
        except Exception as e:
            logger.error(f"Error creating document: {e}")
            raise

    def _auto_detect_and_fill_fields(self, dossier_id: int, template_version: dict):
        """Auto-detect variables from template and add empty field entries"""
        try:
            # Parse field schema from template
            schema_json = template_version.get('field_schema', '')
            if not schema_json:
                return
            
            schema = json.loads(schema_json)
            fields = schema.get('fields', [])
            
            # Add each field to dossier field values (with empty value)
            from db import save_field_value
            for field in fields:
                key = field['key']
                # Only add if not already exists
                existing = get_dossier_fields(dossier_id)
                if key not in existing:
                    save_field_value(
                        dossier_id, 
                        key, 
                        field.get('default_value', ''),
                        field.get('type', 'TEXT'),
                        1 if field.get('required', False) else 0
                    )
            
            logger.info(f"Auto-detected {len(fields)} fields for dossier {dossier_id}")
            
        except Exception as e:
            logger.error(f"Error auto-detecting fields: {e}")

    def view_document(self, item):
        """View/document document"""
        doc_info = item.data(Qt.UserRole)
        if doc_info:
            # Could show preview or export directly
            QMessageBox.information(self, "Thông tin", 
                f"Văn bản: {doc_info['doc_title']}\n"
                f"Trạng thái: {doc_info['status']}\n"
                f"Template: {doc_info.get('template_name')}")

    def _create_info_tab(self, dossier_id: int) -> QWidget:
        """Create tab for displaying dossier info"""
        tab = QWidget()
        layout = QVBoxLayout()
        tab.setLayout(layout)
        
        dossier_info = get_dossier(dossier_id)
        if dossier_info:
            info_text = f"""
<b>Mã hồ sơ:</b> {dossier_info['code']}
<b>Tên công việc:</b> {dossier_info['title']}
<b>Năm thực hiện:</b> {dossier_info['fiscal_year']}
<b>Nguồn kinh phí:</b> {dossier_info.get('funding_source', '-')}
<b>Quy trình:</b> {dossier_info.get('workflow_name', '-')}
<b>Trạng thái:</b> {dossier_info['status']}
<b>Ghi chú:</b> {dossier_info.get('notes', '-') or '-'}
            """.strip()
            info_label = QLabel(info_text)
            info_label.setWordWrap(True)
            info_label.setStyleSheet("font-size: 14px; padding: 10px;")
            layout.addWidget(info_label)
        
        layout.addStretch()
        return tab

    def on_selection_changed(self):
        """Enable/disable delete button based on selection."""
        selected = self.dossier_table.selectionModel().selectedRows()
        self.delete_button.setEnabled(len(selected) > 0)
    
    def delete_selected_dossier(self):
        """Delete selected dossier(s) with confirmation."""
        selected = self.dossier_table.selectionModel().selectedRows()
        if not selected:
            return
        
        # Get all dossier IDs from selected rows
        dossier_ids = []
        for index in selected:
            row = index.row() if hasattr(index, 'row') else index
            dossier_id = self._dossier_ids.get(row)
            if dossier_id:
                dossier_ids.append(dossier_id)
        
        if not dossier_ids:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy hồ sơ để xóa")
            return
        
        # Show confirmation dialog
        count = len(dossier_ids)
        msg = f"Bạn có chắc muốn xóa {count} hồ sơ đã chọn?" if count > 1 else "Bạn có chắc muốn xóa hồ sơ này?"
        reply = QMessageBox.question(
            self, "Xác nhận xóa", msg,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # Delete dossiers
        try:
            from db import delete_dossier
            for dossier_id in dossier_ids:
                delete_dossier(dossier_id)
            
            QMessageBox.information(self, "Thành công", f"Đã xóa {count} hồ sơ")
            self.load_data()
            self.parent_window.update_status(f"Đã xóa {count} hồ sơ")
            
        except Exception as e:
            logger.error(f"Error deleting dossier: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể xóa hồ sơ: {e}")
    
    def show_context_menu(self, pos):
        """Show context menu when right-clicking on a dossier row"""
        row = self.dossier_table.rowAt(pos.y())
        if row < 0:
            return
        
        dossier_id = self._dossier_ids.get(row)
        if not dossier_id:
            return
        
        menu = QMenu(self)
        
        open_action = menu.addAction("📂 Mở chi tiết")
        open_action.triggered.connect(lambda: self.open_dossier_details(row))
        
        menu.addSeparator()
        
        delete_action = menu.addAction("🗑 Xóa")
        delete_action.triggered.connect(lambda: self.delete_dossier_by_row(row))
        
        menu.exec_(self.dossier_table.viewport().mapToGlobal(pos))
    
    def delete_dossier_by_row(self, row: int):
        """Delete dossier by row index."""
        dossier_id = self._dossier_ids.get(row)
        if not dossier_id:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy hồ sơ")
            return
        
        # Show confirmation
        reply = QMessageBox.question(
            self, "Xác nhận xóa", "Bạn có chắc muốn xóa hồ sơ này?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        try:
            from db import delete_dossier
            delete_dossier(dossier_id)
            QMessageBox.information(self, "Thành công", "Đã xóa hồ sơ")
            self.load_data()
            self.parent_window.update_status("Đã xóa hồ sơ")
            
        except Exception as e:
            logger.error(f"Error deleting dossier: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể xóa hồ sơ: {e}")

    def update_status(self, message: str):
        """Update status message"""
        self.parent_window.update_status(message)
