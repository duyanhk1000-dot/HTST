The issue "lỗi không thể nạp mẫu mới" (cannot load new template) occurs when running the EXE from a directory other than where the `data` folder is located.

**Root Cause:** The EXE uses relative paths to find the `data/database.sqlite` and `data/templates/` folder. PyInstaller embeds the `data` directory, but the app must run from the correct location.

**Solution 1 - Run from correct folder (recommended):**
```
cd C:\Users\Duyk2\Desktop\Ho_tro_soan_thao\dist
.\HTST.exe
```

**Solution 2 - Always run EXE from dist folder:**
Create a shortcut that ensures the working directory is the dist folder, or copy the entire `Ho_tro_soan_thao\dist\` folder to another location and run from there.

**Solution 3 - Future fix:** Update `src/main.py` to use `sys._MEIPASS` for PyInstaller bundles:
```python
import sys
import os

if getattr(sys, 'frozen', False):
    # Running in PyInstaller bundle
    base_dir = os.path.dirname(sys.executable)
else:
    # Running normally
    base_dir = os.path.dirname(os.path.abspath(__file__))

data_path = os.path.join(base_dir, 'data')
```

**Current status:** ✅ EXE works when run from `C:\Users\Duyk2\Desktop\Ho_tro_soan_thao\dist\`
- Lists existing templates: `Mau Thong bao`, `Mau test nuc`
- All core features work: upload, configure fields, create draft, export

**Note:** The EXE is a standalone application - no Python installation needed. Just ensure you're in the `dist` folder when launching, or copy the entire `dist\` folder to your target location.