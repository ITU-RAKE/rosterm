"""
ROSTerm - Clean terminal application for ROS2 developers.
"""
import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QHBoxLayout, QSplitter, QMessageBox)
from PyQt6.QtCore import Qt, QPoint, QRect, QSize, QEvent, QRectF
from PyQt6.QtGui import QAction, QCursor, QMouseEvent, QColor, QPainter, QPainterPath, QPen

from widgets.terminal_widget import TerminalWidget
from widgets.tool_panel import ToolPanel
from widgets.title_bar import CustomTitleBar
from widgets.browser_tabs import BrowserTabWidget
from styles import apply_modern_theme

import json

class RoundedCentralWidget(QWidget):
    """Container widget that draws a rounded background."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("central_widget")
        self._opacity = 255  # 0-255 alpha

    def set_opacity(self, percent):
        """Set background opacity (30-100%)."""
        self._opacity = int(percent * 255 / 100)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Get background color with opacity alpha
        bg_color = QColor(15, 23, 42, self._opacity)  # #0f172a with alpha
        border_color = QColor(100, 116, 139, min(50, self._opacity))

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 16, 16)
        
        p.fillPath(path, bg_color)
        
        # Draw soft window border
        p.setPen(QPen(border_color, 1))
        p.drawPath(path)

class MainWindow(QMainWindow):
    """Main application window."""
    
    # Default Config
    DEFAULT_CONFIG = {
        'font_family': 'Fira Code',
        'font_size': 11,
        'cursor_style': 0,
        'cursor_blink': True,
        'opacity': 100,
        'shortcuts': {
            'split_horizontal': 'Ctrl+Shift+O',
            'split_vertical': 'Ctrl+Shift+E',
            'close_terminal': 'Ctrl+Shift+W',
            'next_terminal': 'Ctrl+Tab',
            'prev_terminal': 'Ctrl+Shift+Tab',
            'copy': 'Ctrl+Shift+C',
            'paste': 'Ctrl+Shift+V',
            'interrupt': 'Ctrl+C',
            'suspend': 'Ctrl+Z',
            'zoom_in': 'Ctrl++',
            'zoom_out': 'Ctrl+-',
            'fullscreen': 'F11'
        }
    }
    def __init__(self):
        super().__init__()
        
        # Window setup with rounded corners
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)  # For rounded corners
        self.setWindowTitle("ROSTerm")
        self.resize(1200, 800)
        self.current_theme = 'dark'  # Track current theme
        self.config_file = os.path.expanduser("~/.ros2term_config.json")
        self.load_settings()
        
        # Resizing variables
        self._margin = 5  # Widened to 5px for a more comfortable 'grab' area
        self._is_resizing = False
        self._resize_edges = Qt.Edge(0)
        self.setMouseTracking(True) # Follow mouse for cursor changes
        
        # Install event filter to catch events on children for resizing
        QApplication.instance().installEventFilter(self)
        
        # Disable Tab navigation globally - Tab should ONLY work in terminals
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setTabOrder(None, None)  # Break tab chain
        
        # Track last focused terminal
        self.last_focused_terminal = None
        self.focus_history = []  # Stack of focused terminals
        QApplication.instance().focusChanged.connect(self._on_focus_changed)
        
        # Central widget
        self.central_widget = RoundedCentralWidget(self)
        self.setCentralWidget(self.central_widget)
        layout = QVBoxLayout(self.central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Title bar
        self.title_bar = CustomTitleBar(self)
        layout.addWidget(self.title_bar)
        
        # Main splitter (Tool Panel | Terminals) - RESIZABLE with MAGNETIC SNAP
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setHandleWidth(6)  # Wider handle for easier dragging
        self.main_splitter.splitterMoved.connect(self._on_splitter_moved)
        layout.addWidget(self.main_splitter)
        
        # Tool panel (left) - now resizable
        self.tool_panel = ToolPanel()
        self.tool_panel.btn_settings.clicked.connect(self.open_settings)
        self.main_splitter.addWidget(self.tool_panel)
        
        # Terminal area (right) - REPLACED WITH TABS
        self.tabs = BrowserTabWidget(self)
        self.tabs.add_tab_clicked.connect(self.add_new_tab)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.main_splitter.addWidget(self.tabs)
        
        # Set initial sizes (tool panel: 200px, terminal: rest)
        self.main_splitter.setSizes([200, 1000])
        
        # Snap settings
        self.icon_mode_width = 70  # Icon-only mode width
        self.text_mode_width = 200  # Full text mode width
        self.snap_threshold = 145  # Midpoint for snapping decision
        self.is_dragging = False
        
        # Add first tab with terminal
        self.add_new_tab()
        
        # Connect tool panel buttons
        self.tool_panel.btn_build.clicked.connect(
            lambda: self._send_to_terminal("colcon build\n"))
        self.tool_panel.btn_source.clicked.connect(
            lambda: self._send_to_terminal("source install/setup.bash\n"))
        self.tool_panel.btn_clean.clicked.connect(
            lambda: self._send_to_terminal("rm -rf build install log\n"))
        self.tool_panel.btn_launch.clicked.connect(
            lambda: self._send_to_terminal("ros2 launch "))
        self.tool_panel.btn_run.clicked.connect(
            lambda: self._send_to_terminal("ros2 run "))
        self.tool_panel.btn_create_pkg.clicked.connect(self.open_package_creator)
        self.tool_panel.btn_pkg_manager.clicked.connect(self.open_package_manager)

        
        # Setup shortcuts
        self._setup_shortcuts()
        
        # Apply saved visual settings
        opacity = self.config.get('opacity', 100)
        self.central_widget.set_opacity(opacity)
        self._apply_to_all(lambda t: t.set_opacity(opacity))
    
    def _setup_shortcuts(self):
        """Setup keyboard shortcuts based on config."""
        # Clear existing actions if any (for re-applying settings)
        for action in self.actions():
            self.removeAction(action)
            
        shortcuts = self.config['shortcuts']
        
        # Cycle terminals
        act = QAction("Next Terminal", self)
        act.setShortcut(shortcuts.get('next_terminal', 'Ctrl+Tab'))
        act.triggered.connect(self._next_terminal)
        self.addAction(act)
        
        act = QAction("Previous Terminal", self)
        act.setShortcut(shortcuts.get('prev_terminal', 'Ctrl+Shift+Tab'))
        act.triggered.connect(self._prev_terminal)
        self.addAction(act)
        
        # Split horizontal
        act = QAction("Split Horizontal", self)
        act.setShortcut(shortcuts.get('split_horizontal', 'Ctrl+Shift+O'))
        act.triggered.connect(lambda: self._split_terminal(Qt.Orientation.Horizontal))
        self.addAction(act)
        
        # Split vertical
        act = QAction("Split Vertical", self)
        act.setShortcut(shortcuts.get('split_vertical', 'Ctrl+Shift+E'))
        act.triggered.connect(lambda: self._split_terminal(Qt.Orientation.Vertical))
        self.addAction(act)
        
        # Close terminal
        act = QAction("Close Terminal", self)
        act.setShortcut(shortcuts.get('close_terminal', 'Ctrl+Shift+W'))
        act.triggered.connect(self._close_terminal)
        self.addAction(act)
        
        # Paste
        act = QAction("Paste", self)
        act.setShortcut(shortcuts.get('paste', 'Ctrl+Shift+V'))
        act.triggered.connect(self._paste)
        self.addAction(act)
        
        # Copy
        act = QAction("Copy", self)
        act.setShortcut(shortcuts.get('copy', 'Ctrl+Shift+C'))
        act.triggered.connect(self._copy)
        self.addAction(act)
        
        # Interrupt (SIGINT - Ctrl+C default)
        act = QAction("Interrupt", self)
        act.setShortcut(shortcuts.get('interrupt', 'Ctrl+C'))
        act.triggered.connect(self._send_interrupt)
        self.addAction(act)
        
        # Suspend (SIGTSTP - Ctrl+Z default)
        act = QAction("Suspend", self)
        act.setShortcut(shortcuts.get('suspend', 'Ctrl+Z'))
        act.triggered.connect(self._send_suspend)
        self.addAction(act)
        
        # Zoom
        act = QAction("Zoom In", self)
        act.setShortcut(shortcuts.get('zoom_in', 'Ctrl++'))
        act.triggered.connect(lambda: self._zoom(1))
        self.addAction(act)
        
        act = QAction("Zoom Out", self)
        act.setShortcut(shortcuts.get('zoom_out', 'Ctrl+-'))
        act.triggered.connect(lambda: self._zoom(-1))
        self.addAction(act)
        
        # Fullscreen
        act = QAction("Fullscreen", self)
        act.setShortcut(shortcuts.get('fullscreen', 'F11'))
        act.triggered.connect(self._toggle_fullscreen)
        self.addAction(act)
    
    def _on_splitter_moved(self, pos, index):
        """Handle splitter movement - lock in icon mode only"""
        current_width = self.tool_panel.width()
        
        # If in icon mode, lock it at 70px
        if current_width < self.snap_threshold:
            # Lock to icon mode - don't allow intermediate sizes
            total = sum(self.main_splitter.sizes())
            terminal_width = total - self.icon_mode_width
            self.main_splitter.setSizes([self.icon_mode_width, terminal_width])
    
    def add_new_tab(self):
        """Add a new tab with a fresh terminal."""
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.tabs.addTab(splitter, "Terminal")
        self._add_terminal(splitter)
        self.tabs.setCurrentWidget(splitter)
        self._update_terminal_corners()

    def close_tab(self, index):
        """Close tab at index."""
        current_idx = self.tabs.currentIndex()
        count = self.tabs.count()
        
        # If we are closing the active tab
        if index == current_idx:
            # Try to move to the left tab (index - 1)
            if index > 0:
                self.tabs.setCurrentIndex(index - 1)
            else:
                # If closing the first tab, try to move to the right (if it's not the + tab)
                # If the next one is + (index 1), we are closing the last visible tab.
                # In that case, we might want to let it happen (and create new one later).
                if index + 1 < count - 1:
                    self.tabs.setCurrentIndex(index + 1)
        
        # Now remove the tab
        widget = self.tabs.widget(index)
        if widget:
            widget.deleteLater()
        self.tabs.removeTab(index)
        
        # If we have only the + tab left (count == 1), add a new one
        # Note: count includes the + tab, so when count <= 1 (only + tab), we need a new tab
        if self.tabs.count() <= 1:
            self.add_new_tab()
             
    def _on_tab_changed(self, index):
        """Handle tab switch."""
        if index == -1:
            return
            
        # Check if this is the "+" tab (last tab)
        # Note: tabs.count() includes the + tab.
        if index == self.tabs.count() - 1:
             # User clicked "+", so add new tab
             self.add_new_tab()
             return

        widget = self.tabs.widget(index)
        # Find first terminal in this widget (splitter)
        term = self._find_any_terminal(widget)
        if term:
            term.setFocus()
        self._update_terminal_corners()

    
    
    def _add_terminal(self, parent=None):
        """Add a new terminal to the parent widget."""
        # If no parent specified, use current tab's splitter
        if parent is None:
            if hasattr(self, 'tabs'):
                parent = self.tabs.currentWidget()
            else:
                return None
                
        term = TerminalWidget(self)
        
        # Apply current settings
        if hasattr(self, 'config'):
            family = self.config.get('font_family', 'Fira Code')
            size = self.config.get('font_size', 11)
            term.set_font_config(family, size)
            
            cursor = self.config.get('cursor_style', 0)
            term.set_cursor_style(cursor)
            
            blink = self.config.get('cursor_blink', True)
            term.set_cursor_blink(blink)
            
        term.set_cursor_blink(blink)
            
        # Theme always dark now
        term.set_theme('dark')
        
        # Connect context menu signals
        term.split_horizontal_requested.connect(lambda: self._split_terminal(Qt.Orientation.Horizontal, term))
        term.split_vertical_requested.connect(lambda: self._split_terminal(Qt.Orientation.Vertical, term))
        term.new_tab_requested.connect(self.add_new_tab)
        term.close_requested.connect(self._close_terminal)
        
        parent.addWidget(term)
        term.setFocus()
        return term
    
    def _get_all_terminals(self, widget=None):
        """Get list of all terminals in order."""
        if widget is None:
            if hasattr(self, 'tabs'):
                widget = self.tabs
            else:
                return []
        
        terminals = []
        if isinstance(widget, TerminalWidget):
            terminals.append(widget)
        elif isinstance(widget, QSplitter):
            for i in range(widget.count()):
                terminals.extend(self._get_all_terminals(widget.widget(i)))
        elif isinstance(widget, BrowserTabWidget):
            for i in range(widget.count()):
                terminals.extend(self._get_all_terminals(widget.widget(i)))
                
        return terminals
    
    def _next_terminal(self):
        """Focus next terminal (Ctrl+Tab)."""
        terminals = self._get_all_terminals()
        if len(terminals) <= 1:
            return
        
        current = self._get_focused_terminal()
        if current and current in terminals:
            idx = terminals.index(current)
            next_idx = (idx + 1) % len(terminals)
            terminals[next_idx].setFocus()
        else:
            terminals[0].setFocus()
    
    def _prev_terminal(self):
        """Focus previous terminal (Ctrl+Shift+Tab)."""
        terminals = self._get_all_terminals()
        if len(terminals) <= 1:
            return
        
        current = self._get_focused_terminal()
        if current and current in terminals:
            idx = terminals.index(current)
            prev_idx = (idx - 1) % len(terminals)
            terminals[prev_idx].setFocus()
        else:
            terminals[-1].setFocus()
    
    def _on_focus_changed(self, old, now):
        """Track focused terminals in history stack."""
        if now and isinstance(now, TerminalWidget):
            self.last_focused_terminal = now
            
            # Maintain history stack
            if now in self.focus_history:
                self.focus_history.remove(now)
            self.focus_history.append(now)

    def _get_focused_terminal(self):
        """Get currently focused terminal or last focused one."""
        # 1. Check if a terminal is currently focused
        widget = QApplication.focusWidget()
        while widget:
            if isinstance(widget, TerminalWidget):
                self.last_focused_terminal = widget # Update tracker just in case
                return widget
            widget = widget.parent()
            
        # 2. Return last known focused terminal
        if self.last_focused_terminal:
            try:
                # Verify it's still valid/visible
                if self.last_focused_terminal.isVisible():
                    return self.last_focused_terminal
            except RuntimeError:
                # Object deleted
                self.last_focused_terminal = None
                
        return None
    
    def _find_any_terminal(self, widget=None):
        """Find any terminal in the tree."""
        if widget is None:
            if hasattr(self, 'tabs'):
                widget = self.tabs
            else:
                return None
        
        if isinstance(widget, TerminalWidget):
            return widget
        elif isinstance(widget, QSplitter):
            for i in range(widget.count()):
                result = self._find_any_terminal(widget.widget(i))
                if result:
                    return result
        elif isinstance(widget, BrowserTabWidget):
            # Check current tab first
            current = widget.currentWidget()
            if current:
                result = self._find_any_terminal(current)
                if result: 
                    return result
            # Then others
            for i in range(widget.count()):
                result = self._find_any_terminal(widget.widget(i))
                if result:
                    return result
        return None
    
    def _send_to_terminal(self, text):
        """Send text to active terminal."""
        term = self._get_focused_terminal()
        if not term:
            term = self._find_any_terminal()
        
        if term and term.fd:
            os.write(term.fd, text.encode('utf-8'))
            term.setFocus()
    
    def _split_terminal(self, orientation, target_terminal=None):
        """Split current terminal."""
        # Use target if provided (context menu), otherwise focused (shortcuts)
        current = target_terminal if target_terminal else self._get_focused_terminal()
        
        if not current:
            return
        
        parent = current.parent()
        if not isinstance(parent, QSplitter):
            return
            
        idx = parent.indexOf(current)
        if idx == -1:
            return

        # Get current size to restore later (along parent's orientation)
        sizes = parent.sizes()
        current_parent_size = sizes[idx]
        
        # Create new splitter to hold the split terminals
        # We ALWAYS create a new splitter to ensure we isolate the split
        # to just this terminal's area (Terminator/iTerm2 style)
        new_splitter = QSplitter(orientation)
        
        # Reparent current terminal to new splitter
        # Note: This removes it from 'parent'
        new_splitter.addWidget(current)
        
        # Add new terminal to new splitter
        new_term = self._add_terminal(new_splitter)
        
        # Determine size for sub-split based on requested orientation
        if orientation == Qt.Orientation.Horizontal:
            total_size = current.width()
        else:
            total_size = current.height()
            
        new_splitter.setSizes([total_size // 2, total_size // 2])
        
        # Insert the new splitter back into the original parent
        parent.insertWidget(idx, new_splitter)
        
        # Restore the original sizes of the parent
        # This ensures other terminals don't shift/resize
        # We need to verify the count matches, as removing/inserting might have momentarily changed things
        if len(sizes) == parent.count():
            # Ensure the specific index maintains its size
            sizes[idx] = current_parent_size
            parent.setSizes(sizes)
        
        # Force focus to new terminal after layout is done
        if new_term:
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: new_term.setFocus())
        
        self._update_terminal_corners()
    
    def _close_terminal(self):
        """Close current terminal and restore focus to previous one."""
        # 1. Identify the terminal to close
        term = None
        sender = self.sender()
        if isinstance(sender, TerminalWidget):
             term = sender
        
        if not term:
             term = self._get_focused_terminal()
             
        if not term:
            return

        # 2. Remove from focus history immediately
        if term in self.focus_history:
            self.focus_history.remove(term)
        
        # 3. Identify potential next focus (in case we don't close the tab)
        next_focus = None
        if self.focus_history:
            for candidate in reversed(self.focus_history):
                try:
                    if candidate != term and candidate.isVisible():
                        next_focus = candidate
                        break
                except RuntimeError:
                    pass
        
        # 4. Locate Root Splitter (Highest Level Widget in Tab)
        parent = term.parent()
        root_splitter = None
        curr = parent
        while curr:
            # Check if this widget is directly managed by the Tab Widget
            if self.tabs.indexOf(curr) != -1:
                root_splitter = curr
                break
            curr = curr.parent()
            
        # 5. CRITICAL FIX: If this is the ONLY terminal in the tab, close the TAB directly.
        # This prevents the "blue screen" issue where the terminal is deleted but tab remains.
        if root_splitter:
            terminals_in_tab = self._get_all_terminals(root_splitter)
            if len(terminals_in_tab) <= 1:
                # If this is the last terminal (or something went wrong and it's empty), close the tab
                idx = self.tabs.indexOf(root_splitter)
                if idx != -1:
                    self.close_tab(idx)
                    return # Done! The tab is gone.
        
        # 6. If we are here, there are OTHER terminals in the same tab.
        # Just remove this specific terminal and clean up splitters.
        term.setParent(None)
        term.deleteLater()
        
        # 7. Clean up empty splitters recursively UP the tree
        curr = parent
        while isinstance(curr, QSplitter) and curr != root_splitter:
            if curr.count() == 0:
                p = curr.parent()
                curr.setParent(None)
                curr.deleteLater()
                curr = p
            else:
                break
        
        # 8. Restore Focus
        if next_focus:
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(10, lambda: next_focus.setFocus())
        
        # 9. Update corners
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(20, self._update_terminal_corners)
    
    def _paste(self):
        """Paste clipboard to terminal."""
        term = self._get_focused_terminal()
        if not term:
            term = self._find_any_terminal()
        
        if term and term.fd:
            text = QApplication.clipboard().text()
            if text:
                os.write(term.fd, text.encode('utf-8'))
                term.setFocus()
    
    def _copy(self):
        """Copy selected terminal text to clipboard."""
        term = self._get_focused_terminal()
        if not term:
            term = self._find_any_terminal()
        
        if term:
            text = term.get_selected_text()
            if text:
                QApplication.clipboard().setText(text)
    
    def _send_interrupt(self):
        """Send SIGINT (Ctrl+C) to terminal."""
        term = self._get_focused_terminal()
        if not term:
            term = self._find_any_terminal()
        if term and term.fd:
            os.write(term.fd, b'\x03')
    
    def _send_suspend(self):
        """Send SIGTSTP (Ctrl+Z) to terminal."""
        term = self._get_focused_terminal()
        if not term:
            term = self._find_any_terminal()
        if term and term.fd:
            os.write(term.fd, b'\x1a')
    
    def _zoom(self, delta):
        """Zoom all terminals."""
        term = self._find_any_terminal()
        if term:
            size = term.font.pointSize() + delta
            size = max(6, min(32, size))
            self._apply_to_all(lambda t: t.set_font_size(size))
    
    def _apply_to_all(self, func, widget=None):
        """Apply function to all terminals."""
        if widget is None:
            if hasattr(self, 'tabs'):
                widget = self.tabs
            else:
                return
        
        if isinstance(widget, TerminalWidget):
            func(widget)
        elif isinstance(widget, QSplitter):
            for i in range(widget.count()):
                self._apply_to_all(func, widget.widget(i))
        elif isinstance(widget, BrowserTabWidget):
            for i in range(widget.count()):
                self._apply_to_all(func, widget.widget(i))
    
    def _toggle_fullscreen(self):
        """Toggle fullscreen."""
        if self.isFullScreen():
            self.showNormal()
            self.showFullScreen()

    def open_settings(self):
        """Open settings dialog."""
        if not hasattr(self, 'config'):
            self.load_config()
            
        if not hasattr(self, 'settings_dialog') or self.settings_dialog is None:
             from widgets.settings_dialog import SettingsDialog
             self.settings_dialog = SettingsDialog(self, self.config)
             self.settings_dialog.settings_changed.connect(self.apply_settings)
             self.settings_dialog.finished.connect(lambda: setattr(self, 'settings_dialog', None))
             
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def apply_settings(self, settings):
        """Apply and save settings."""
        self.config.update(settings)
        self.save_settings()
        
        family = self.config.get('font_family')
        size = self.config.get('font_size')
        cursor = self.config.get('cursor_style')
        
        self._apply_to_all(lambda t: t.set_font_config(family, size))
        self._apply_to_all(lambda t: t.set_cursor_style(cursor))
        
        blink = self.config.get('cursor_blink', True)
        self._apply_to_all(lambda t: t.set_cursor_blink(blink))
        
        # Apply opacity
        opacity = self.config.get('opacity', 100)
        self.central_widget.set_opacity(opacity)
        self._apply_to_all(lambda t: t.set_opacity(opacity))
        
        # Update shortcuts
        self._setup_shortcuts()

    def load_settings(self):
        """Load settings from JSON."""
        self.config = self.DEFAULT_CONFIG.copy()
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    loaded = json.load(f)
                    # Deep update for shortcuts
                    if 'shortcuts' in loaded:
                        self.config['shortcuts'].update(loaded['shortcuts'])
                    # Update other top-level keys
                    for k, v in loaded.items():
                        if k != 'shortcuts':
                            self.config[k] = v
            except Exception as e:
                print(f"Error loading settings: {e}")

    def save_settings(self):
        """Save settings to JSON."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def open_package_creator(self):
        """Open package creator dialog."""
        # Clean up old dialog if closed
        if hasattr(self, 'pkg_creator_dialog') and self.pkg_creator_dialog and not self.pkg_creator_dialog.isVisible():
            self.pkg_creator_dialog.deleteLater()
            self.pkg_creator_dialog = None
            
        if not hasattr(self, 'pkg_creator_dialog') or self.pkg_creator_dialog is None:
            from widgets.package_creator_dialog import PackageCreatorDialog
            
            self.pkg_creator_dialog = PackageCreatorDialog(self)
            self.pkg_creator_dialog.package_created.connect(self._send_to_terminal)
            self.pkg_creator_dialog.finished.connect(lambda: setattr(self, 'pkg_creator_dialog', None))
            
        self.pkg_creator_dialog.show()
        self.pkg_creator_dialog.raise_()
        self.pkg_creator_dialog.activateWindow()

    def open_package_manager(self):
        """Open package manager dialog."""
        if hasattr(self, 'pkg_manager_dialog') and self.pkg_manager_dialog and not self.pkg_manager_dialog.isVisible():
            self.pkg_manager_dialog.deleteLater()
            self.pkg_manager_dialog = None
            
        if not hasattr(self, 'pkg_manager_dialog') or self.pkg_manager_dialog is None:
            from widgets.package_manager import PackageManagerDialog
            self.pkg_manager_dialog = PackageManagerDialog(self)
            self.pkg_manager_dialog.finished.connect(lambda: setattr(self, 'pkg_manager_dialog', None))
            
            # Connect the signal to terminal
            def _send_to_term(cmd):
                term = self._get_focused_terminal()
                if not term:
                    term = self._find_any_terminal()
                if term:
                    term._write_pty(cmd + "\n")
                    # Minimize dialog to see terminal
                    self.pkg_manager_dialog.showMinimized()
            
            self.pkg_manager_dialog.command_requested.connect(_send_to_term)
            
        self.pkg_manager_dialog.show()
        self.pkg_manager_dialog.raise_()
        self.pkg_manager_dialog.activateWindow()

    def _update_terminal_corners(self):
        """Update corner rounding for the active tab's terminals."""
        if not hasattr(self, 'tabs') or self.tabs.count() == 0:
            return

        widget = self.tabs.currentWidget()
        if not widget: 
            return

        # 1. Reset all terminals in this tab to square
        terminals = self._get_all_terminals(widget)
        for term in terminals:
            term.set_rounded_corner(False)

        # 2. Traverse down to find the bottom-right-most widget
        current = widget
        while isinstance(current, QSplitter):
            count = current.count()
            if count == 0: 
                break
            # The last widget in a splitter is always the Right (Horizontal) or Bottom (Vertical)
            current = current.widget(count - 1)
        
        # 3. If we found a terminal, round its corner
        if isinstance(current, TerminalWidget):
            current.set_rounded_corner(True)

    # --- Frameless Window Resizing Logic ---

    def _get_edges(self, pos):
        """Determine which edges are being hovered/pressed."""
        edges = Qt.Edge(0)
        m = self._margin
        if pos.x() <= m:
            edges |= Qt.Edge.LeftEdge
        elif pos.x() >= self.width() - m:
            edges |= Qt.Edge.RightEdge
        if pos.y() <= m:
            edges |= Qt.Edge.TopEdge
        elif pos.y() >= self.height() - m:
            edges |= Qt.Edge.BottomEdge
            
        # SAFETY: Disable top resizing if near Mac-style buttons to prevent blocking
        if pos.y() < 40 and pos.x() < 120:
            edges &= ~Qt.Edge.TopEdge
            
        return edges

    def _update_cursor(self, edges):
        """Update cursor shape based on detected edges."""
        if edges == (Qt.Edge.LeftEdge | Qt.Edge.TopEdge) or edges == (Qt.Edge.RightEdge | Qt.Edge.BottomEdge):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif edges == (Qt.Edge.RightEdge | Qt.Edge.TopEdge) or edges == (Qt.Edge.LeftEdge | Qt.Edge.BottomEdge):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif edges & (Qt.Edge.LeftEdge | Qt.Edge.RightEdge):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif edges & (Qt.Edge.TopEdge | Qt.Edge.BottomEdge):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def _is_interactive(self, obj):
        """Check if widget or any of its parents is an interactive element (button, switch, etc.)."""
        try:
            from PyQt6.QtWidgets import QAbstractButton, QComboBox, QSpinBox
            curr = obj
            while curr:
                # 1. Direct type checks
                if isinstance(curr, (QAbstractButton, QComboBox, QSpinBox)) or \
                   curr.inherits("QPushButton") or curr.__class__.__name__ == "TerminalWidget":
                    return True
                # 2. Cursor check: Any widget with a pointing hand is interactive
                if curr.cursor().shape() == Qt.CursorShape.PointingHandCursor:
                    return True
                curr = curr.parent()
        except (RuntimeError, AttributeError):
            return False
        return False

    def eventFilter(self, obj, event):
        """Global event filter to handle resizing and dragging from any widget."""
        if not self.isVisible() or self.isFullScreen() or self.isMaximized():
            return False

        # CRITICAL: Only handle events for this window and its children.
        # If the event occurs in a different top-level window (like a Dialog), ignore it.
        # This prevents the Main Window from stealing drag/resize events from Dialogs.
        # FIX: Check if obj is a widget first!
        if not isinstance(obj, QWidget) or obj.window() != self:
            return False

        if event.type() == QEvent.Type.MouseMove:
            # Only process if event has globalPosition (mouse events)
            if hasattr(event, 'globalPosition'):
                gp = event.globalPosition().toPoint()
                lp = self.mapFromGlobal(gp)
                edges = self._get_edges(lp)
                # Always update cursor (resets to Arrow if edges == 0)
                self._update_cursor(edges)
            return False
                
        elif event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                # HIGH PRIORITY: If on an interactive widget, don't intercept
                if self._is_interactive(obj):
                    return False
                
                lp = self.mapFromGlobal(event.globalPosition().toPoint())
                edges = self._get_edges(lp)
                
                # Resizing takes priority over dragging
                if edges:
                    self.windowHandle().startSystemResize(edges)
                    return True
                
                # Check for dragging from title bar area (height 40)
                if lp.y() < 40:
                    self.windowHandle().startSystemMove()
                    return True

        return False


def main():
    """Application entry point."""
    try:
        app = QApplication(sys.argv)
        app.setApplicationName("ROSTerm")
        app.setApplicationDisplayName("ROSTerm")
        app.setDesktopFileName("rosterm.desktop")
        
        # Set application icon
        from PyQt6.QtGui import QIcon
        icon_paths = [
            '/usr/share/pixmaps/ros2term.png',
            '/opt/ros2term/icon.png',
            os.path.join(os.path.dirname(__file__), 'icon.png')
        ]
        for icon_path in icon_paths:
            if os.path.exists(icon_path):
                app.setWindowIcon(QIcon(icon_path))
                break
        
        # Apply theme
        apply_modern_theme(app)
        
        # Create and show window
        window = MainWindow()
        window.setWindowIcon(app.windowIcon())
        window.show()
        
        sys.exit(app.exec())
    except Exception as e:
        print(f"CRASH: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
