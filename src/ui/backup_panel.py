# -*- coding: utf-8 -*-
"""
Backup Panel - Quản lý sao lưu và khôi phục
"""
import logging
from pathlib import Path
import zipfile
import shutil
from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QDialog,
    QFormLayout, QFileDialog, QListWidget,
    QListWidgetItem, QGroupBox, QLineEdit,
    QProgressBar
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon

from config import DATA_DIR, BACKUPS_DIR, CONFIG
from db import get_all_dossiers, get_workflows, get_templates, get_catalog_types

logger = logging.getLogger('htst.ui.backup')


class BackupWorker(QThread):
    """Worker thread for backup/restore operations"""
    progress = Signal(str)
    finished = Signal(bool, str)
    
    def __init__(self, operation: str, source: Path = None, target: Path = None):
        super().__init__()
        self.operation = operation
        self.source = source or DATA_DIR
        self.target = target
    
    def run(self):
        """Execute backup or restore operation"""
        try:
            self.progress.emit("Đang chuẩn bị...")
            
            if self.operation == 'backup':
                self._do_backup()
            elif self.operation == 'restore':
                self._do_restore()
                
            self.finished.emit(True, "Hoàn thành")
            
        except Exception as e:
            logger.error(f"Backup/Restore error: {e}")
            self.finished.emit(False, str(e))
    
    def _do_backup(self):
        """Create backup ZIP file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"htst_backup_{timestamp}.zip"
        backup_path = self.target or (BACKUPS_DIR / backup_filename)
        
        self.progress.emit(f"Đang sao lưu vào {backup_path.name}...")
        
        with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add database
            db_path = DATA_DIR / "database.sqlite"
            if db_path.exists():
                self.progress.emit("Đang thêm database...")
                zipf.write(db_path, "database.sqlite")
            
            # Add templates folder
            templates_dir = DATA_DIR / "templates"
            if templates_dir.exists():
                self.progress.emit("Đang thêm templates...")
                for template in templates_dir.rglob('*'):
                    if template.is_file():
                        arcname = f"templates/{template.relative_to(templates_dir)}"
                        zipf.write(template, arcname)
            
            # Add outputs folder
            outputs_dir = DATA_DIR / "outputs"
            if outputs_dir.exists():
                self.progress.emit("Đang thêm outputs...")
                for output in outputs_dir.rglob('*'):
                    if output.is_file():
                        arcname = f"outputs/{output.relative_to(outputs_dir)}"
                        zipf.write(output, arcname)
            
            self.progress.emit("Đã hoàn tất sao lưu!")
    
    def _do_restore(self):
        """Restore from backup ZIP file"""
        self.progress.emit("Đang giải nén backup...")
        
        # Create backup of current state
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        emergency_backup = BACKUPS_DIR / f"emergency_backup_{timestamp}.zip"
        
        self.progress.emit("Đang tạo bản sao phòng紧急情况...")
        
        with zipfile.ZipFile(self.source, 'r') as zip_ref:
            # Extract to temporary location first
            temp_extract = DATA_DIR / "_temp_restore"
            temp_extract.mkdir(exist_ok=True)
            
            zip_ref.extractall(temp_extract)
            
            # Move contents to proper locations
            self.progress.emit("Đang khôi phục dữ liệu...")
            
            # Restore database
            db_source = temp_extract / "database.sqlite"
            db_target = DATA_DIR / "database.sqlite"
            
            if db_source.exists():
                if db_target.exists():
                    # Create emergency backup before overwrite
                    shutil.copy2(db_target, emergency_backup)
                shutil.copy2(db_source, db_target)
            
            # Restore templates
            templates_source = temp_extract / "templates"
            templates_target = DATA_DIR / "templates"
            if templates_source.exists():
                if templates_target.exists():
                    shutil.rmtree(templates_target)
                shutil.copytree(templates_source, templates_target)
            
            # Clean up temp
            shutil.rmtree(temp_extract)
            
            self.progress.emit("Khôi phục hoàn tất!")


class BackupPanel(QWidget):
    """Panel quản lý sao lưu và khôi phục"""
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_window = parent
        self.worker = None
        self.init_ui()
        
        logger.info("BackupPanel initialized")

    def init_ui(self):
        """Initialize the UI components"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        self.setLayout(layout)
        
        # Title
        title_label = QLabel("Sao lưu và Khôi phục")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # Description
        desc_label = QLabel("""
            <p>Sao lưu toàn bộ dữ liệu sang file ZIP để mang đi máy khác hoặc phòng khi mất dữ liệu.</p>
            <p>Khôi phục dữ liệu từ file ZIP đã sao lưu trước đó.</p>
        """)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # Action buttons
        action_layout = QHBoxLayout()
        
        self.backup_button = QPushButton("💾 Sao lưu dữ liệu")
        self.backup_button.setIcon(QIcon(":/icons/download.png"))
        self.backup_button.clicked.connect(self.create_backup)
        self.backup_button.setMinimumHeight(45)
        
        self.restore_button = QPushButton("📂 Khôi phục dữ liệu")
        self.restore_button.setIcon(QIcon(":/icons/upload.png"))
        self.restore_button.clicked.connect(self.restore_backup)
        self.restore_button.setMinimumHeight(45)
        
        action_layout.addWidget(self.backup_button)
        action_layout.addWidget(self.restore_button)
        
        layout.addLayout(action_layout)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Status label
        self.status_label = QLabel("Sẵn sàng")
        self.status_label.setStyleSheet("color: #666;")
        layout.addWidget(self.status_label)
        
        # Spacer
        layout.addStretch()
        
        # Recent backups section
        backup_group = QGroupBox("Các lần sao lưu gần đây")
        backup_layout = QVBoxLayout()
        
        self.backups_list = QListWidget()
        backup_layout.addWidget(self.backups_list)
        
        self.refresh_backups()
        
        backup_group.setLayout(backup_layout)
        layout.addWidget(backup_group)
        
        # Buttons for selected backup
        backup_actions = QHBoxLayout()
        
        self.restore_selected_button = QPushButton("Khôi phục đã chọn")
        self.restore_selected_button.clicked.connect(self.restore_selected)
        self.restore_selected_button.setEnabled(False)
        
        self.delete_selected_button = QPushButton("Xóa đã chọn")
        self.delete_selected_button.clicked.connect(self.delete_selected_backup)
        self.delete_selected_button.setEnabled(False)
        
        backup_actions.addWidget(self.restore_selected_button)
        backup_actions.addWidget(self.delete_selected_button)
        backup_actions.addStretch()
        
        layout.addLayout(backup_actions)

    def refresh_backups(self):
        """Refresh list of existing backups"""
        self.backups_list.clear()
        
        if not BACKUPS_DIR.exists():
            return
        
        backup_files = sorted(BACKUPS_DIR.glob("*.zip"), reverse=True)
        
        for backup_file in backup_files:
            size_mb = backup_file.stat().st_size / (1024 * 1024)
            modified = datetime.fromtimestamp(backup_file.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
            item_text = f"{backup_file.name} ({size_mb:.1f} MB) - {modified}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, str(backup_file))
            self.backups_list.addItem(item)
        
        # Connect selection change
        self.backups_list.currentItemChanged.connect(self.on_backup_selected)

    def on_backup_selected(self, current: QListWidgetItem, previous: QListWidgetItem):
        """Handle backup selection change"""
        if current:
            self.restore_selected_button.setEnabled(True)
            self.delete_selected_button.setEnabled(True)
        else:
            self.restore_selected_button.setEnabled(False)
            self.delete_selected_button.setEnabled(False)

    def create_backup(self):
        """Start backup operation"""
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Cảnh báo", "Đang có thao tác sao lưu đang chạy!")
            return
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Đang tạo bản sao lưu...")
        
        self.worker = BackupWorker('backup')
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.backup_finished)
        self.worker.start()

    def restore_backup(self):
        """Start restore operation"""
        selected_item = self.backups_list.selectedItems()
        if not selected_item:
            # Open file dialog to select backup file
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Chọn file backup", str(BACKUPS_DIR), "ZIP Files (*.zip)"
            )
            if not file_path:
                return
        else:
            file_path = selected_item[0].data(Qt.UserRole)
        
        # Confirm restore
        reply = QMessageBox.question(
            self, "Xác nhận khôi phục",
            "Việc khôi phục sẽ ghi đè lên dữ liệu hiện tại.\n\n"
            "Bạn có chắc chắn muốn tiếp tục?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Cảnh báo", "Đang có thao tác đang chạy!")
            return
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Đang khôi phục dữ liệu...")
        
        self.worker = BackupWorker('restore', source=Path(file_path))
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.restore_finished)
        self.worker.start()

    def restore_selected(self):
        """Restore selected backup"""
        selected = self.backups_list.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn file backup cần khôi phục")
            return
        
        file_path = selected[0].data(Qt.UserRole)
        self.restore_backup(file_path=file_path)

    def delete_selected_backup(self):
        """Delete selected backup file"""
        selected = self.backups_list.selectedItems()
        if not selected:
            return
        
        backup_path = Path(selected[0].data(Qt.UserRole))
        
        reply = QMessageBox.question(
            self, "Xác nhận xóa",
            f"Bạn có chắc chắn muốn xóa file backup:\n{backup_path.name}",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            backup_path.unlink()
            self.refresh_backups()
            self.status_label.setText("Đã xóa backup")

    def update_progress(self, message: str):
        """Update progress status"""
        self.status_label.setText(message)
        
        # Update progress bar based on message
        if "chuẩn bị" in message.lower():
            self.progress_bar.setValue(10)
        elif "database" in message.lower():
            self.progress_bar.setValue(30)
        elif "templates" in message.lower():
            self.progress_bar.setValue(50)
        elif "outputs" in message.lower():
            self.progress_bar.setValue(70)
        elif "hoàn tất" in message.lower() or "khôi phục" in message.lower():
            self.progress_bar.setValue(100)

    def backup_finished(self, success: bool, message: str):
        """Handle backup completion"""
        self.progress_bar.setVisible(False)
        
        if success:
            self.status_label.setText(f"Sao lưu thành công: {message}")
            QMessageBox.information(self, "Thành công", 
                                   f"Sao lưu dữ liệu thành công!\n{message}")
            # Save backup path
            self.last_backup_path = message
            self.refresh_backups()
        else:
            self.status_label.setText(f"Lỗi: {message}")
            QMessageBox.critical(self, "Lỗi", f"Sao lưu không thành công:\n{message}")

    def restore_finished(self, success: bool, message: str):
        """Handle restore completion"""
        self.progress_bar.setVisible(False)
        
        if success:
            self.status_label.setText(f"Khôi phục thành công: {message}")
            QMessageBox.information(self, "Thành công", 
                                   f"Khôi phục dữ liệu thành công!\n"
                                   "Vui lòng khởi động lại ứng dụng.")
        else:
            self.status_label.setText(f"Lỗi: {message}")
            QMessageBox.critical(self, "Lỗi", f"Khôi phục không thành công:\n{message}")
