"""
Simple, robust terminal widget using PTY and pyte.
No scrollbar, no complexity - just a working terminal.
"""
import sys
import os
import pty
import struct
import fcntl
import termios
import pyte
from PyQt6.QtWidgets import QWidget, QScrollBar, QHBoxLayout, QMenu, QApplication
from PyQt6.QtCore import Qt, QSocketNotifier, QTimer, QRectF, QSize, pyqtSignal
from PyQt6.QtGui import QPainter, QFont, QColor, QFontMetrics, QKeyEvent, QPainterPath, QPixmap

# ... (rest of imports)
# ... (rest of imports)

class QtHistoryScreen(pyte.HistoryScreen):
    """Custom HistoryScreen to trigger repaint on title change."""
    def __init__(self, cols, rows, history=1000, widget=None):
        super().__init__(cols, rows, history=history)
        self.widget = widget

    def set_title(self, title):
        super().set_title(title)
        if self.widget:
            self.widget.update()

class TerminalWidget(QWidget):
    """Clean terminal widget with PTY and VT100 emulation."""
    
    # Signals for context menu actions
    split_horizontal_requested = pyqtSignal()
    split_vertical_requested = pyqtSignal()
    new_tab_requested = pyqtSignal()
    close_requested = pyqtSignal()
    
    def __init__(self, parent=None, command="/bin/bash"):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("terminal_widget")
        
        # Font
        self.font = QFont("Fira Code", 11)
        if not self.font.exactMatch():
            self.font = QFont("Monospace", 11)
        self.font.setStyleHint(QFont.StyleHint.Monospace)
        self._update_font_metrics()
        
        # Colors (Pure black bg, bright colors like gnome-terminal)
        # Colors (Default Dark)
        
        # Background image
        self.bg_pixmap = None
        self._opacity = 255  # 0-255 alpha for background
        
        # Terminal size
        self.cols = 80
        self.rows = 24
        self.header_height = 26 # Terminator style header
        self.scroll_pos = 0  
        
        # ScrollBar UI
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, self.header_height + 2, 4, 4) # Reduced bottom margin
        self.layout.setSpacing(0)
        
        self.scrollbar = QScrollBar(Qt.Orientation.Vertical)
        self.scrollbar.setMinimum(0)
        self.scrollbar.setMaximum(0)
        self.scrollbar.valueChanged.connect(self._on_scroll_changed)
        
        # Spacer to keep terminal text area clean
        self.layout.addStretch()
        self.layout.addWidget(self.scrollbar)

        # Selection
        self.selection_start = None # (row, col)
        self.selection_end = None   # (row, col)
        self.is_selecting = False
        
        # Pyte screen for VT100 emulation with history
        self.screen = QtHistoryScreen(self.cols, self.rows, history=1000, widget=self)
        self.stream = pyte.Stream(self.screen)
        
        # Fork PTY
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            # Child process - exec shell
            os.environ["TERM"] = "xterm-256color"
            os.execvp(command, [command])
            sys.exit(0)
        
        # Parent process - setup I/O
        self.notifier = QSocketNotifier(self.fd, QSocketNotifier.Type.Read, self)
        self.notifier.activated.connect(self._read_pty)
        
        # Cursor blink
        self.cursor_visible = True
        self.cursor_blink_enabled = True # Default On
        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self._toggle_cursor)
        
        # UI - ensure Tab never leaves this widget
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setTabOrder(self, self)  # Tab loops back to self
        
        # Initialize Theme (After UI setup)
        self.set_theme('dark')
    
    def focusNextPrevChild(self, next):
        """
        Override to prevent Qt from using Tab/Shift+Tab for focus navigation.
        This is called BEFORE keyPressEvent, so we block it here.
        Returns False to tell Qt: "I handled it, don't do focus navigation."
        """
        return False
    
    def _update_font_metrics(self):
        """Update character dimensions."""
        fm = QFontMetrics(self.font)
        self.char_width = fm.horizontalAdvance('W')
        self.char_height = fm.height()
        self.char_ascent = fm.ascent()
    
    def set_font_size(self, size):
        """Change font size."""
        self.font.setPointSize(size)
        self._update_font_metrics()
        self.resizeEvent(None)
    
    def _read_pty(self):
        """Read PTY output and update screen."""
        try:
            data = os.read(self.fd, 4096)
            if data:
                self.stream.feed(data.decode('utf-8', errors='ignore'))
                self._update_scrollbar()
                self.update()
            else:
                self.notifier.setEnabled(False)
                # PTY closed (e.g. 'exit' typed)
                self.close_requested.emit()
        except OSError:
            self.notifier.setEnabled(False)
            self.close_requested.emit()
    
    def _write_pty(self, data):
        """Write to PTY."""
        if self.fd:
            try:
                os.write(self.fd, data.encode('utf-8'))
            except OSError:
                pass
    
    def resizeEvent(self, event):
        """Handle resize."""
        w = self.width()
        h = self.height() - self.header_height # Subtract header
        
        new_cols = max(10, w // self.char_width)
        new_rows = max(5, h // self.char_height)
        
        if new_cols != self.cols or new_rows != self.rows:
            self.cols = new_cols
            self.rows = new_rows
            self.screen.resize(self.rows, self.cols)
            
            # Inform PTY
            if self.fd:
                try:
                    winsize = struct.pack("HHHH", self.rows, self.cols, 0, 0)
                    fcntl.ioctl(self.fd, termios.TIOCSWINSZ, winsize)
                except OSError:
                    pass
    

    def _get_buffer_line(self, row_idx):
        """Get line from screen buffer or history based on absolute row index."""
        # Use pyte internal buffer/history
        # This is complex because HistoryScreen wraps buffer
        if row_idx < len(self.screen.history.top):
            return self.screen.history.top[row_idx]
        
        offset = row_idx - len(self.screen.history.top)
        if 0 <= offset < self.rows:
            return self.screen.buffer[offset]
        
        return None

    def set_rounded_corner(self, enable):
        """Enable or disable the rounded bottom-right corner."""
        self.is_bottom_right = enable
        
        # Adjust bottom margin: 16px if rounded (to clear corner), 4px if square
        margin_bottom = 16 if enable else 4
        self.layout.setContentsMargins(0, self.header_height + 2, 4, margin_bottom)
        
        self.update()

    def paintEvent(self, event):
        """Render terminal with scrollback and selection."""
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(self.font)
        
        # Handle Background with optional rounded corner
        if getattr(self, 'is_bottom_right', False):
            path = QPainterPath()
            rect = QRectF(self.rect())
            radius = 16.0 # Match Main Window Radius
            path.moveTo(rect.left(), rect.top())
            path.lineTo(rect.right(), rect.top())
            path.lineTo(rect.right(), rect.bottom() - radius)
            path.arcTo(rect.right() - radius * 2, rect.bottom() - radius * 2, radius * 2, radius * 2, 0, -90)
            path.lineTo(rect.left(), rect.bottom())
            path.lineTo(rect.left(), rect.top())
            p.setClipPath(path)
        
        # Fill background with opacity
        bg = QColor(self.bg_color)
        bg.setAlpha(self._opacity)
        p.fillRect(self.rect(), bg)
        
        # Draw background image (if set)
        if self.bg_pixmap and not self.bg_pixmap.isNull():
            scaled = self.bg_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            # Center the scaled image
            x_off = (scaled.width() - self.width()) // 2
            y_off = (scaled.height() - self.height()) // 2
            p.drawPixmap(0, 0, scaled, x_off, y_off, self.width(), self.height())
            # Semi-transparent overlay so text stays readable
            p.fillRect(self.rect(), QColor(0, 0, 0, 160))
        # --- Draw Header ---
        header_rect = QRectF(0, 0, self.width(), self.header_height)
        p.fillRect(header_rect, self.header_bg_color)
        
        # Title
        p.setPen(self.fg_color)
        # Use a slightly smaller font for title
        title_font = QFont(self.font)
        title_font.setPointSize(9) 
        title_font.setBold(True)
        p.setFont(title_font)
        
        # Title text (defaults to 'Terminal' if no title set in screen)
        title_text = f"  {self.screen.title if self.screen.title else 'Terminal'}"
        p.drawText(header_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title_text)
        
        # Restore font for terminal content
        p.setFont(self.font)

        # Calculate viewport
        total_lines = len(self.screen.history.top) + self.rows
        # scroll_pos = 0 means bottom of screen is total_lines - 1
        start_row = max(0, total_lines - self.rows - self.scroll_pos)
        
        # Render visible rows
        for i in range(self.rows):
            abs_row = start_row + i
            line = self._get_buffer_line(abs_row)
            if not line: continue
            
            y = (i * self.char_height) + self.header_height # Shift down by header
            
            for col, char in line.items():
                if col >= self.cols: continue
                
                x = col * self.char_width
                
                # Colors
                fg_color = self.ansi_colors.get(char.fg, self.fg_color)
                bg_color = self.ansi_colors.get(char.bg, self.bg_color)
                
                # Check Selection
                in_selection = False
                if self.selection_start and self.selection_end:
                    s = min(self.selection_start, self.selection_end)
                    e = max(self.selection_start, self.selection_end)
                    if s <= (abs_row, col) < e:
                        in_selection = True
                
                if in_selection:
                    bg_color = self.cursor_color # Use cyan highlight
                    fg_color = self.bg_color # Invert text in selection
                
                # Draw background
                if in_selection or (char.bg != 'default' and bg_color != self.bg_color):
                    p.fillRect(int(x), int(y), int(self.char_width), int(self.char_height), bg_color)
                
                # Draw char
                if char.data and char.data != ' ':
                    p.setPen(fg_color)
                    p.drawText(int(x), int(y + self.char_ascent), char.data)
        
        # Draw cursor ONLY if at bottom and focused
        if self.cursor_visible and self.hasFocus() and self.scroll_pos == 0:
            cx, cy = self.screen.cursor.x, self.screen.cursor.y
            if 0 <= cy < self.rows and 0 <= cx < self.cols:
                x, y = int(cx * self.char_width), int((cy * self.char_height) + self.header_height)
                w, h = int(self.char_width), int(self.char_height)
                if getattr(self, 'cursor_style', 0) == 0:
                    p.fillRect(x, y, w, h, self.cursor_color)
                elif self.cursor_style == 1:
                    p.fillRect(x, y, 2, h, self.cursor_color)
                elif self.cursor_style == 2:
                    p.fillRect(x, y + h - 2, w, 2, self.cursor_color)

    def _update_scrollbar(self):
        """Update scrollbar range based on history."""
        total_history = len(self.screen.history.top)
        self.scrollbar.setMaximum(total_history)
        # Update current value without triggering redundant signals if possible
        self.scrollbar.blockSignals(True)
        self.scrollbar.setValue(total_history - self.scroll_pos)
        self.scrollbar.blockSignals(False)

    def _on_scroll_changed(self, value):
        """Handle scrollbar movement."""
        total_history = len(self.screen.history.top)
        self.scroll_pos = total_history - value
        self.update()

    def wheelEvent(self, event):
        """Handle scrolling."""
        delta = event.angleDelta().y() // 120
        total_history = len(self.screen.history.top)
        
        new_pos = max(0, min(total_history, self.scroll_pos + (delta * 3)))
        if new_pos != self.scroll_pos:
            self.scroll_pos = new_pos
            self._update_scrollbar()
            self.update()
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Ignore clicks in header
            if event.position().y() < self.header_height:
                return

            col = int(event.position().x() // self.char_width)
            row_in_view = int((event.position().y() - self.header_height) // self.char_height)
            
            total_lines = len(self.screen.history.top) + self.rows
            abs_row = max(0, total_lines - self.rows - self.scroll_pos) + row_in_view
            
            self.selection_start = (abs_row, col)
            self.selection_end = (abs_row, col)
            self.is_selecting = True
            self.setFocus()
            self.update()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_selecting:
            col = int(event.position().x() // self.char_width)
            row_in_view = int((event.position().y() - self.header_height) // self.char_height)
            
            total_lines = len(self.screen.history.top) + self.rows
            abs_row = max(0, total_lines - self.rows - self.scroll_pos) + row_in_view
            
            self.selection_end = (abs_row, col)
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_selecting = False
        super().mouseReleaseEvent(event)

    def set_font_config(self, family, size):
        """Update font settings."""
        self.font = QFont(family, size)
        self.font.setStyleHint(QFont.StyleHint.Monospace)
        self._update_font_metrics()
        # Resize/Reflow might be needed if font size changes drastically
        # but for now we just repaint and update metrics
        self.update()
        
    def set_cursor_style(self, style_index):
        """Set cursor style: 0=Block, 1=I-Beam, 2=Underline."""
        self.cursor_style = style_index
        self.update()

    def set_cursor_blink(self, enabled):
        """Enable or disable cursor blinking."""
        self.cursor_blink_enabled = enabled
        if enabled:
            if self.hasFocus():
                self.blink_timer.start(500)
        else:
            self.blink_timer.stop()
            self.cursor_visible = True # Always visible when not blinking
        self.update()
    
    def keyPressEvent(self, event: QKeyEvent):
        """Handle keyboard input."""
        key = event.key()
        text = event.text()
        mods = event.modifiers()
        
        # Handle Tab FIRST - prevent ANY Qt processing
        if key == Qt.Key.Key_Tab and not (mods & Qt.KeyboardModifier.ControlModifier):
            self._write_pty("\t")
            event.accept()
            return  # STOP HERE - don't let Qt do anything
        
        seq = ""
        
        # Arrow keys
        if key == Qt.Key.Key_Up: seq = "\x1b[A"
        elif key == Qt.Key.Key_Down: seq = "\x1b[B"
        elif key == Qt.Key.Key_Right: seq = "\x1b[C"
        elif key == Qt.Key.Key_Left: seq = "\x1b[D"
        
        # Navigation
        elif key == Qt.Key.Key_Home: seq = "\x1b[H"
        elif key == Qt.Key.Key_End: seq = "\x1b[F"
        elif key == Qt.Key.Key_PageUp: seq = "\x1b[5~"
        elif key == Qt.Key.Key_PageDown: seq = "\x1b[6~"
        elif key == Qt.Key.Key_Delete: seq = "\x1b[3~"
        
        # Special
        elif key == Qt.Key.Key_Backspace: seq = "\x7f"
        elif key == Qt.Key.Key_Return or key == Qt.Key.Key_Enter: seq = "\r"
        elif key == Qt.Key.Key_Escape: seq = "\x1b"
        
        # Ctrl combinations (but NOT Ctrl+Tab - let main window handle it)
        elif mods & Qt.KeyboardModifier.ControlModifier:
            if key == Qt.Key.Key_Tab:
                # Don't handle Ctrl+Tab here - let it bubble up to main window
                event.ignore()
                return
            elif Qt.Key.Key_A <= key <= Qt.Key.Key_Z:
                seq = chr(key - Qt.Key.Key_A + 1)
        
        # Regular text
        elif text:
            seq = text
        
        if seq:
            self._write_pty(seq)
    
    def focusInEvent(self, event):
        """Start cursor blink."""
        if self.cursor_blink_enabled:
            self.blink_timer.start(500)
        self.cursor_visible = True
        super().focusInEvent(event)
    
    def focusOutEvent(self, event):
        """Stop cursor blink."""
        self.blink_timer.stop()
        self.cursor_visible = False # Hide cursor when lost focus (standard behavior)
        # But maybe keep it as outlined/hollow later? For now just hide or show static.
        # Actually most terminals show hollow cursor. Let's keep existing logic: hide.
        super().focusOutEvent(event)
    
    def _toggle_cursor(self):
        """Toggle cursor visibility."""
        if not self.cursor_blink_enabled:
            self.cursor_visible = True
            return
            
        self.cursor_visible = not self.cursor_visible
        self.update()

    def set_background_image(self, path):
        """Set or clear background image."""
        if path and os.path.isfile(path):
            self.bg_pixmap = QPixmap(path)
        else:
            self.bg_pixmap = None
        self.update()

    def set_opacity(self, percent):
        """Set background opacity (30-100%)."""
        self._opacity = int(percent * 255 / 100)
        self.update()

    def set_theme(self, theme='dark'):
        """Update terminal colors (Dark Mode Only)."""
        # Dark Mode (Original)
        self.bg_color = QColor("#000000")   ###Terminal arkaplanı BOZMA SİYAH KALSIN
        self.fg_color = QColor("#f8f8f2")
        self.header_bg_color = QColor("#020617") # Slate 950 (Matches top bar)
        self.cursor_color = QColor(0, 255, 0, 150)
        
        # ANSI color map for pyte (brighter green for prompts)
        self.ansi_colors = {
            'black': QColor("#000000"),
            'red': QColor("#ff5555"),
            'green': QColor("#00ff00"),      # Bright green like gnome-terminal
            'yellow': QColor("#ffff55"),
            'blue': QColor("#5555ff"),
            'magenta': QColor("#ff55ff"),
            'cyan': QColor("#55ffff"),
            'white': QColor("#ffffff"),
            'default': self.fg_color,
        }
        
        # Apply ScrollBar Styling (Dark Mode)
        handle_color = "#64748b"
        hover_color = "#06b6d4" # Cyan hover
        bg_scroll = "transparent"
        
        self.scrollbar.setFixedWidth(8) # Thinner like package manager
        self.scrollbar.setStyleSheet(f"""
            QScrollBar:vertical {{
                border: none;
                background: {bg_scroll};
                width: 8px;
                margin: 0px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {handle_color};
                min-height: 20px;
                border-radius: 4px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {hover_color};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
        """)
        self.update()
    
    def get_selected_text(self):
        """Extract text from current selection."""
        if not self.selection_start or not self.selection_end:
            return ""
        
        s = min(self.selection_start, self.selection_end)
        e = max(self.selection_start, self.selection_end)
        
        selected_text = []
        for row in range(s[0], e[0] + 1):
            line = self._get_buffer_line(row)
            if not line:
                continue
            
            # Determine column range for this row
            if row == s[0] and row == e[0]:
                start_col, end_col = s[1], e[1]
            elif row == s[0]:
                start_col, end_col = s[1], self.cols
            elif row == e[0]:
                start_col, end_col = 0, e[1]
            else:
                start_col, end_col = 0, self.cols
            
            # Extract characters
            row_text = ""
            for col in range(start_col, min(end_col, self.cols)):
                char = line.get(col)
                if char:
                    row_text += char.data if char.data else " "
                else:
                    row_text += " "
            
            selected_text.append(row_text.rstrip())
        
        return "\n".join(selected_text)
    
    def contextMenuEvent(self, event):
        """Show custom context menu on right-click."""
        menu = QMenu(self)
        
        # Check if there's selected text
        has_selection = bool(self.selection_start and self.selection_end and 
                           self.selection_start != self.selection_end)
        
        # Create actions
        copy_action = menu.addAction("Copy")
        copy_action.setEnabled(has_selection)
        
        paste_action = menu.addAction("Paste")
        
        menu.addSeparator()
        
        split_h_action = menu.addAction("Split Horizontally")
        split_v_action = menu.addAction("Split Vertically")
        
        menu.addSeparator()
        
        new_tab_action = menu.addAction("Open Tab")
        close_action = menu.addAction("Close")
        
        # Dark Theme Styling for Context Menu
        menu.setStyleSheet("""
            QMenu {
                background: #1e293b; /* Slate 800 */
                color: #f1f5f9; /* Slate 100 */
                border: 1px solid #334155; /* Slate 700 */
                border-radius: 4px; /* Matches app theme */
                padding: 0px;
                font-size: 11px; /* Compact but readable */
                font-family: 'Sans-serif'; /* App font */
            }
            QMenu::item {
                background: transparent;
                padding: 2px 16px 2px 8px; /* Ultra compact padding */
                border-radius: 2px;
                margin: 1px; /* Slight separation */
                height: 16px; /* Force height like Terminator */
            }
            QMenu::item:selected {
                background: #06b6d4; /* ROSTerm Cyan */
                color: #ffffff;
            }
            QMenu::item:disabled {
                color: #64748b;
            }
            QMenu::separator {
                height: 1px;
                background: #334155;
                margin: 1px 4px;
            }
        """)

        # Show menu and handle selection
        action = menu.exec(event.globalPos())
        
        if action == copy_action:
            text = self.get_selected_text()
            if text:
                clipboard = QApplication.clipboard()
                clipboard.setText(text)
        
        elif action == paste_action:
            clipboard = QApplication.clipboard()
            text = clipboard.text()
            if text:
                self._write_pty(text)
        
        elif action == split_h_action:
            self.split_horizontal_requested.emit()
        
        elif action == split_v_action:
            self.split_vertical_requested.emit()
        
        elif action == new_tab_action:
            self.new_tab_requested.emit()
        
        elif action == close_action:
            self.close_requested.emit()
