from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPainter, QColor

class GridIcon(QWidget):
    """Custom 3x3 rounded dots grid icon"""
    
    def __init__(self, size=24, color="#06b6d4", parent=None):
        super().__init__(parent)
        self.icon_size = size
        self.dot_color = QColor(color)
        self.setFixedSize(size, size)
        
        # Transparent background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Calculate dot size and spacing (medium dots)
        dot_radius = self.icon_size / 10.5  # Medium size dots
        spacing = self.icon_size / 3  # Space between dots
        
        # Draw 3x3 grid of rounded dots
        for row in range(3):
            for col in range(3):
                x = col * spacing + spacing / 2
                y = row * spacing + spacing / 2
                
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(self.dot_color)
                painter.drawEllipse(int(x - dot_radius), int(y - dot_radius), 
                                   int(dot_radius * 2), int(dot_radius * 2))
