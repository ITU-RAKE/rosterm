from PyQt6.QtWidgets import QTabWidget, QWidget, QTabBar, QToolButton, QPushButton, QInputDialog
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QRect, QPoint, QTimer
from PyQt6.QtGui import QIcon, QAction, QColor, QPainter, QPen

import os

class TabCloseButton(QPushButton):
    """Manual close button that bypasses CSS engine for styling."""
    def __init__(self, parent=None, theme='dark'):
        super().__init__(parent)
        self.setFixedSize(22, 32) # Height increased to match taller tabs
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme = theme
        self.hovered = False
        self.setStyleSheet("background: transparent; border: none; padding: 0px; margin: 0px;")
        
    def enterEvent(self, event):
        self.hovered = True
        self.update()
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        self.hovered = False
        self.update()
        super().leaveEvent(event)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        
        # 16x16 area, vertically centered
        side = 16
        rect = QRect(
            2, # Centered horizontally (22-16)/2
            (self.height() - side) // 2, # Centered vertically
            side, side
        )
        
        if self.hovered:
            # Softer red from settings
            painter.setBrush(QColor("#ef4444")) 
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(rect)
            painter.setPen(QColor("white"))
        else:
            # Subtle color when not hovered
            color = QColor("#94a3b8") if self.theme == 'dark' else QColor("#64748b")
            painter.setPen(color)
            
        font = painter.font()
        font.setBold(True)
        font.setPointSize(10) # Slightly larger for better visibility
        painter.setFont(font)
        
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "✕")

class BrowserTabBar(QTabBar):
    """
    Custom TabBar to control tab sizing (small '+' tab).
    """
    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        # If it's the last tab (the '+' tab), make it small and square-ish
        if index == self.count() - 1:
            # Increase slightly in case padding applies, but try to keep it reasonable
            return QSize(50, size.height()) # Icon size + padding
        else:
            # Standard tabs - use natural size hint to prevent clipping
            return size

    def mouseDoubleClickEvent(self, event):
        """Rename tab on double click."""
        index = self.tabAt(event.position().toPoint())
        if index != -1 and index != self.count() - 1:
            old_text = self.tabText(index)
            
            # Use our custom dialog
            from widgets.rename_dialog import RenameTabDialog
            
            # Determine current theme from parent tab widget
            current_theme = getattr(self.parent(), 'theme', 'dark')
            
            dialog = RenameTabDialog(self, current_name=old_text, theme=current_theme)
            if dialog.exec():
                new_text = dialog.get_new_name()
                if new_text:
                    self.setTabText(index, new_text)
        super().mouseDoubleClickEvent(event)

class BrowserTabWidget(QTabWidget):
    """
    Chromium-style tab widget for managing multiple terminal workspaces.
    Uses a fixed '+' tab at the end for adding new tabs.
    """
    add_tab_clicked = pyqtSignal()
    
    def __init__(self, parent=None, theme='dark'):
        super().__init__(parent)
        self.setDocumentMode(True)
        self.setMovable(True)
        # Use Custom TabBar
        self.tab_bar = BrowserTabBar(self)
        self.setTabBar(self.tab_bar)
        
        self.theme = theme
        self.set_theme(theme)
        
        # Add the fixed "+" tab initially
        self.plus_tab_widget = QWidget()
        super().addTab(self.plus_tab_widget, "+")
        
        # Remove close button from the + tab
        self._set_plus_tab_properties()
        
        # Connect signals
        self.currentChanged.connect(self._handle_tab_change)
        self.tabBar().tabBarClicked.connect(self._handle_tab_click)

    def set_theme(self, theme='dark'):
        self.theme = theme
        
        if theme == 'light':
            bg_base = "#e2e8f0"      # Header strip color from settings
            bg_pane = "#ffffff"      # Main bg from settings
            header_color = "#e2e8f0"
            text_active = "#334155"
            text_inactive = "#64748b"
            hover_bg = "rgba(0, 0, 0, 0.05)"
        else:
            bg_base = "#0f172a"      # Header strip color from settings
            bg_pane = "#1e293b"      # Main bg from settings
            header_color = "#0f172a"
            text_active = "#f8fafc"
            text_inactive = "#94a3b8"
            hover_bg = "rgba(255, 255, 255, 0.05)"
            
        self.setStyleSheet(f"""
            QTabWidget {{
                background: transparent;
                border: none;
            }}
            
            QTabWidget::pane {{
                border: none;
                background: transparent;
            }}
            
            QTabWidget::tab-bar {{
                left: 8px;
            }}
            
            QTabBar {{
                qproperty-drawBase: 0;
                background: {bg_base};
                border-bottom: 2px solid {bg_pane}; /* Match active tab color */
            }}
            
            QTabBar::tab {{
                background: transparent;
                color: {text_inactive};
                border-top-left-radius: 0px;
                border-top-right-radius: 0px;
                padding: 10px 20px 10px 20px;
                margin-top: 0px;
                margin-right: 4px;
                border: none;
                font-size: 11px;
                margin-bottom: -2px; /* Standard overlap */
            }}
            
            QTabBar::tab:last {{
                padding: 12px 16px 8px 16px; /* Shift text down via padding instead of margin */
                background: transparent;
                font-size: 15px;
                font-weight: bold;
                margin-top: 0px; /* Fill top gap */
                margin-bottom: -2px; /* Standard overlap */
            }}

            QTabBar::tab:selected {{
                background: {bg_pane};
                color: {text_active};
                font-weight: bold;
                border-top-left-radius: 0px;
                border-top-right-radius: 0px;
                margin-top: 0px;
                margin-bottom: -2px;
            }}
            
            QTabBar::tab:!selected:hover {{
                background: {hover_bg};
                color: {text_active};
            }}
        """)
        self._set_plus_tab_properties()

    def _set_plus_tab_properties(self):
        count = self.count()
        bar = self.tabBar()
        for i in range(count):
            if i == count - 1:
                # Plus tab: No button
                bar.setTabButton(i, QTabBar.ButtonPosition.RightSide, None)
                bar.setTabButton(i, QTabBar.ButtonPosition.LeftSide, None)
                self.setTabEnabled(i, True)
            else:
                # Normal tab: Use our custom high-fidelity button
                # Bypassing the native close button engine completely
                btn = TabCloseButton(theme=self.theme)
                btn.clicked.connect(lambda checked, idx=i: self.tabCloseRequested.emit(idx))
                bar.setTabButton(i, QTabBar.ButtonPosition.RightSide, btn)

    def _handle_tab_click(self, index):
        if index == self.count() - 1:
            self.add_tab_clicked.emit()

    def _handle_tab_change(self, index):
        pass 

    def addTab(self, widget, label):
        if widget == getattr(self, 'plus_tab_widget', None):
             return super().addTab(widget, label)
        
        count = self.count()
        if count > 0:
            index = self.insertTab(count - 1, widget, label)
            self.setCurrentIndex(index)
            return index
        else:
            return super().addTab(widget, label)

    def insertTab(self, index, widget, label):
        count = self.count()
        if index >= count - 1 and count > 0:
            index = count - 1
            
        idx = super().insertTab(index, widget, label)
        self._set_plus_tab_properties()
        return idx
        
    def removeTab(self, index):
        if index == self.count() - 1:
            return 
        super().removeTab(index)
        self._set_plus_tab_properties()
        
    def tabInserted(self, index):
        self._set_plus_tab_properties()
        
    def tabRemoved(self, index):
        self._set_plus_tab_properties()