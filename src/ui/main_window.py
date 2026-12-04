# -*- coding: utf-8 -*-
"""
Main window for HTST application
"""
import logging
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QLabel, QPushButton, QFrame,
    QSizePolicy, QSpacerItem
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QFont

from config import CONFIG
from ui.dossier_panel import DossierPanel
from ui.template_panel import TemplatePanel
from ui.workflow_panel import WorkflowPanel
from ui.catalog_panel import CatalogPanel
from ui.backup_panel import BackupPanel
from ui.help_panel import HelpPanel

logger = logging.getLogger('htst.ui')


class MainWindow(QMainWindow):
    """Main application window"""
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
        self._activate_panel('dossier')

        logger.info("Main window initialized")

    def _create_sidebar(self) -> QWidget:
        """Create the left sidebar with navigation"""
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

        # Navigation buttons
        self.nav_buttons = {
            'dossier': self._create_nav_button("Hồ sơ công việc", "📁"),
            'template': self._create_nav_button("Kho mẫu", "📄"),
            'workflow': self._create_nav_button("Quy trình", "⚙️"),
            'catalog': self._create_nav_button("Danh mục", "📊"),
            'backup': self._create_nav_button("Sao lưu", "💾"),
            'help': self._create_nav_button("Hướng dẫn", "❓"),
        }

        for key, button in self.nav_buttons.items():
            button.clicked.connect(lambda checked=False, k=key: self._activate_panel(k))
            layout.addWidget(button)

        # Spacer
        layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))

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
        self.panels = {
            'dossier': DossierPanel(self),
            'template': TemplatePanel(self),
            'workflow': WorkflowPanel(self),
            'catalog': CatalogPanel(self),
            'backup': BackupPanel(self),
            'help': HelpPanel(),
        }

        for panel in self.panels.values():
            self.content_area.addWidget(panel)

    def _activate_panel(self, panel_key: str):
        """Activate a specific panel"""
        if panel_key in self.panels:
            self.content_area.setCurrentWidget(self.panels[panel_key])
            self.nav_buttons[panel_key].setChecked(True)
            logger.info(f"Activated panel: {panel_key}")
        else:
            logger.warning(f"Unknown panel key: {panel_key}")

    def update_status(self, message: str):
        """Update status message"""
        self.status_label.setText(f"Trạng thái: {message}")
