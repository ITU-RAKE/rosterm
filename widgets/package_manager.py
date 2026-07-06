import os
import sys
import subprocess
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                            QLineEdit, QPushButton, QWidget, QScrollArea, 
                            QFrame, QMessageBox, QProgressBar)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QRectF, QSize
from PyQt6.QtGui import QFont, QPainter, QPainterPath, QColor, QPen, QIcon, QMouseEvent
import qtawesome as qta

from widgets.circle_button import CircleButton

class PackageWorker(QThread):
    """Background worker to fetch package lists."""
    finished = pyqtSignal(list, set) # packages_list, installed_set
    error = pyqtSignal(str)

    def run(self):
        try:
            # 1. Get ROS Distro
            distro = os.environ.get("ROS_DISTRO")
            if not distro:
                # Fallback or error
                # Try to guess or just return error
                # For now let's assume if env var is missing, we might not find much, 
                # but we can try checking /opt/ros
                if os.path.exists("/opt/ros"):
                    dirs = os.listdir("/opt/ros")
                    if dirs:
                        distro = dirs[0] # Pick first one
            
            if not distro:
                self.error.emit("ROS_DISTRO environment variable not set. Are you in a ROS2 environment?")
                return

            # 2. Get Installed Packages (Fast)
            # dpkg-query -f '${Package}\n' -W
            installed = set()
            try:
                cmd = ["dpkg-query", "-f", "${Package}\n", "-W"]
                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    installed = set(result.stdout.strip().split('\n'))
            except Exception as e:
                print(f"Error checking installed packages: {e}")

            # 3. Search for ROS2 packages
            # apt-cache search ^ros-<distro>-
            search_pattern = f"^ros-{distro}-"
            cmd = ["apt-cache", "search", search_pattern]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            packages = []
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    if ' - ' in line:
                        parts = line.split(' - ', 1)
                        pkg_name = parts[0].strip()
                        pkg_desc = parts[1].strip()
                        packages.append({
                            'name': pkg_name,
                            'description': pkg_desc
                        })
            
            self.finished.emit(packages, installed)

        except Exception as e:
            self.error.emit(str(e))

# InstallWorker class removed as we now send commands to the terminal directly.

class PackageCard(QFrame):
    """Visual card for a single package."""
    action_clicked = pyqtSignal(str, str) # pkg_name, action ('install' or 'remove')

    def __init__(self, pkg_data, is_installed, theme='dark', parent=None):
        super().__init__(parent)
        self.pkg_name = pkg_data['name']
        self.description = pkg_data['description']
        self.is_installed = is_installed
        self.theme = theme
        
        self.setObjectName("package_card")
        self.init_ui()
        self.set_theme(theme)

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(16)
        
        # Info Layout
        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)
        
        # Name
        self.lbl_name = QLabel(self.pkg_name)
        self.lbl_name.setObjectName("pkg_name")
        font = QFont()
        font.setBold(True)
        font.setPointSize(10)
        self.lbl_name.setFont(font)
        
        # Description
        self.lbl_desc = QLabel(self.description)
        self.lbl_desc.setObjectName("pkg_desc")
        self.lbl_desc.setWordWrap(True)
        
        info_layout.addWidget(self.lbl_name)
        info_layout.addWidget(self.lbl_desc)
        
        layout.addLayout(info_layout, stretch=1)
        
        # Action Button & Status
        self.btn_action = QPushButton()
        self.btn_action.setFixedSize(90, 22)
        self.btn_action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_action.clicked.connect(self._on_click)
        
        layout.addWidget(self.btn_action, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        self.update_status()

    def update_status(self):
        if self.is_installed:
            self.btn_action.setText("Uninstall")
            self.btn_action.setObjectName("btn_uninstall")
            # Style update logic happens in set_theme/update mainly but object name helps
        else:
            self.btn_action.setText("Install")
            self.btn_action.setObjectName("btn_install")
        
        # Re-apply theme specific colors for the button state
        self.set_theme(self.theme)

    def _on_click(self):
        action = "remove" if self.is_installed else "install"
        self.action_clicked.emit(self.pkg_name, action)

    def set_loading(self, loading):
        if loading:
            self.btn_action.setEnabled(False)
            self.btn_action.setText("...")
        else:
            self.btn_action.setEnabled(True)
            self.update_status()

    def set_theme(self, theme):
        self.theme = theme
        
        if theme == 'light':
            bg_card = "#ffffff"
            border = "#e2e8f0"
            text_main = "#334155"
            text_sub = "#64748b"
            
            # Install: Cyan/Blue
            btn_install_bg = "#0ea5e9"
            btn_install_hover = "#0284c7"
            btn_install_text = "white"
            
            # Uninstall: Red/Rose
            btn_remove_bg = "#ffffff"
            btn_remove_text = "#e11d48"
            btn_remove_border = "#e11d48"
            btn_remove_hover = "#ffe4e6"
            
        else:
            bg_card = "rgba(255, 255, 255, 0.05)"
            border = "rgba(100, 116, 139, 0.2)"
            text_main = "#e2e8f0"
            text_sub = "#94a3b8"
            
            # Install: Cyan
            btn_install_bg = "#06b6d4"
            btn_install_hover = "#0891b2"
            btn_install_text = "black"
            
            # Uninstall: Red/Danger
            btn_remove_bg = "transparent"
            btn_remove_text = "#f87171"
            btn_remove_border = "#f87171"
            btn_remove_hover = "rgba(248, 113, 113, 0.1)"

        self.setStyleSheet(f"""
            QFrame#package_card {{
                background-color: {bg_card};
                border: 1px solid {border};
                border-radius: 8px;
            }}
            QLabel#pkg_name {{ color: {text_main}; }}
            QLabel#pkg_desc {{ color: {text_sub}; }}
        """)
        
        # Button Styles
        common_btn = """
            QPushButton {
                border-radius: 4px;
                font-weight: bold;
                font-size: 10px;
                text-align: center;
                padding: 0px;
            }
        """
        
        if not self.is_installed:
            # Install Button Style
            self.btn_action.setStyleSheet(common_btn + f"""
                QPushButton {{
                    background-color: {btn_install_bg};
                    color: {btn_install_text};
                    border: none;
                }}
                QPushButton:hover {{
                    background-color: {btn_install_hover};
                }}
            """)
        else:
            # Uninstall Button Style
            self.btn_action.setStyleSheet(common_btn + f"""
                QPushButton {{
                    background-color: {btn_remove_bg};
                    color: {btn_remove_text};
                    border: 1px solid {btn_remove_border};
                }}
                QPushButton:hover {{
                    background-color: {btn_remove_hover};
                }}
            """)


class PackageManagerDialog(QDialog):
    command_requested = pyqtSignal(str)
    
    def __init__(self, parent=None, theme='dark'):
        super().__init__(parent)
        self.theme = theme
        self.setWindowTitle("ROS2 Package Manager")
        self.resize(800, 600)
        
        # Frameless & Translucent
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Set focus policy to handle clicks
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        
        self.all_packages = [] # List of all packages
        self.installed_packages = set()
        self._drag_pos = None
        
        self.init_ui()
        self.set_theme(theme)
        
        # Start fetching
        self.load_packages()

    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(16)
        self.layout.setContentsMargins(16, 0, 16, 24)
        
        # --- Custom Header Layout ---
        self.header_layout = QHBoxLayout()
        self.header_layout.setContentsMargins(0, 0, 0, 0)
        self.header_layout.setSpacing(8)
        
        # Window Controls
        # Add spacing to left to balance the title
        self.header_layout.addSpacing(40) 
        self.header_layout.addStretch()
        
        # Title Label
        self.lbl_title = QLabel("ROS2 Package Manager")
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(12)
        self.lbl_title.setFont(title_font)
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter) 
        self.lbl_title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.header_layout.addWidget(self.lbl_title)
        
        self.header_layout.addStretch()
        
        # Controls on the Right
        self.btn_minimize = CircleButton("#334155", "#ffb000", shape='triangle_down', size=12)
        self.btn_minimize.setStyleSheet(self.btn_minimize.styleSheet() + "margin-top: 8px;")
        self.btn_minimize.clicked.connect(self.showMinimized)

        self.btn_close = CircleButton("#334155", "#ef4444", size=12)
        self.btn_close.setStyleSheet(self.btn_close.styleSheet() + "margin-top: 8px;")
        self.btn_close.clicked.connect(self.reject)
        
        self.header_layout.addWidget(self.btn_minimize, 0, Qt.AlignmentFlag.AlignTop)
        self.header_layout.addWidget(self.btn_close, 0, Qt.AlignmentFlag.AlignTop)
        
        self.layout.addLayout(self.header_layout)
        self.layout.addSpacing(4)
        
        # --- Search Bar & Status ---
        search_status_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter packages (e.g. 'nav2', 'slam')...")
        self.search_input.setFixedHeight(40)
        self.search_input.textChanged.connect(self.filter_packages)
        
        self.lbl_status = QLabel("Ready")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        search_status_layout.addWidget(self.search_input, stretch=1)
        search_status_layout.addWidget(self.lbl_status)
        self.layout.addLayout(search_status_layout)
        
        # Loading Spinner (Progress Bar)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(2)
        self.progress.setTextVisible(False)
        self.progress.hide()
        self.layout.addWidget(self.progress)
        
        # --- Package List Section ---
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background: transparent;")
        self.cards_layout = QVBoxLayout(self.scroll_content)
        self.cards_layout.setSpacing(8)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.scroll.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll)
        
    def load_packages(self):
        """Start worker to fetch packages."""
        self.progress.show()
        self.lbl_status.setText("Fetching packages...")
        self.search_input.setEnabled(False)
        
        self.worker = PackageWorker()
        self.worker.finished.connect(self.on_packages_loaded)
        self.worker.error.connect(self.on_load_error)
        self.worker.start()

    def on_packages_loaded(self, packages, installed):
        self.all_packages = packages
        self.installed_packages = installed
        self.progress.hide()
        self.search_input.setEnabled(True)
        self.lbl_status.setText(f"{len(packages)} packages found")
        self.filter_packages("") # Show all initially
        
    def on_load_error(self, msg):
        self.progress.hide()
        self.lbl_status.setText("Error")
        QMessageBox.critical(self, "Error", msg)

    def filter_packages(self, text):
        """Filter the list based on search text."""
        # Clear current list
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        text = text.lower().strip()
        
        # Calculate total matches first
        if not text:
            matches = self.all_packages
        else:
            matches = [p for p in self.all_packages if text in p['name'].lower() or text in p['description'].lower()]
            
        self.lbl_status.setText(f"{len(matches)} packages found")
        
        count = 0
        limit = 50 # Render limit for performance
        
        for pkg in matches:
            if count >= limit:
                break
            
            is_installed = pkg['name'] in self.installed_packages
            card = PackageCard(pkg, is_installed, self.theme)
            card.action_clicked.connect(self.handle_package_action)
            self.cards_layout.addWidget(card)
            count += 1
                
        if len(matches) == 0 and self.all_packages:
            lbl = QLabel("No matching packages found.")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("color: #64748b; margin-top: 20px;")
            self.cards_layout.addWidget(lbl)

    def handle_package_action(self, pkg_name, action):
        """Send Install or Remove command to terminal."""
        cmd = ""
        if action == "install":
            cmd = f"sudo apt-get install -y {pkg_name}"
        else:
            cmd = f"sudo apt-get remove -y {pkg_name}"
            
        self.lbl_status.setText(f"Command sent: {pkg_name}")
        self.command_requested.emit(cmd)
        
        # Optional: update local state immediately so UI toggles
        if action == "install":
            self.installed_packages.add(pkg_name)
        else:
            if pkg_name in self.installed_packages:
                self.installed_packages.remove(pkg_name)
        
        # Refresh current view to update buttons
        self.filter_packages(self.search_input.text())

    # Removed on_action_finished and on_action_error as they are no longer needed

    def set_theme(self, theme='dark'):
        self.theme = theme
        
        if theme == 'light':
            bg_main = "#ffffff" 
            bg_header = "#e2e8f0"
            text_title = "#1e293b"
            text_status = "#64748b"
            
            input_bg = "#ffffff"
            input_border = "#cbd5e1"
            input_text = "#0f172a"
        else:
            bg_main = "#1e293b" # Slate 800
            bg_header = "#0f172a" # Slate 900
            text_title = "#f8fafc"
            text_status = "#94a3b8"
            
            input_bg = "rgba(255, 255, 255, 0.05)"
            input_border = "#64748b"
            input_text = "#f1f5f9"

        # Apply to self (Standard QDialog style, although we use paintEvent for framing)
        self.setStyleSheet(f"""
            QDialog {{ background-color: transparent; }}
            QLabel {{ color: {text_title}; }}
            QLineEdit {{
                background-color: {input_bg};
                border: 1px solid {input_border};
                border-radius: 8px;
                color: {input_text};
                padding: 0 12px;
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border: 1px solid #06b6d4;
            }}
            QProgressBar {{
                background-color: {input_bg};
                border: none;
                height: 2px;
            }}
            QProgressBar::chunk {{
                background-color: #06b6d4;
            }}
            QScrollArea {{ border: none; background: transparent; }}
            QScrollBar:vertical {{
                border: none;
                background: rgba(15, 23, 42, 0.3);
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {"#64748b" if theme == "dark" else "#94a3b8"};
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
        """)
        
        self.lbl_status.setStyleSheet(f"color: {text_status}; font-size: 11px;")
        
        # Update cards
        for i in range(self.cards_layout.count()):
            item = self.cards_layout.itemAt(i)
            if item and item.widget() and isinstance(item.widget(), PackageCard):
                item.widget().set_theme(theme)

        self.update() # Trigger repaint

    def paintEvent(self, event):
        """Draw custom rounded background."""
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
        
        # Main Body
        path = QPainterPath()
        path.addRoundedRect(rect, r, r)
        p.fillPath(path, bg_color)
        
        # Header (Top rounded only)
        header_height = 40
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
        p.setPen(QPen(border_color, 1))
        p.drawPath(path)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            if event.y() < 40: # Only drag from header
                # Try system move first
                win = self.windowHandle()
                if win and win.startSystemMove():
                    event.accept()
                    return
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            else:
                self._drag_pos = None
            event.accept() # Stop bubbling to main window splitters
    
    def mouseMoveEvent(self, event: QMouseEvent):
        if (event.buttons() & Qt.MouseButton.LeftButton) and self._drag_pos:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_pos = None
        event.accept()

    def wheelEvent(self, event):
        # Allow scrolling to happen normally but don't let it bubble to splitter
        event.accept()
