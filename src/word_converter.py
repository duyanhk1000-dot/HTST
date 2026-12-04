#!/usr/bin/env python3
"""
word_converter.py - DOC to DOCX conversion using LibreOffice headless
SRS v4.0 §5: Auto-convert .doc to .docx on upload
"""
import subprocess
import shutil
import os
import tempfile
from pathlib import Path
from typing import Optional, Tuple


class WordConverter:
    """Convert legacy .doc files to .docx using LibreOffice headless."""
    
    def __init__(self):
        self.libreoffice_path = self._find_libreoffice()
    
    def _find_libreoffice(self) -> Optional[str]:
        """Find LibreOffice executable."""
        candidates = [
            r"C:\Program Files\LibreOffice\program\soffice.exe",
            r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
            "/usr/bin/libreoffice",
            "/usr/bin/soffice",
            "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        ]
        
        for path in candidates:
            if os.path.exists(path):
                return path
        
        # Try from PATH
        if shutil.which("libreoffice"):
            return "libreoffice"
        if shutil.which("soffice"):
            return "soffice"
        
        return None
    
    def is_available(self) -> bool:
        """Check if LibreOffice is available."""
        return self.libreoffice_path is not None
    
    def convert(self, doc_path: str, output_dir: Optional[str] = None) -> Tuple[bool, str]:
        """
        Convert .doc to .docx.
        
        Args:
            doc_path: Path to .doc file
            output_dir: Output directory (default: same as input)
            
        Returns:
            (success, output_path_or_error_message)
        """
        if not self.is_available():
            return False, "LibreOffice not found. Please install LibreOffice to enable .doc conversion."
        
        doc_path = Path(doc_path).resolve()
        if not doc_path.exists():
            return False, f"File not found: {doc_path}"
        
        if doc_path.suffix.lower() != '.doc':
            return False, f"Not a .doc file: {doc_path}"
        
        if output_dir is None:
            output_dir = doc_path.parent
        else:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
        
        # Run LibreOffice headless conversion
        cmd = [
            self.libreoffice_path,
            '--headless',
            '--convert-to', 'docx',
            '--outdir', str(output_dir),
            str(doc_path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120  # 2 minute timeout
            )
            
            if result.returncode != 0:
                return False, f"LibreOffice error: {result.stderr}"
            
            # Find output file
            output_name = doc_path.stem + '.docx'
            output_path = output_dir / output_name
            
            if output_path.exists():
                return True, str(output_path)
            else:
                return False, "Conversion completed but output file not found"
                
        except subprocess.TimeoutExpired:
            return False, "Conversion timeout (120s)"
        except Exception as e:
            return False, f"Conversion failed: {str(e)}"
    
    def convert_to_temp(self, doc_path: str) -> Tuple[bool, str]:
        """Convert .doc to .docx in a temp directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            success, result = self.convert(doc_path, tmpdir)
            if success:
                # Copy to permanent location next to original
                doc_path = Path(doc_path)
                perm_output = doc_path.parent / (doc_path.stem + '.docx')
                shutil.copy2(result, perm_output)
                return True, str(perm_output)
            return False, result


# Fallback: python-docx can sometimes read .doc (limited)
def try_python_docx_fallback(doc_path: str) -> Tuple[bool, str]:
    """Try to read .doc with python-docx (very limited support)."""
    try:
        from docx import Document
        doc = Document(doc_path)
        # If we can read it, save as .docx
        output_path = str(Path(doc_path).with_suffix('.docx'))
        doc.save(output_path)
        return True, output_path
    except Exception:
        return False, "python-docx cannot read this .doc format"


def convert_doc_to_docx(doc_path: str, output_dir: Optional[str] = None) -> Tuple[bool, str]:
    """
    Main conversion function with fallback.
    
    Priority:
    1. LibreOffice headless (best fidelity)
    2. python-docx fallback (limited)
    """
    converter = WordConverter()
    
    # Try LibreOffice first
    if converter.is_available():
        success, result = converter.convert(doc_path, output_dir)
        if success:
            return True, result
    
    # Fallback
    return try_python_docx_fallback(doc_path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        success, result = convert_doc_to_docx(sys.argv[1])
        if success:
            print(f"✅ Converted: {result}")
        else:
            print(f"❌ Failed: {result}")
    else:
        print("Usage: python word_converter.py <doc_file>")