# -*- coding: utf-8 -*-
"""
Help Panel - Hướng dẫn sử dụng ứng dụng HTST
"""
import logging
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTextEdit, QFrame,
    QScrollArea
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

logger = logging.getLogger('htst.ui.help')


class HelpPanel(QWidget):
    """Panel hướng dẫn sử dụng"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        logger.info("HelpPanel initialized")

    def init_ui(self):
        """Initialize UI components"""
        layout = QVBoxLayout()
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # Title
        title_label = QLabel("Hướng dẫn sử dụng")
        title_label.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #1e40af;
            margin-bottom: 10px;
        """)
        layout.addWidget(title_label)

        # Scrollable content area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # Content widget
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(15)

        # Section 1: Giới thiệu
        content_layout.addWidget(self._create_section(
            "Giới thiệu",
            "HTST (Hỗ Trợ Soạn Thảo Văn Bản) là công cụ giúp bạn:\n\n"
            "• Quản lý hồ sơ công việc hành chính\n"
            "• Lưu trữ và quản lý mẫu văn bản Word\n"
            "• Tự động điền thông tin vào mẫu văn bản\n"
            "• Xuất văn bản hoàn chỉnh chỉ với vài cú click"
        ))

        # Section 2: Hồ sơ công việc
        content_layout.addWidget(self._create_section(
            "Hồ sơ công việc",
            "Cách tạo và quản lý hồ sơ:\n\n"
            "1. Nhấn nút \"Tạo hồ sơ mới\" ở góc trên bên phải\n"
            "2. Nhập tên công việc, năm và nguồn kinh phí\n"
            "3. Chọn quy trình phù hợp hoặc tạo quy trình mới\n"
            "4. Lưu hồ sơ và bắt đầu thực hiện các bước\n\n"
            "Mỗi hồ sơ có thể chứa nhiều văn bản theo quy trình đã định."
        ))

        # Section 3: Kho mẫu
        content_layout.addWidget(self._create_section(
            "Kho mẫu văn bản",
            "Quản lý các mẫu Word:\n\n"
            "• Nạp mẫu mới: Nhấn \"Nạp mẫu mới\", chọn file Word (.docx)\n"
            "• Hệ thống tự động quét các biến dạng {{tên_biến}}\n"
            "• Cấu hình biến: Đặt nhãn, kiểu dữ liệu, giá trị mặc định\n"
            "• Xem chi tiết: Nhấp đúp vào mẫu để xem thông tin\n\n"
            "Biến trong mẫu được xác định bằng dấu ngoặc kép kép: {{ten_bien}}"
        ))

        # Section 4: Quy trình
        content_layout.addWidget(self._create_section(
            "Quy trình văn bản",
            "Tổ chức các bước trong hồ sơ:\n\n"
            "1. Tạo quy trình mới hoặc chọn quy trình có sẵn\n"
            "2. Thêm các bước theo thứ tự thực hiện\n"
            "3. Gán mẫu văn bản cho từng bước\n"
            "4. Áp dụng quy trình cho hồ sơ\n\n"
            "Các bước sẽ được đánh số thứ tự và có thể tái sử dụng."
        ))

        # Section 5: Danh mục dữ liệu
        content_layout.addWidget(self._create_section(
            "Danh mục dữ liệu dùng chung",
            "Quản lý dữ liệu dùng chung giữa các văn bản:\n\n"
            "• Đơn vị: Tên cơ quan, đơn vị chủ quản\n"
            "• Lãnh đạo: Họ tên, chức vụ người ký\n"
            "• Hàng hóa/Dịch vụ: Tên, đơn vị tính, đơn giá\n"
            "• Căn cứ pháp lý: Số văn bản, ngày ban hành\n\n"
            "Dữ liệu nhập một lần có thể dùng lại ở nhiều nơi."
        ))

        # Section 6: Sao lưu
        content_layout.addWidget(self._create_section(
            "Sao lưu và khôi phục",
            "Bảo vệ dữ liệu của bạn:\n\n"
            "• Tự động sao lưu: Ứng dụng tự tạo backup hàng ngày\n"
            "• Sao lưu thủ công: Nhấn \"Sao lưu ngay\" để lưu backup ngay\n"
            "• Khôi phục: Chọn file backup để khôi phục dữ liệu\n"
            "• Vị trí lưu: C:\\Users\\...\\AppData\\Roaming\\HTST\\backups\n\n"
            "Khuyến nghị nên sao lưu trước khi thay đổi lớn."
        ))

        # Section 7: Mẹo sử dụng
        content_layout.addWidget(self._create_section(
            "Mẹo sử dụng",
            "Một số lưu ý quan trọng:\n\n"
            "✓ Sử dụng biến dạng {{ten_bien}} trong mẫu Word\n"
            "✓ Kiểm tra kỹ thông tin trước khi xuất văn bản\n"
            "✓ Đặt tên mẫu rõ ràng, dễ tìm kiếm\n"
            "✓ Nhóm các mẫu theo danh mục phù hợp\n"
            "✓ Cập nhật danh mục đơn vị thường xuyên\n"
            "✓ Sao lưu định kỳ để tránh mất dữ liệu"
        ))

        content_layout.addStretch()

        scroll_area.setWidget(content_widget)
        layout.addWidget(scroll_area)

        self.setLayout(layout)

    def _create_section(self, title: str, content: str) -> QFrame:
        """Create a styled section with title and content"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 15px;
            }
        """)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 15, 15, 15)

        # Section title
        titleLabel = QLabel(title)
        titleLabel.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #1e40af;
            margin-bottom: 10px;
        """)
        layout.addWidget(titleLabel)

        # Section content
        contentLabel = QLabel(content)
        contentLabel.setStyleSheet("font-size: 14px; color: #334155;")
        contentLabel.setWordWrap(True)
        layout.addWidget(contentLabel)

        return frame
