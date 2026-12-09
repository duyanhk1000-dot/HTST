# -*- coding: utf-8 -*-
"""
Main window for HTST v4.0 - 4-tab layout per SRS §11.1
Overview | Templates | Create Document | Drafts/History
"""
import logging
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QLabel, QPushButton, QFrame,
    QSizePolicy, QSpacerItem, QMessageBox
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont, QDesktopServices
from PySide6.QtCore import QUrl

from config import CONFIG
from ui.template_panel import TemplatePanel
from ui.document_panel import DocumentPanel
from ui.document_editor import DocumentEditor
from ui.backup_panel import BackupPanel
from ui.help_panel import HelpPanel
from documents import get_document_manager
from templates import get_template, get_template_fields, get_template_field_defaults
from export import export_draft

logger = logging.getLogger('htst.ui')


class OverviewPanel(QWidget):
    """Overview dashboard - stats, recent templates, recent drafts."""
    
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.document_manager = get_document_manager()
        self._setup_ui()
        self.refresh()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Title
        title = QLabel("Tổng quan")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #1e40af;")
        layout.addWidget(title)
        
        # Stats cards
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)
        
        self.stat_templates = self._create_stat_card("Mẫu văn bản", "0", "#3498db")
        self.stat_drafts = self._create_stat_card("Bản nháp", "0", "#27ae60")
        self.stat_exports = self._create_stat_card("Đã xuất", "0", "#e67e22")
        
        stats_layout.addWidget(self.stat_templates)
        stats_layout.addWidget(self.stat_drafts)
        stats_layout.addWidget(self.stat_exports)
        stats_layout.addStretch()
        layout.addLayout(stats_layout)
        
        # Recent sections
        from PySide6.QtWidgets import QGroupBox, QVBoxLayout as QVBoxLayout2, QListWidget, QListWidgetItem
        
        # Recent templates
        recent_group = QGroupBox("Mẫu gần đây")
        recent_layout = QVBoxLayout2(recent_group)
        self.recent_templates_list = QListWidget()
        self.recent_templates_list.itemDoubleClicked.connect(self._on_template_double_click)
        recent_layout.addWidget(self.recent_templates_list)
        layout.addWidget(recent_group)
        
        # Recent drafts
        drafts_group = QGroupBox("Bản nháp gần đây")
        drafts_layout = QVBoxLayout2(drafts_group)
        self.recent_drafts_list = QListWidget()
        self.recent_drafts_list.itemDoubleClicked.connect(self._on_draft_double_click)
        drafts_layout.addWidget(self.recent_drafts_list)
        layout.addWidget(drafts_group)
        
        layout.addStretch()
    
    def _create_stat_card(self, label: str, value: str, color: str) -> QFrame:
        card = QFrame()
        card.setFrameShape(QFrame.Shape.StyledPanel)
        card.setFixedSize(180, 100)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                border-left: 4px solid {color};
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 12, 16, 12)
        
        val_label = QLabel(value)
        val_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        val_label.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {color};")
        card_layout.addWidget(val_label)
        
        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size: 12px; color: #666;")
        card_layout.addWidget(lbl)
        
        card.value_label = val_label
        return card
    
    def refresh(self):
        """Refresh stats and recent lists."""
        try:
            from templates import get_all_templates
            templates = get_all_templates()
            self.stat_templates.value_label.setText(str(len(templates)))
            
            # Update recent templates
            self.recent_templates_list.clear()
            for t in templates[:5]:
                item = QListWidgetItem(f"{t['name']} (v{t['version']}, {t['fields_count']} trường)")
                item.setData(Qt.ItemDataRole.UserRole, t['id'])
                self.recent_templates_list.addItem(item)
            
            # Update recent drafts - get from all templates
            self.recent_drafts_list.clear()
            all_drafts = []
            for t in templates:
                drafts = self.document_manager.get_drafts_by_template(t['id'])
                for d in drafts:
                    all_drafts.append((d, t['name']))
            
            all_drafts.sort(key=lambda x: x[0].updated_at, reverse=True)
            for draft, tpl_name in all_drafts[:10]:
                status_map = {'draft': '🟡', 'completed': '🟢', 'archived': '📦'}
                status_icon = status_map.get(draft.status, '⚪')
                item = QListWidgetItem(f"{status_icon} {draft.name} — {tpl_name}")
                item.setData(Qt.ItemDataRole.UserRole, (draft.id, draft.template_id))
                self.recent_drafts_list.addItem(item)
            
            # Update draft count
            total_drafts = len(all_drafts)
            self.stat_drafts.value_label.setText(str(total_drafts))
            
            # Export count - approximate
            self.stat_exports.value_label.setText(str(total_drafts))  # Placeholder
            
        except Exception as e:
            logger.error(f"Overview refresh error: {e}")
    
    def _on_template_double_click(self, item):
        template_id = item.data(Qt.ItemDataRole.UserRole)
        if template_id:
            self.main_window.show_template_config(template_id)
    
    def _on_draft_double_click(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if data:
            draft_id, template_id = data
            self.main_window.open_document_editor(draft_id, template_id)


class MainWindow(QMainWindow):
    """Main application window v4.0"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{CONFIG['app_name']} v{CONFIG['version']}")
        self.setMinimumSize(1200, 800)
        
        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        # Main layout
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_widget.setLayout(main_layout)
        
        # Create sidebar
        self.sidebar = self._create_sidebar()
        main_layout.addWidget(self.sidebar)
        
        # Create content area
        self.content_area = QStackedWidget()
        main_layout.addWidget(self.content_area)
        
        # Initialize panels
        self._init_panels()
        
        # Set initial view
        self._activate_panel('overview')
        
        logger.info("Main window initialized v4.0")
    
    def _create_sidebar(self) -> QWidget:
        """Create the left sidebar with 4 navigation items per SRS §11.1"""
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet("""
            QWidget#sidebar {
                background-color: #1e40af;
                border: none;
            }
        """)
        
        # Sidebar layout
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 20, 10, 20)
        layout.setSpacing(10)
        sidebar.setLayout(layout)
        
        # App title
        title_label = QLabel(CONFIG['app_name'])
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            color: white;
            font-size: 16px;
            font-weight: bold;
            margin-bottom: 20px;
        """)
        layout.addWidget(title_label)
        
        # Navigation buttons - 4 tabs per SRS §11.1
        self.nav_buttons = {
            'overview': self._create_nav_button("Tổng quan", "📊"),
            'templates': self._create_nav_button("Mẫu văn bản", "📄"),
            'create_doc': self._create_nav_button("Tạo văn bản", "✍️"),
            'drafts': self._create_nav_button("Bản nháp/Lịch sử", "📋"),
        }
        # Editor button (hidden by default, shown when editing)
        self.editor_nav_button = self._create_nav_button("Soạn thảo", "📝")
        self.editor_nav_button.hide()
        
        for key, button in self.nav_buttons.items():
            button.clicked.connect(lambda checked=False, k=key: self._activate_panel(k))
            layout.addWidget(button)
        
        # Editor button (added to layout but hidden initially)
        self.editor_nav_button.clicked.connect(lambda checked=False: self._activate_panel('editor'))
        layout.addWidget(self.editor_nav_button)
        
        # Spacer
        layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        
        # Settings button
        self.btn_settings = QPushButton("⚙️ Cài đặt")
        self.btn_settings.setCheckable(False)
        self.btn_settings.setFixedHeight(40)
        self.btn_settings.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: white;
                text-align: left;
                padding-left: 10px;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.1);
            }
        """)
        self.btn_settings.clicked.connect(self._show_settings)
        layout.addWidget(self.btn_settings)
        
        # Help button
        self.btn_help = QPushButton("❓ Trợ giúp")
        self.btn_help.setCheckable(False)
        self.btn_help.setFixedHeight(40)
        self.btn_help.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: white;
                text-align: left;
                padding-left: 10px;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.1);
            }
        """)
        self.btn_help.clicked.connect(lambda: self._activate_panel('help'))
        layout.addWidget(self.btn_help)
        
        # Status label
        self.status_label = QLabel("Trạng thái: ● Đang hoạt động")
        self.status_label.setStyleSheet("color: white; font-size: 12px;")
        layout.addWidget(self.status_label)
        
        return sidebar
    
    def _create_nav_button(self, text: str, icon: str) -> QPushButton:
        """Create a navigation button"""
        button = QPushButton(f"{icon} {text}")
        button.setCheckable(True)
        button.setAutoExclusive(True)
        button.setFixedHeight(40)
        button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: white;
                text-align: left;
                padding-left: 10px;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:checked {
                background-color: rgba(255, 255, 255, 0.2);
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.1);
            }
        """)
        return button
    
    def _init_panels(self):
        """Initialize all content panels"""
        self.document_manager = get_document_manager()
        
        # Create panels
        self.overview_panel = OverviewPanel(self)
        self.template_panel = TemplatePanel(self)
        self.document_panel = DocumentPanel(self.document_manager, self)
        self.editor_panel = None  # Created on demand
        self.backup_panel = BackupPanel(self)
        self.help_panel = HelpPanel()
        
        # Connect signals
        self.document_panel.open_editor_requested.connect(self.open_document_editor)
        self.document_panel.template_selected.connect(self._on_template_selected)
        self.template_panel.template_saved.connect(self._on_template_saved)
        
        # Add to stack
        self.panels = {
            'overview': self.overview_panel,
            'templates': self.template_panel,
            'create_doc': self.document_panel,
            'drafts': self.document_panel,  # Same panel for drafts
            'editor': None,  # Will be set when editor is created
            'backup': self.backup_panel,
            'help': self.help_panel,
        }
        
        for panel in self.panels.values():
            if panel:
                self.content_area.addWidget(panel)
    
    def _activate_panel(self, panel_key: str):
        """Activate a specific panel"""
        if panel_key in self.panels:
            panel = self.panels[panel_key]
            if panel:
                self.content_area.setCurrentWidget(panel)
            # Check the corresponding nav button
            for key, button in self.nav_buttons.items():
                button.setChecked(key == panel_key)
            
            # Handle editor nav button visibility
            if panel_key == 'editor':
                self.editor_nav_button.show()
                self.editor_nav_button.setChecked(True)
            else:
                self.editor_nav_button.hide()
                self.editor_nav_button.setChecked(False)
            
            logger.info(f"Activated panel: {panel_key}")
            
            # Refresh overview when switching to it
            if panel_key == 'overview':
                self.overview_panel.refresh()
            elif panel_key == 'templates':
                self.template_panel.refresh()
            elif panel_key == 'create_doc':
                self.document_panel.refresh()
        else:
            logger.warning(f"Unknown panel key: {panel_key}")
    
    def _on_template_selected(self, template_id: int):
        """Handle template selection from document panel."""
        if template_id == -1:
            # New template requested
            self.template_panel.new_template()
            self._activate_panel('templates')
        # Chọn mẫu trong danh sách chỉ đổi danh sách bản nháp (xử lý trong DocumentPanel).
        # Mở "Cấu hình mẫu" chỉ khi người dùng bấm nút Cấu hình ở màn hình Mẫu.
    
    def _on_template_saved(self, template_id: int):
        """Refresh overview and document panel when template saved."""
        self.overview_panel.refresh()
        self.document_panel.refresh()
    
    def show_template_config(self, template_id: int):
        """Show template configuration dialog."""
        self.template_panel.load_template(template_id)
        self._activate_panel('templates')
    
    def open_document_editor(self, draft_id: int, template_id: int):
        """Open document editor for a draft as a panel."""
        template = get_template(template_id)
        if not template:
            QMessageBox.warning(self, "Lỗi", "Không tìm thấy mẫu")
            return
        
        fields = get_template_fields(template_id)
        field_values = self.document_manager.get_draft_field_values(draft_id)
        
        # Create editor panel
        editor = DocumentEditor(
            draft_id=draft_id,
            template_id=template_id,
            template_name=template['name'],
            fields=fields,
            field_values=field_values,
            document_manager=self.document_manager,
            export_func=lambda d_id: self._export_document(d_id)
        )
        
        # Connect editor signals
        editor.draft_saved.connect(lambda: self.document_panel.refresh())
        
        # Add to stack if not already added
        if self.panels['editor'] is None:
            self.panels['editor'] = editor
            self.content_area.addWidget(editor)
        else:
            # Replace existing editor widget
            old_editor = self.panels['editor']
            self.content_area.removeWidget(old_editor)
            old_editor.deleteLater()
            self.panels['editor'] = editor
            self.content_area.addWidget(editor)
        
        # Show editor nav button and switch to editor panel
        self.editor_nav_button.show()
        self._activate_panel('editor')
    
    def _export_document(self, draft_id: int):
        """Export document to Word using export.py"""
        try:
            output_path = export_draft(draft_id, document_manager=self.document_manager)
            QMessageBox.information(self, "Thành công", f"Đã xuất văn bản:\n{output_path}")
            # Refresh drafts panel to show updated status
            self.document_panel.refresh()
            self.overview_panel.refresh()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi xuất Word", f"Không thể xuất văn bản: {e}")
    
    def _show_settings(self):
        """Show settings dialog - includes backup, about, etc."""
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QTabWidget, QLabel, QPushButton
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Cài đặt")
        dialog.resize(500, 400)
        
        layout = QVBoxLayout(dialog)
        
        tabs = QTabWidget()
        
        # General tab
        general = QWidget()
        general_layout = QVBoxLayout(general)
        general_layout.addWidget(QLabel(f"{CONFIG['app_name']} v{CONFIG['version']}"))
        general_layout.addWidget(QLabel("Hỗ trợ soạn thảo văn bản v4.0"))
        general_layout.addStretch()
        tabs.addTab(general, "Chung")
        
        # Backup tab
        backup_widget = self.backup_panel
        tabs.addTab(backup_widget, "Sao lưu")
        
        # About tab
        about = QWidget()
        about_layout = QVBoxLayout(about)
        about_layout.addWidget(QLabel("HTST - Hỗ Trợ Soạn Thảo"))
        about_layout.addWidget(QLabel("Phiên bản 4.0 - Quản lý mẫu Word + Tự động tạo văn bản"))
        about_layout.addStretch()
        tabs.addTab(about, "Giới thiệu")
        
        layout.addWidget(tabs)
        
        # Close button
        btn_close = QPushButton("Đóng")
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)
        
        dialog.exec()
    
    def update_status(self, message: str):
        """Update status message"""
        self.status_label.setText(f"Trạng thái: {message}")


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())