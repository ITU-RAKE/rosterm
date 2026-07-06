from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QPainterPath
import qtawesome as qta

class ThemeSwitch(QWidget):
    """
    Custom animated theme toggle switch (Sun/Moon).
    Visuals based on user reference: Capsule shape, sliding knob.
    """
    toggled = pyqtSignal(bool)  # True = Light(Sun), False = Dark(Moon)

    def __init__(self, parent=None, width=54, height=28):
        super().__init__(parent)
        self.setFixedSize(width, height)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # State
        self._is_sun = False  # Default to Moon (Dark mode)
        self._knob_position = 1.0 # 1.0 = Right (Moon - Dark Mode)
        
        # Animation
        self._anim = QPropertyAnimation(self, b"knobPosition", self)
        self._anim.setDuration(300)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBounce)
        
        # Colors (Dark Mode Theme)
        self.bg_color = QColor("#1e293b") # Dark slate background
        self.border_color = QColor("#06b6d4") # Cyan border (Changed from Green)
        
        # Knob Colors
        self.knob_color_sun = QColor("#f59e0b") # Orange for Sun
        self.knob_color_moon = QColor("#334155") # Darker slate for Moon knob
        
        # Load Icons
        self.icon_sun = qta.icon('fa5s.sun', color='#64748b') # Dimmed sun
        self.icon_moon = qta.icon('fa5s.moon', color='white') # Bright moon
        
    @pyqtProperty(float)
    def knobPosition(self):
        return self._knob_position
        
    @knobPosition.setter
    def knobPosition(self, pos):
        self._knob_position = pos
        self.update()
        
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle()
        super().mouseReleaseEvent(event)
        
    def toggle(self):
        self._is_sun = not self._is_sun
        
        # Animate knob
        end_val = 0.0 if self._is_sun else 1.0
        self._anim.setStartValue(self._knob_position)
        self._anim.setEndValue(end_val)
        self._anim.start()
        
        self.toggled.emit(self._is_sun)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Dynamic Colors based on position
        if self._knob_position < 0.5:
             # Light Mode colors (Sun)
             current_bg = QColor("#f1f5f9") # Light Slate
             current_border = QColor("#f59e0b") # Orange Border
        else:
             # Dark Mode colors (Moon)
             current_bg = self.bg_color
             current_border = self.border_color
        
        w, h = self.width(), self.height()
        
        # 1. Draw Track (Background with Dynamic Border)
        track_path = QPainterPath()
        # Adjust for border width (2px)
        border_w = 2
        rect_w = w - border_w
        rect_h = h - border_w
        track_path.addRoundedRect(border_w/2, border_w/2, rect_w, rect_h, rect_h/2, rect_h/2)
        
        # Fill Bg
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(current_bg)
        p.drawPath(track_path)
        
        # Draw Border
        pen = QPen(current_border)
        pen.setWidth(2)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(track_path)
        
        # 2. Draw Static Icons on Background
        padding = 4
        knob_size = h - (padding * 2)
        
        # Sun Icon (Left)
        sun_x = padding + (knob_size - 14)/2
        icon_y = (h - 14)/2
        qta.icon('fa5s.sun', color='#475569').paint(p, int(sun_x), int(icon_y), 14, 14)
        
        # Moon Icon (Right)
        moon_x = w - padding - knob_size + (knob_size - 14)/2
        if self._knob_position < 0.5: # Visible when knob is left (Sun mode)
             qta.icon('fa5s.moon', color='#64748b').paint(p, int(moon_x), int(icon_y), 14, 14)
        
        # 3. Draw Knob
        p.setPen(Qt.PenStyle.NoPen)
        
        # Calculate knob position
        travel_dist = w - (padding * 2) - knob_size
        knob_x = padding + (travel_dist * self._knob_position)
        knob_y = padding
        
        # Knob Color Logic
        if self._knob_position < 0.5:
            p.setBrush(self.knob_color_sun) # Sun Mode Knob
        else:
            p.setBrush(self.knob_color_moon) # Dark Mode Knob
            
        p.drawEllipse(int(knob_x), int(knob_y), int(knob_size), int(knob_size))
        
        # 4. Draw Active Icon ON the Knob
        icon_rect = int(knob_size * 0.6)
        icon_offset = (knob_size - icon_rect) / 2
        
        if self._knob_position < 0.3: # Sun Mode
             qta.icon('fa5s.sun', color='white').paint(p, int(knob_x + icon_offset), int(knob_y + icon_offset), icon_rect, icon_rect)
        elif self._knob_position > 0.7: # Moon Mode
             qta.icon('fa5s.moon', color='white').paint(p, int(knob_x + icon_offset), int(knob_y + icon_offset), icon_rect, icon_rect)
