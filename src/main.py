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

from config import CONFIG, APP_ROOT, DB_PATH
from db import init_database
from ui.main_window import MainWindow


def selftest():
    """Chạy kiểm tra không tương tác (dùng cho Test C với EXE):
    init DB -> tạo DOCX mẫu 3 biến -> upload -> draft -> xuất file.
    In kết quả và thoát (mã 0 = pass, 1 = fail)."""
    import tempfile
    import traceback
    logger = logging.getLogger('htst.selftest')
    ok = True
    try:
        init_database()
        print("[selftest] DB:", DB_PATH)
        from pathlib import Path as _P
        print("[selftest] DB_PATH thực tế:", DB_PATH)
        print("[selftest] tables:", end=" ")
        import sqlite3
        c = sqlite3.connect(str(DB_PATH))
        print([r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'schema_%' ORDER BY name")])
        c.close()

        from docx import Document as D
        tmp = tempfile.mkdtemp(prefix="htst_selftest_")
        sample = _P(tmp) / "selftest_mau.docx"
        d = D()
        d.add_paragraph("Số: {{so_van_ban}}")
        d.add_paragraph("Kính gửi: {{doi_tiep_nhan}}")
        d.add_paragraph("Nội dung: {{noi_dung}}")
        d.save(str(sample))

        from templates import upload_template, get_all_templates, get_template_fields
        from documents import get_document_manager
        from export import export_draft, get_export_history

        t = upload_template(str(sample), "Selftest")
        print(f"[selftest] upload: id={t['id']} fields={[f['internal_key'] for f in t['fields']]}")
        assert len(t['fields']) == 3, "Phải nhận diện đúng 3 biến"

        dm = get_document_manager()
        did = dm.create_draft(t['id'], "Bản thử")
        fids = {f['id']: f['internal_key'] for f in get_template_fields(t['id'])}
        for fid, key in fids.items():
            dm.bulk_update_field_values(did, {fid: {'source_value': 'GV', 'output_text': f'GT-{key}'}})
        out = export_draft(did, document_manager=dm)
        hist = get_export_history(did, dm)
        print(f"[selftest] export: {out.name}, history={len(hist)}")

        # Khởi động lại: đọc lại mẫu (idempotent, dữ liệu còn)
        init_database()
        assert any(x['name'] == "Selftest" for x in get_all_templates()), "Mẫu phải còn sau khởi động lại"
        print("[selftest] PASS")
    except Exception:
        ok = False
        traceback.print_exc()
        print("[selftest] FAIL")
    sys.exit(0 if ok else 1)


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

    # Chế độ kiểm tra không tương tác (Test C - EXE)
    if "--selftest" in sys.argv:
        selftest()
        return
    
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
