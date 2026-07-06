from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QHBoxLayout, QWidget)
from PyQt6.QtCore import Qt, QPoint, QRectF
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QPen, QMouseEvent, QFont

class RenameTabDialog(QDialog):
    """
    Custom frameless dialog for renaming tabs.
    Matches the "Settings" dialog aesthetic.
    """
    def __init__(self, parent=None, current_name="", theme='dark'):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(400, 200)
        self.theme = theme
        self._drag_pos = None

        # Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Header Title (No mac buttons needed for this simple dialog, just a clean title)
        header_layout = QHBoxLayout()
        self.title_label = QLabel("Rename Tab")
        title_font = QFont("Segoe UI", 12, QFont.Weight.Bold)
        self.title_label.setFont(title_font)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(self.title_label)
        layout.addLayout(header_layout)

        layout.addSpacing(10)

        # Content
        # Label
        self.info_label = QLabel("Enter new name for the terminal:")
        self.info_label.setFont(QFont("Segoe UI", 10))
        layout.addWidget(self.info_label)

        # Input
        self.input_field = QLineEdit(current_name)
        self.input_field.setPlaceholderText("Terminal Name")
        self.input_field.selectAll() # Select all text for easy replacement
        layout.addWidget(self.input_field)

        layout.addSpacing(10)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_save = QPushButton("Save")
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.clicked.connect(self.accept)
        # Default button behavior
        self.btn_save.setDefault(True)

        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_save)
        layout.addLayout(btn_layout)

        self.apply_styles()

    def get_new_name(self):
        return self.input_field.text().strip()

    def apply_styles(self):
        if self.theme == 'light':
            bg_color = "#ffffff"
            bg_input = "#f1f5f9"
            text_color = "#334155"
            border_color = "#cbd5e1"
            btn_bg = "#e2e8f0"
            btn_text = "#334155"
        else:
            bg_color = "#1e293b"
            bg_input = "#0f172a" 
            text_color = "#ffffff"
            border_color = "#475569"
            btn_bg = "#334155"
            btn_text = "#cbd5e1"
            
        accent = "#06b6d4"

        self.title_label.setStyleSheet(f"color: {text_color}; background: transparent;")
        self.info_label.setStyleSheet(f"color: {text_color}; background: transparent; opacity: 0.8;")

        input_style = f"""
            QLineEdit {{
                background-color: {bg_input};
                color: {text_color};
                border: 1px solid {border_color};
                border-radius: 8px;
                padding: 8px 12px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border: 1px solid {accent};
            }}
        """
        self.input_field.setStyleSheet(input_style)

        btn_style_base = f"""
            QPushButton {{
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: bold;
                font-family: 'Segoe UI', sans-serif;
                font-size: 12px;
            }}
        """
        
        self.btn_cancel.setStyleSheet(btn_style_base + f"""
            QPushButton {{
                background-color: transparent;
                color: {text_color};
                border: 1px solid {border_color};
            }}
            QPushButton:hover {{
                background-color: {bg_input};
            }}
        """)

        self.btn_save.setStyleSheet(btn_style_base + f"""
            QPushButton {{
                background-color: {accent};
                color: white;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #0891b2; /* slightly darker cyan */
            }}
        """)

    def paintEvent(self, event):
        """Draw rounded frameless window."""
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self.theme == 'light':
            bg_color = QColor("#ffffff")
            header_color = QColor("#e2e8f0")
            border_color = QColor("#cbd5e1")
        else:
            bg_color = QColor("#1e293b")
            header_color = QColor("#0f172a")
            border_color = QColor("#475569")

        rect = QRectF(self.rect())
        r = 16

        # Fill main bg
        path = QPainterPath()
        path.addRoundedRect(rect, r, r)
        p.fillPath(path, bg_color)

        # Draw Header Strip (Top 50px)
        header_height = 50
        header_path = QPainterPath()
        header_path.moveTo(0, header_height)
        header_path.lineTo(0, r)
        header_path.arcTo(0, 0, 2*r, 2*r, 180, -90)
        header_path.lineTo(rect.width() - r, 0)
        header_path.arcTo(rect.width() - 2*r, 0, 2*r, 2*r, 90, -90)
        header_path.lineTo(rect.width(), header_height)
        header_path.lineTo(0, header_height)
        p.fillPath(header_path, header_color)

        # Border
        pen = QPen(border_color, 1)
        p.setPen(pen)
        p.drawPath(path)

    # Drag logic
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            # Drop from header (50px for this dialog)
            if event.pos().y() < 50:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            else:
                self._drag_pos = None
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
