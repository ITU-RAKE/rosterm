from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QFontComboBox, 
                             QSpinBox, QComboBox, QFormLayout, QPushButton, 
                             QWidget, QHBoxLayout, QKeySequenceEdit, QScrollArea, QFrame, QCheckBox, QGridLayout,
                             QSlider, QFileDialog, QLineEdit)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QRectF, QTimer, QSize
from PyQt6.QtGui import QFont, QPainter, QPainterPath, QColor, QPen, QMouseEvent, QKeySequence, QIcon
from widgets.circle_button import CircleButton
import os

# Toggle class integrated directly to avoid extra file
class Toggle(QCheckBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(40, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def hitButton(self, pos: QPoint):
        return self.rect().contains(pos)
    
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        
        rect = QRectF(0, 0, self.width(), self.height())
        if self.isChecked():
            p.setBrush(QColor("#06b6d4"))
            p.drawRoundedRect(rect, 12, 12)
            p.setBrush(QColor("white"))
            p.drawEllipse(self.width() - 20, 2, 20, 20)
        else:
            p.setBrush(QColor("#334155"))
            p.drawRoundedRect(rect, 12, 12)
            p.setBrush(QColor("#94a3b8"))
            p.drawEllipse(2, 2, 20, 20)

class SettingsDialog(QDialog):
    """
    Settings dialog with custom frameless design.
    Top corners sharp, bottom corners rounded.
    """
    settings_changed = pyqtSignal(dict) 

    def __init__(self, parent=None, current_settings=None):
        super().__init__(parent)
        self.setObjectName("settings_dialog")
        self.setWindowTitle("Settings")
        self.setFixedSize(550, 600) # Increased width slightly for grid layout
        
        # Frameless & Translucent
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Drag Logic
        self._drag_pos = None

        if current_settings is None:
            current_settings = {}
            
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(16)
        self.layout.setContentsMargins(16, 0, 16, 24)
        
        # --- Custom Header Layout ---
        self.header_layout = QHBoxLayout()
        self.header_layout.setContentsMargins(0, 0, 0, 0) # Removed padding
        self.header_layout.setSpacing(8)
        
        # Add spacing to left to balance the title
        self.header_layout.addSpacing(40) 
        self.header_layout.addStretch()
        
        # Title Label
        self.title_label = QLabel("Terminal Settings")
        header_font = QFont()
        header_font.setBold(True)
        header_font.setPointSize(12)
        self.title_label.setFont(header_font)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter) 
        self.title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.header_layout.addWidget(self.title_label)
        
        self.header_layout.addStretch()
        
        # Controls on the Right
        self.btn_circle_min = CircleButton("#334155", "#ffb000", shape='triangle_down', size=12)
        self.btn_circle_min.setStyleSheet(self.btn_circle_min.styleSheet() + "margin-top: 8px;")
        self.btn_circle_min.clicked.connect(self.showMinimized)
        
        self.btn_circle_close = CircleButton("#334155", "#ef4444", size=12)
        self.btn_circle_close.setStyleSheet(self.btn_circle_close.styleSheet() + "margin-top: 8px;")
        self.btn_circle_close.clicked.connect(self.accept)
        
        self.header_layout.addWidget(self.btn_circle_min, 0, Qt.AlignmentFlag.AlignTop)
        self.header_layout.addWidget(self.btn_circle_close, 0, Qt.AlignmentFlag.AlignTop)
        
        self.layout.addLayout(self.header_layout)
        self.layout.addSpacing(4)
        
        # Scroll Area for settings
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.scroll_widget = QWidget()
        self.scroll_widget.setStyleSheet("background: transparent;")
        self.scroll_layout = QVBoxLayout(self.scroll_widget)
        self.scroll_layout.setContentsMargins(10, 0, 10, 0) 
        self.scroll_layout.setSpacing(24) 
        
        # --- Appearance Section ---
        self.lbl_section_app = QLabel("APPEARANCE")
        section_font = QFont()
        section_font.setBold(True)
        section_font.setPointSize(9)
        self.lbl_section_app.setFont(section_font)
        self.lbl_section_app.setStyleSheet("color: #64748b; margin-top: 10px;")
        self.scroll_layout.addWidget(self.lbl_section_app)
        
        # Use Grid Layout for alignment
        self.app_grid = QGridLayout()
        self.app_grid.setVerticalSpacing(20)
        self.app_grid.setHorizontalSpacing(12)
        self.app_grid.setContentsMargins(0, 0, 0, 0)
        
        # Row 1: Font
        self.lbl_font = QLabel("Font:")
        self.app_grid.addWidget(self.lbl_font, 0, 0, 1, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        self.font_combo = QFontComboBox()
        self.font_combo.setFontFilters(QFontComboBox.FontFilter.MonospacedFonts)
        self.font_combo.setEditable(False)
        self.font_combo.setMaxVisibleItems(10)
        self.font_combo.view().window().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        if 'font_family' in current_settings:
            self.font_combo.setCurrentFont(QFont(current_settings['font_family']))
        # Span across columns for font combo
        self.app_grid.addWidget(self.font_combo, 0, 1, 1, 5)
        
        # Row 2: Size | Cursor | Blink
        
        # Size
        self.lbl_size = QLabel("Size:")
        self.app_grid.addWidget(self.lbl_size, 1, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        self.size_spin = QSpinBox()
        self.size_spin.setRange(6, 32)
        self.size_spin.setFixedWidth(60) 
        self.size_spin.setValue(current_settings.get('font_size', 11))
        self.app_grid.addWidget(self.size_spin, 1, 1)

        # Cursor Style
        self.lbl_cursor = QLabel("Cursor:")
        self.app_grid.addWidget(self.lbl_cursor, 1, 2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.cursor_combo = QComboBox()
        self.cursor_combo.addItems(["Block █", "I-Beam |", "Underline _"])
        self.cursor_combo.view().window().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.cursor_combo.setFixedWidth(110)
        current_style = current_settings.get('cursor_style', 0)
        self.cursor_combo.setCurrentIndex(current_style)
        self.app_grid.addWidget(self.cursor_combo, 1, 3)

        # Blink
        self.lbl_blink = QLabel("Blink:")
        self.app_grid.addWidget(self.lbl_blink, 1, 4, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.blink_switch = Toggle(self) 
        self.blink_switch.setChecked(current_settings.get('cursor_blink', True))
        self.blink_switch.toggled.connect(self._emit_change)
        self.app_grid.addWidget(self.blink_switch, 1, 5)
        
        # Row 3: Opacity
        self.lbl_opacity = QLabel("Opacity:")
        self.app_grid.addWidget(self.lbl_opacity, 2, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        opacity_layout = QHBoxLayout()
        opacity_layout.setSpacing(6)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(30, 100)
        self.opacity_slider.setValue(current_settings.get('opacity', 100))
        self.opacity_slider.setTickPosition(QSlider.TickPosition.NoTicks)
        self.opacity_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                background: rgba(100, 116, 139, 0.3);
                height: 4px;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #06b6d4;
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }
            QSlider::handle:horizontal:hover {
                background: #22d3ee;
            }
            QSlider::sub-page:horizontal {
                background: #06b6d4;
                border-radius: 2px;
            }
        """)
        self.opacity_slider.valueChanged.connect(self._emit_change)
        opacity_layout.addWidget(self.opacity_slider)
        
        self.lbl_opacity_val = QLabel(f"{self.opacity_slider.value()}%")
        self.lbl_opacity_val.setFixedWidth(36)
        self.lbl_opacity_val.setStyleSheet("color: #06b6d4; font-size: 11px; font-weight: bold;")
        self.opacity_slider.valueChanged.connect(lambda v: self.lbl_opacity_val.setText(f"{v}%"))
        opacity_layout.addWidget(self.lbl_opacity_val)
        
        self.app_grid.addLayout(opacity_layout, 2, 1, 1, 5)
        
        self.scroll_layout.addLayout(self.app_grid)
        
        # --- Shortcuts Section ---
        self.lbl_section_keys = QLabel("SHORTCUTS")
        self.lbl_section_keys.setFont(section_font)
        self.lbl_section_keys.setStyleSheet("color: #64748b; margin-top: 20px;")
        self.scroll_layout.addWidget(self.lbl_section_keys)
        
        self.key_form = QFormLayout()
        self.key_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.key_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.key_form.setVerticalSpacing(24) # Increased for clear borders
        self.key_form.setHorizontalSpacing(16)
        
        self.key_edits = {}
        shortcut_labels = {
            'split_horizontal': 'Split Horizontal',
            'split_vertical': 'Split Vertical',
            'close_terminal': 'Close Terminal',
            'next_terminal': 'Next Tab',
            'prev_terminal': 'Prev Tab',
            'copy': 'Copy',
            'paste': 'Paste',
            'interrupt': 'Interrupt (SIGINT)',
            'suspend': 'Suspend (SIGTSTP)',
            'zoom_in': 'Zoom In',
            'zoom_out': 'Zoom Out',
            'fullscreen': 'Fullscreen'
        }
        
        shortcuts = current_settings.get('shortcuts', {})
        for key, label in shortcut_labels.items():
            edit = QKeySequenceEdit(QKeySequence(shortcuts.get(key, "")))
            self.key_edits[key] = edit
            lbl = QLabel(label + ":")
            lbl.setStyleSheet("color: palette(text);")
            
            # Row container: edit + clear button
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(4)
            row_layout.addWidget(edit)
            
            clear_btn = QPushButton()
            clear_btn.setIcon(QIcon(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources', 'close_red.svg')))
            clear_btn.setFixedSize(26, 26)
            clear_btn.setIconSize(QSize(16, 16))
            clear_btn.setToolTip("Clear shortcut")
            clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            clear_btn.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    border: none;
                    padding: 0px;
                }
                QPushButton:hover {
                    background: rgba(239, 68, 68, 0.15);
                    border-radius: 6px;
                }
            """)
            clear_btn.clicked.connect(lambda checked, e=edit: self._clear_shortcut(e))
            row_layout.addWidget(clear_btn, 0, Qt.AlignmentFlag.AlignVCenter)
            
            self.key_form.addRow(lbl, row_widget)
            edit.keySequenceChanged.connect(self._emit_change)
            edit.keySequenceChanged.connect(self._check_conflicts)
            
        self.scroll_layout.addLayout(self.key_form)
        
        self.scroll_layout.addStretch()
        
        self.scroll_layout.addStretch()
        
        self.scroll.setWidget(self.scroll_widget)
        self.layout.addWidget(self.scroll)
        
        # Apply dark theme styles
        self._apply_dark_theme()
        
        # Signals
        self.font_combo.currentFontChanged.connect(self._emit_change)
        self.size_spin.valueChanged.connect(self._emit_change)
        self.cursor_combo.currentIndexChanged.connect(self._emit_change)

    def _apply_dark_theme(self):
        """Apply dark theme styles globally."""
        
        bg_input = "rgba(255, 255, 255, 0.05)"
        fg_main = "#cbd5e1"
        border = "#475569" # Slightly brighter
        title_color = "white"

        # Update section labels
        section_style = f"color: {fg_main}; font-weight: bold;"
        self.lbl_section_app.setStyleSheet(section_style + "margin-top: 10px;")
        self.lbl_section_keys.setStyleSheet(section_style + "margin-top: 20px;")

        # Update all form labels (Appearance + Keys)
        style_label = f"color: #94a3b8; font-size: 11px; font-weight: 500;"
        
        # Appearance labels
        self.lbl_font.setStyleSheet(style_label)
        self.lbl_size.setStyleSheet(style_label)
        self.lbl_cursor.setStyleSheet(style_label)
        self.lbl_blink.setStyleSheet(style_label)

        # Shortcut labels (Iterate through the form layout)
        for row in range(self.key_form.rowCount()):
            lbl = self.key_form.itemAt(row, QFormLayout.ItemRole.LabelRole).widget()
            if lbl:
                lbl.setFixedWidth(120)
                lbl.setStyleSheet(style_label + "padding-bottom: 8px;")
                lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

        # Update inputs
        local_style = f"""
            QComboBox, QFontComboBox, QSpinBox, QKeySequenceEdit {{
                border-radius: 8px;
                border: 1px solid {border};
                padding: 4px 10px;
                margin: 3px; /* Stronger margins to prevent border clip */
                min-height: 36px;
                background-color: {bg_input}; 
                color: {fg_main};
                font-size: 11px;
            }}
            QLineEdit {{
                background: transparent;
                color: {fg_main};
                selection-background-color: #06b6d4;
                qproperty-alignment: 'AlignCenter';
                margin: 0px;
            }}
            QKeySequenceEdit {{
                padding-top: 0px; 
            }}
            QComboBox::drop-down, QFontComboBox::drop-down {{
                border: none;
                width: 20px;
            }}
            QComboBox:hover, QSpinBox:hover, QKeySequenceEdit:hover {{
                border: 1px solid #06b6d4;
            }}
            QComboBox QAbstractItemView {{
                background-color: #0f172a;
                border: 1px solid {border};
                selection-background-color: #06b6d4;
                selection-color: #ffffff;
                outline: none;
            }}
            QComboBox QAbstractItemView::item:hover {{
                background-color: rgba(6, 182, 212, 0.15);
                color: #06b6d4;
            }}
            QComboBox QAbstractItemView::item:selected {{
                background-color: #06b6d4;
                color: #ffffff;
            }}
        """
        self.font_combo.setStyleSheet(local_style)
        self.size_spin.setStyleSheet(local_style)
        self.cursor_combo.setStyleSheet(local_style)
        for edit in self.key_edits.values():
            edit.setStyleSheet(local_style)
        
        # Scrollbar styling
        scroll_style = f"""
            QScrollArea {{
                border: none;
                background: transparent;
            }}
            QScrollBar:vertical {{
                border: none;
                background: rgba(15, 23, 42, 0.3);
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical {{
                background-color: #64748b;
                min-height: 30px;
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical:hover {{
                background-color: #06b6d4;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
        """
        self.scroll.setStyleSheet(scroll_style)
            
        # Update section labels
        section_style = f"color: {fg_main}; font-weight: bold; margin-top: 10px;"
        self.lbl_section_app.setStyleSheet(section_style)
        self.lbl_section_keys.setStyleSheet(section_style.replace("10px", "20px"))
        
        self.update()

    def paintEvent(self, event):
        """Draw custom background with rounded corners and header strip."""
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Colors based on theme (Dark Only)
        bg_color = QColor("#1e293b") 
        header_color = QColor("#0f172a")
        border_color = QColor("#475569")
        
        path = QPainterPath()
        rect = QRectF(self.rect())
        w, h = rect.width(), rect.height()
        r = 16 # All corners rounded
        
        # 1. Main Background (Rounded Rect)
        path.addRoundedRect(rect, r, r)
        p.fillPath(path, bg_color)
        
        # 2. Header Strip
        header_height = 40 
        header_path = QPainterPath()
        # Rounded Top Corners only, straight bottom
        header_path.moveTo(0, header_height)
        header_path.lineTo(0, r)
        header_path.arcTo(0, 0, 2*r, 2*r, 180, -90) # Top-Left
        header_path.lineTo(w - r, 0)
        header_path.arcTo(w - 2*r, 0, 2*r, 2*r, 90, -90) # Top-Right
        header_path.lineTo(w, header_height)
        header_path.lineTo(0, header_height)
        
        p.fillPath(header_path, header_color)
        
        # 3. Border
        pen = QPen(border_color, 1)
        p.setPen(pen)
        p.drawPath(path)

    # --- Dragging Logic ---
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            # Only allow dragging from the header (top 40px)
            if event.pos().y() < 40:
                # Try system move first (smoother on Wayland/X11)
                win = self.windowHandle()
                if win and win.startSystemMove():
                    event.accept()
                    return

                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            else:
                self._drag_pos = None
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if (event.buttons() & Qt.MouseButton.LeftButton) and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_pos = None
        event.accept()


    def _emit_change(self):
        settings = {
            'font_family': self.font_combo.currentFont().family(),
            'font_size': self.size_spin.value(),
            'cursor_style': self.cursor_combo.currentIndex(),
            'cursor_blink': self.blink_switch.isChecked(),
            'opacity': self.opacity_slider.value(),
            'shortcuts': {k: v.keySequence().toString() for k, v in self.key_edits.items()}
        }
        self.settings_changed.emit(settings)

    def _check_conflicts(self):
        """Reject duplicate shortcuts: revert the NEW assignment, flash both edits red."""
        sender_edit = self.sender()
        if not isinstance(sender_edit, QKeySequenceEdit):
            return
        
        new_seq = sender_edit.keySequence().toString()
        if not new_seq:
            return
        
        # Find which key this sender belongs to
        sender_key = None
        for key, edit in self.key_edits.items():
            if edit is sender_edit:
                sender_key = key
                break
        
        # Check all OTHER edits for the same sequence
        conflict_key = None
        conflict_edit = None
        for key, edit in self.key_edits.items():
            if key == sender_key:
                continue
            if edit.keySequence().toString() == new_seq:
                conflict_key = key
                conflict_edit = edit
                break
        
        if conflict_key and conflict_edit:
            # Revert the sender
            sender_edit.blockSignals(True)
            sender_edit.clear()
            sender_edit.blockSignals(False)
            
            conflict_style = """
                QKeySequenceEdit {
                    background: rgba(239, 68, 68, 0.15);
                    color: #ef4444;
                    border: 2px solid #ef4444;
                    border-radius: 8px;
                    padding: 4px 10px;
                    font-size: 12px;
                }
            """
            default_style = """
                QKeySequenceEdit {
                    background: rgba(255, 255, 255, 0.05);
                    color: #cbd5e1;
                    border: 1px solid #475569;
                    border-radius: 8px;
                    padding: 4px 10px;
                    font-size: 12px;
                }
            """
            
            # Flash both sender and conflict edit red
            sender_edit.setStyleSheet(conflict_style)
            conflict_edit.setStyleSheet(conflict_style)
            
            # Show tooltip on sender
            from PyQt6.QtWidgets import QToolTip
            pos = sender_edit.mapToGlobal(QPoint(0, sender_edit.height()))
            QToolTip.showText(pos, f'⚠ "{new_seq}" is already used by "{conflict_key}"', sender_edit, sender_edit.rect(), 3000)
            
            # Reset styles after delay
            QTimer.singleShot(2500, lambda: sender_edit.setStyleSheet(default_style))
            QTimer.singleShot(2500, lambda: conflict_edit.setStyleSheet(default_style))

    def _clear_shortcut(self, edit):
        """Clear a shortcut key sequence."""
        edit.clear()
        self._emit_change()
