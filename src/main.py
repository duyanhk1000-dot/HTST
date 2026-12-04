# -*- coding: utf-8 -*-
"""
HTST - Hỗ Trợ Soạn Thảo Văn Bản
Entry point application
"""
import sys
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QLocale
from PySide6.QtGui import QFont

from config import CONFIG, APP_ROOT
from db import init_database
from ui.main_window import MainWindow


def setup_logging():
    """Configure logging"""
    log_dir = APP_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / "htst.log", encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger('htst')


def main():
    """Main entry point"""
    logger = setup_logging()
    logger.info("=" * 50)
    logger.info("HTST Application Starting...")
    logger.info(f"Version: {CONFIG['version']}")
    logger.info(f"App Root: {APP_ROOT}")
    logger.info("=" * 50)
    
    # Initialize database
    try:
        init_database()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName(CONFIG['app_name'])
    app.setOrganizationName("HTST")
    
    # Set locale for Vietnamese
    locale = QLocale(QLocale.Vietnamese)
    app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    
    # Apply font
    font = QFont("Inter", 10)
    if not font.exactMatch():
        font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    # Show main window
    window = MainWindow()
    window.show()
    
    logger.info("Application started successfully")
    
    # Execute application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
