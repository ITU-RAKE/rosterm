from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel, QSpacerItem, QSizePolicy, QPushButton
from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QFont
from widgets.circle_button import CircleButton

class CustomTitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("custom_title_bar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)  # Required for CSS bg
        self.parent_window = parent
        self.setFixedHeight(40)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Never takes focus
        
        # Track drag position
        self.drag_position = QPoint()
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 0, 15, 0)
        layout.setSpacing(8)  # Butonlar arası boşluk

        # Spacer
        layout.addStretch(1)

        # 2. Başlık Yazısı (Ortada)
        self.title_label = QLabel("ROSTERM")
        title_font = QFont("Segoe UI", 12)
        if not title_font.exactMatch():
            title_font = QFont("Inter", 12)
            if not title_font.exactMatch():
                title_font = QFont("Sans-serif", 12)
        title_font.setWeight(QFont.Weight.DemiBold)
        self.title_label.setFont(title_font)
        self.title_label.setObjectName("title_text")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)
        
        # Spacer
        layout.addStretch(1)

        # 3. Window Controls (Right Side) - Order: Minimize, Maximize, Close
        # Küçült (Sarı)
        # Küçült (Sarı) -> Sidebar Color, Hover Yellow
        self.btn_minimize = CircleButton("#334155", "#ffb000", shape='triangle_down', size=12)
        self.btn_minimize.setStyleSheet(self.btn_minimize.styleSheet() + "margin-top: 8px;") 
        self.btn_minimize.clicked.connect(self.minimize_window)
        layout.addWidget(self.btn_minimize, 0, Qt.AlignmentFlag.AlignTop)

        # Büyüt (Yeşil) -> Sidebar Color, Hover Green
        self.btn_maximize = CircleButton("#334155", "#20a034", shape='square', size=12)
        self.btn_maximize.setStyleSheet(self.btn_maximize.styleSheet() + "margin-top: 8px;")
        self.btn_maximize.clicked.connect(self.maximize_restore_window)
        layout.addWidget(self.btn_maximize, 0, Qt.AlignmentFlag.AlignTop)

        # Kapat (Kırmızı) -> Sidebar Color
        self.btn_close = CircleButton("#334155", "#ef4444", size=12)
        self.btn_close.setStyleSheet(self.btn_close.styleSheet() + "margin-top: 8px;")
        self.btn_close.clicked.connect(self.close_window)
        layout.addWidget(self.btn_close, 0, Qt.AlignmentFlag.AlignTop)
    
    def minimize_window(self):
        if self.parent_window:
            self.parent_window.showMinimized()
    
    def maximize_restore_window(self):
        if self.parent_window:
            if self.parent_window.isMaximized():
                self.parent_window.showNormal()
            else:
                self.parent_window.showMaximized()
    
    def close_window(self):
        if self.parent_window:
            self.parent_window.close()
    
    # Dragging and resizing now handled by MainWindow's eventFilter for better frameless support.
    
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_restore_window()
