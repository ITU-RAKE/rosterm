from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QPainter, QPainterPath, QColor, QPen, QBrush

class CustomCheckbox(QWidget):
    """
    A custom checkbox widget drawn from scratch to avoid QCheckBox styling issues.
    """
    toggled = pyqtSignal(bool)
    
    def __init__(self, text="", parent=None, checked=False, is_radio=False):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._checked = checked
        self._text = text
        self._is_radio = is_radio
        self._hover = False
        
        # Dimensions
        self._indicator_size = 18
        self._spacing = 8
        
        # Colors (default dark theme)
        self._color_cyan = QColor("#06b6d4")
        self._color_cyan_hover = QColor("#0891b2")
        self._color_text = QColor("#cbd5e1")
        
        self.setFixedHeight(30)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        
        # Calculate width
        self._update_width()
        
    def _update_width(self):
        from PyQt6.QtGui import QFontMetrics
        fm = QFontMetrics(self.font())
        text_width = fm.horizontalAdvance(self._text)
        self.setFixedWidth(self._indicator_size + self._spacing + text_width + 10)
        
    def isChecked(self):
        return self._checked
        
    def setChecked(self, checked):
        if self._checked != checked:
            self._checked = checked
            self.toggled.emit(checked)
            self.update()
            
    def set_colors(self, theme='dark'):
        if theme == 'light':
            self._color_text = QColor("#334155")
        else:
            self._color_text = QColor("#cbd5e1")
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self._is_radio:
                if not self._checked:
                    self.setChecked(True)
            else:
                self.setChecked(not self._checked)
            
    def enterEvent(self, event):
        self._hover = True
        self.update()
        
    def leaveEvent(self, event):
        self._hover = False
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Determine colors
        border_color = self._color_cyan_hover if self._hover else self._color_cyan
        
        # Draw Indicator (Left side)
        # Shift x by 1 to accommodate 2px stroke width (1px outside)
        indicator_rect = QRectF(1, (self.height() - self._indicator_size) / 2, 
                                self._indicator_size, self._indicator_size)
        
        path = QPainterPath()
        path.addEllipse(indicator_rect)
        
        if self._checked:
            # Draw solid cyan circle
            painter.fillPath(path, border_color)
            
        else:
            # Draw ring (hollow)
            pen = QPen(border_color, 2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            
        # Draw Text
        if self._text:
            text_rect = QRectF(self._indicator_size + self._spacing, 0, 
                               self.width() - (self._indicator_size + self._spacing), self.height())
            
            painter.setPen(self._color_text)
            painter.setFont(self.font())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._text)
