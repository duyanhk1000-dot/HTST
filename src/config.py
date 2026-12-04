# -*- coding: utf-8 -*-
"""
Cấu hình ứng dụng HTST
"""
import os
import sys
from pathlib import Path
import site

# Xác định chế độ chạy (development vs frozen exe)
if getattr(sys, 'frozen', False):
    # Khi đóng gói bằng PyInstaller - lưu trữ ở AppData/Roaming
    _app_data = Path(os.environ.get('APPDATA', Path.home() / 'AppData' / 'Roaming'))
    APP_ROOT = _app_data / "HTST"
else:
    # Khi chạy từ source code
    APP_ROOT = Path(__file__).parent.parent

DATA_DIR = APP_ROOT / "data"
TEMPLATES_DIR = DATA_DIR / "templates"
OUTPUTS_DIR = DATA_DIR / "outputs"
BACKUPS_DIR = DATA_DIR / "backups"
CONVERTED_DIR = DATA_DIR / "converted"

# Database
DB_PATH = DATA_DIR / "database.sqlite"

# Đảm bảo các thư mục tồn tại
for dir_path in [DATA_DIR, TEMPLATES_DIR, OUTPUTS_DIR, BACKUPS_DIR, CONVERTED_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Cấu hình ứng dụng
CONFIG = {
    "app_name": "HTST - Hỗ Trợ Soạn Thảo",
    "version": "3.1.0",
    "default_year": 2026,
    "max_template_size_mb": 50,
    "date_format": "%d/%m/%Y",
    "datetime_format": "%Y-%m-%d %H:%M:%S",
    "currency_symbol": "VNĐ",
}
