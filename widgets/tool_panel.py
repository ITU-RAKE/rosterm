from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QSpacerItem, QSizePolicy, QLabel, QFrame
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QFont
import qtawesome as qta
from widgets.grid_icon import GridIcon

class ToolPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tool_panel")  # For CSS targeting
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True) # Required for CSS bg
        # Resizable sidebar with constraints
        self.setMinimumWidth(60)  # Smaller minimum for icon-only mode
        self.setMaximumWidth(300)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Never takes focus
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0) # Removed all margins
        layout.setSpacing(0) 
        
        # --- Fixed Height Header (Aligned with Tab/Title Bar) ---
        self.header_container = QWidget()
        self.header_container.setFixedHeight(48) # Increased from 40 to 48
        self.header_container.setStyleSheet("background: transparent;")
        header_inner_layout = QVBoxLayout(self.header_container)
        header_inner_layout.setContentsMargins(0, 0, 0, 0)
        header_inner_layout.setSpacing(0)
        header_inner_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 1. Title Label
        self.title = QLabel("ROS2 TOOLS")
        self.title.setObjectName("panel_title")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_inner_layout.addWidget(self.title)
        
        # 2. Grid Icon (for icon-only mode)
        icon_container = QWidget()
        icon_container.setStyleSheet("background: transparent;")
        icon_inner = QVBoxLayout(icon_container)
        icon_inner.setContentsMargins(0, 0, 0, 0)
        self.grid_icon = GridIcon(size=24, color="#06b6d4")
        icon_inner.addWidget(self.grid_icon, alignment=Qt.AlignmentFlag.AlignCenter)
        self.grid_icon_container = icon_container
        self.grid_icon_container.hide()
        header_inner_layout.addWidget(self.grid_icon_container)
        
        layout.addWidget(self.header_container)

        # Separator - Matches top bar color in CSS
        self.header_line = QFrame()
        self.header_line.setFrameShape(QFrame.Shape.HLine)
        self.header_line.setObjectName("sidebar_separator")
        layout.addWidget(self.header_line)

        # Buttons with modern icons
        self.btn_build = self.create_button(
            "Build", 
            qta.icon('fa5s.hammer', color='#06b6d4'),
            "colcon build"
        )
        layout.addWidget(self.btn_build)
        
        self.btn_source = self.create_button(
            "Source", 
            qta.icon('fa5s.file-code', color='#06b6d4'),
            "source setup"
        )
        layout.addWidget(self.btn_source)
        
        self.btn_create_pkg = self.create_button(
            "CREATE PKG",
            qta.icon('fa5s.box', color='#06b6d4'),
            "create ROS2 package"
        )
        layout.addWidget(self.btn_create_pkg)
        
        self.btn_pkg_manager = self.create_button(
            "PKG MANAGER",
            qta.icon('fa5s.cubes', color='#06b6d4'),
            "manage ROS2 packages"
        )
        layout.addWidget(self.btn_pkg_manager)
        
        self.btn_clean = self.create_button(
            "Clean", 
            qta.icon('fa5s.broom', color='#06b6d4'),
            "clean workspace"
        )
        layout.addWidget(self.btn_clean)
        
        self.btn_launch = self.create_button(
            "Launch", 
            qta.icon('fa5s.rocket', color='#06b6d4'),
            "launch robot"
        )
        layout.addWidget(self.btn_launch)
        
        self.btn_run = self.create_button(
            "Run", 
            qta.icon('fa5s.play-circle', color='#06b6d4'),
            "run node"
        )
        layout.addWidget(self.btn_run)

        # Spacer
        layout.addItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))

        # Settings at bottom
        self.btn_settings = self.create_button(
            "Settings", 
            qta.icon('fa5s.cog', color='#64748b'),
            "settings"
        )
        self.btn_settings.setObjectName("settings_btn")
        layout.addWidget(self.btn_settings)
        
        # Store all buttons for easy access (including settings)
        self.buttons = [
            self.btn_build, self.btn_source, self.btn_create_pkg, self.btn_pkg_manager, self.btn_clean,
            self.btn_launch, self.btn_run, self.btn_settings
        ]

    def create_button(self, text, icon, tooltip=""):
        btn = QPushButton(f"  {text}") # Balanced spacing
        btn.setIcon(icon)
        btn.setIconSize(QSize(20, 20))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Disable Tab navigation
        btn.setProperty("button_text", text)  # Store original text
        if tooltip:
            btn.setToolTip(tooltip)
        
        # Font
        font = QFont("Inter", 9)
        if not font.exactMatch():
            font = QFont("Sans-serif", 9)
        font.setWeight(QFont.Weight.Medium)
        btn.setFont(font)
        
        return btn
    
    def resizeEvent(self, event):
        """Toggle between icon-only and icon+text based on width"""
        super().resizeEvent(event)
        width = self.width()
        
        # Icon-only mode when width < 120px (increased for better text visibility)
        if width < 120:
            # Show custom grid icon instead of text
            self.title.hide()
            self.grid_icon_container.show()
            
            for btn in self.buttons:
                btn.setText("")  # Remove text, keep icon
                btn.setFixedHeight(48)  # Full width height
                btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        else:
            # Restore text
            self.grid_icon_container.hide()
            self.title.show()
            
            for btn in self.buttons:
                text = btn.property("button_text")
                btn.setText(f"  {text}")  # Restore text with 2 spaces
                btn.setFixedHeight(48)  
                btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
