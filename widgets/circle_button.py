from PyQt6.QtWidgets import QPushButton, QSizePolicy
from PyQt6.QtCore import Qt, QSize, QRectF, QPointF
from PyQt6.QtGui import QPainter, QColor, QPainterPath, QBrush, QPen

class CircleButton(QPushButton):
    """
    Custom button for window controls with specific shapes.
    Supports: 'circle', 'square', 'triangle_down'.
    """
    def __init__(self, color, hover_color, shape='circle', size=12, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        self.default_color = QColor(color)
        self.hover_color = QColor(hover_color)
        self.current_color = self.default_color
        
        self.shape = shape
        self.size_val = size
        
        # Transparent background and enforce dimensions to override global QPushButton styles
        self.setStyleSheet(f"""
            background: transparent; 
            border: none; 
            min-width: {size}px; 
            max-width: {size}px; 
            min-height: {size}px; 
            max-height: {size}px;
            margin: 0px;
            padding: 0px;
        """)

    def enterEvent(self, event):
        self.current_color = self.hover_color
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.current_color = self.default_color
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        painter.setBrush(QBrush(self.current_color))
        
        # Calculate centered square to prevent distortion
        rect = QRectF(self.rect())
        side = min(rect.width(), rect.height())
        
        # Create a centered square rect
        draw_rect = QRectF(0, 0, side, side)
        draw_rect.moveCenter(rect.center())
        
        # Use draw_rect instead of rect for drawing
        if self.shape == 'circle':
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(draw_rect)
            
        elif self.shape == 'square':
            painter.setPen(Qt.PenStyle.NoPen)
            # Rounded square (radius ~2px)
            painter.drawRoundedRect(draw_rect, 2, 2)
            
        elif self.shape == 'triangle_down':
            # For triangle, we want rounded corners, so we use a path with a thick pen of the same color
            # to simulate rounded joins, or just use drawPath.
            
            # Make triangle smaller by insetting
            tri_rect = draw_rect.adjusted(1, 1, -1, -1) 
            
            path = QPainterPath()
            # Use tri_rect dimensions
            w = tri_rect.width()
            h = tri_rect.height()
            
            # Start position relative to tri_rect
            x0 = tri_rect.x()
            y0 = tri_rect.y()
            
            # Points for downward triangle
            # Adjust slightly to fit within rect with rounded corners if we use a pen
            # Points for downward triangle
            # Adjust slightly to fit within rect with rounded corners if we use a pen
            # Let's keep it simple first
            path.moveTo(x0, y0)           # Top Left
            path.lineTo(x0 + w, y0)       # Top Right
            path.lineTo(x0 + w/2, y0 + h) # Bottom Center
            path.closeSubpath()
            
            # Use RoundJoin to soften corners
            pen = QPen(self.current_color, 2) # Slightly thicker to round off corners
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            
            painter.drawPath(path)
