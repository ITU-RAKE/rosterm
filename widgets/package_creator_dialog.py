from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                              QLineEdit, QRadioButton, QPushButton,
                              QButtonGroup, QMessageBox, QFormLayout, 
                              QGridLayout, QScrollArea, QWidget)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QFont, QPainter, QPainterPath, QColor, QPen, QMouseEvent
from widgets.circle_button import CircleButton

class PackageCreatorDialog(QDialog):
    """
    Modern dialog for creating ROS2 packages with build type and dependency selection.
    """
    package_created = pyqtSignal(str)  # Emits the full command to execute
    
    def __init__(self, parent=None, theme='dark'):
        super().__init__(parent)
        self.setObjectName("package_creator_dialog")
        self.theme = theme
        self.setWindowTitle("Create ROS2 Package")
        self.setFixedWidth(500)
        
        # Frameless & Translucent
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Drag logic
        self._drag_pos = None
        
        # Common ROS2 dependencies
        self.common_deps = [
            'rclcpp', 'rclpy', 'std_msgs', 'geometry_msgs', 'sensor_msgs',
            'nav_msgs', 'tf2', 'tf2_ros', 'cv_bridge', 'image_transport',
            'rosidl_default_generators'
        ]
        
        self._init_ui()
        self.set_theme(theme)
        
    def _init_ui(self):
        """Initialize UI components."""
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(16)
        self.layout.setContentsMargins(16, 0, 16, 24)
        
        # --- Header ---
        self.header_layout = QHBoxLayout()
        self.header_layout.setContentsMargins(0, 0, 0, 0)
        self.header_layout.setSpacing(8)
        
        # Add spacing to left to balance the title
        self.header_layout.addSpacing(40)
        self.header_layout.addStretch()
        
        self.title_label = QLabel("Create ROS2 Package")
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(12)
        self.title_label.setFont(title_font)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.header_layout.addWidget(self.title_label)
        
        self.header_layout.addStretch()
        
        # Controls on the Right
        self.btn_minimize = CircleButton("#334155", "#ffb000", shape='triangle_down', size=12)
        self.btn_minimize.setStyleSheet(self.btn_minimize.styleSheet() + "margin-top: 8px;")
        self.btn_minimize.clicked.connect(self.showMinimized)  # Minimize the dialog
        
        self.btn_close = CircleButton("#334155", "#ef4444", size=12)
        self.btn_close.setStyleSheet(self.btn_close.styleSheet() + "margin-top: 8px;")
        self.btn_close.clicked.connect(self.reject)
        
        self.header_layout.addWidget(self.btn_minimize, 0, Qt.AlignmentFlag.AlignTop)
        self.header_layout.addWidget(self.btn_close, 0, Qt.AlignmentFlag.AlignTop)
        
        self.layout.addLayout(self.header_layout)
        self.layout.addSpacing(4)
        
        # --- Form ---
        form_layout = QFormLayout()
        form_layout.setSpacing(12)
        
        # Package Name
        self.lbl_pkg_name = QLabel("Package Name:")
        self.input_pkg_name = QLineEdit()
        self.input_pkg_name.setPlaceholderText("my_robot_controller")
        form_layout.addRow(self.lbl_pkg_name, self.input_pkg_name)
        
        # Build Type
        self.lbl_build_type = QLabel("Build Type:")
        build_type_layout = QHBoxLayout()
        from widgets.custom_checkbox import CustomCheckbox
        self.radio_cmake = CustomCheckbox("ament_cmake", parent=self, checked=True, is_radio=True)
        self.radio_python = CustomCheckbox("ament_python", parent=self, checked=False, is_radio=True)
        
        # Connect toggled signals to enforce exclusivity
        self.radio_cmake.toggled.connect(self._on_cmake_toggled)
        self.radio_python.toggled.connect(self._on_python_toggled)
        
        build_type_layout.addWidget(self.radio_cmake)
        build_type_layout.addWidget(self.radio_python)
        build_type_layout.addStretch()
        
        form_layout.addRow(self.lbl_build_type, build_type_layout)
        
        self.layout.addLayout(form_layout)
        
        # --- Dependencies Section ---
        self.lbl_deps = QLabel("Common Dependencies:")
        self.layout.addWidget(self.lbl_deps)
        
        # Create checkbox grid for dependencies
        # Create checkbox grid for dependencies
        from PyQt6.QtWidgets import QGridLayout, QScrollArea
        from widgets.custom_checkbox import CustomCheckbox
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setMaximumHeight(180)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        
        deps_widget = QWidget()
        self.deps_layout = QGridLayout(deps_widget)
        self.deps_layout.setSpacing(8)
        self.deps_layout.setContentsMargins(4, 4, 4, 4)
        
        self.dep_checkboxes = {}
        row, col = 0, 0
        max_cols = 2
        
        for dep in self.common_deps:
            checkbox = CustomCheckbox(dep, parent=self)
            self.dep_checkboxes[dep] = checkbox
            self.deps_layout.addWidget(checkbox, row, col)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        scroll_area.setWidget(deps_widget)
        self.layout.addWidget(scroll_area)
        
        # Custom Dependency
        custom_layout = QHBoxLayout()
        self.lbl_custom = QLabel("Custom:")
        self.input_custom_dep = QLineEdit()
        self.input_custom_dep.setPlaceholderText("custom_msgs")
        
        # Modern circular '+' button
        self.btn_add_custom = QPushButton("+")
        self.btn_add_custom.setFixedSize(40, 40)
        self.btn_add_custom.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add_custom.clicked.connect(self._add_custom_dependency)
        
        custom_layout.addWidget(self.lbl_custom)
        custom_layout.addWidget(self.input_custom_dep)
        custom_layout.addWidget(self.btn_add_custom)
        
        self.layout.addLayout(custom_layout)
        self.layout.addStretch()
        
        # --- Action Buttons ---
        self.btn_create = QPushButton("Create Package")
        self.btn_create.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_create.clicked.connect(self._create_package)
        
        self.layout.addWidget(self.btn_create)
        
        
        # Auto-select rclcpp for cmake
        self._on_build_type_changed()
    
    def _on_cmake_toggled(self, checked):
        if checked:
            self.radio_python.setChecked(False)
            self._on_build_type_changed()
            
    def _on_python_toggled(self, checked):
        if checked:
            self.radio_cmake.setChecked(False)
            self._on_build_type_changed()
            
    def _on_build_type_changed(self):
        """Auto-select appropriate dependency based on build type, only switching core rcl lib."""
        
        if self.radio_cmake.isChecked():
            # Switch to rclcpp
            if 'rclpy' in self.dep_checkboxes:
                self.dep_checkboxes['rclpy'].setChecked(False)
            if 'rclcpp' in self.dep_checkboxes:
                self.dep_checkboxes['rclcpp'].setChecked(True)
        else:
            # Switch to rclpy
            if 'rclcpp' in self.dep_checkboxes:
                self.dep_checkboxes['rclcpp'].setChecked(False)
            if 'rclpy' in self.dep_checkboxes:
                self.dep_checkboxes['rclpy'].setChecked(True)
    
    def _add_custom_dependency(self):
        """Add custom dependency to the list."""
        from widgets.custom_checkbox import CustomCheckbox
        custom_dep = self.input_custom_dep.text().strip()
        if custom_dep:
            # Check if already exists
            if custom_dep not in self.dep_checkboxes:
                checkbox = CustomCheckbox(custom_dep, parent=self)
                checkbox.setChecked(True)
                self.dep_checkboxes[custom_dep] = checkbox
                
                # Add to layout
                count = self.deps_layout.count()
                row = count // 2
                col = count % 2
                self.deps_layout.addWidget(checkbox, row, col)
                
                # Apply current theme
                checkbox.set_colors(self.theme)
                
                self.input_custom_dep.clear()
    
    def _create_package(self):
        """Validate and create the package command."""
        pkg_name = self.input_pkg_name.text().strip()
        
        # Validation
        if not pkg_name:
            QMessageBox.warning(self, "Invalid Input", "Package name cannot be empty!")
            return
        
        # Get build type
        build_type = "ament_cmake" if self.radio_cmake.isChecked() else "ament_python"
        
        # Get selected dependencies from checkboxes
        selected_deps = [dep for dep, checkbox in self.dep_checkboxes.items() if checkbox.isChecked()]
        
        # Build command
        cmd = f"cd src && ros2 pkg create --build-type {build_type} {pkg_name}"
        if selected_deps:
            cmd += " --dependencies " + " ".join(selected_deps)
        cmd += "\n"
        
        self.package_created.emit(cmd)
        self.accept()
    
        # Apply checkbox styles (using custom widget method)
        for checkbox in self.dep_checkboxes.values():
            checkbox.set_colors(theme)
    
    def set_theme(self, theme='dark'):
        """Apply theme to dialog."""
        self.theme = theme
        
        if theme == 'light':
            bg_input = "#ffffff"
            fg_main = "#334155"
            border = "#cbd5e1"
            title_color = "#334155"
            bg_header = "#e2e8f0"   # Defined first
            bg_btn = "#e2e8f0"      # Light Mode Gray
            bg_hover = "#f1f5f9"    # Slightly darker (Slate 100)
            border_hover = "#cbd5e1"
        
        else:
            bg_input = "rgba(255, 255, 255, 0.05)"
            fg_main = "#cbd5e1"
            border = "#64748b"
            title_color = "white"
            bg_header = "#020617"   # Defined first
            bg_btn = "#334155"      # Dark Gray
            bg_hover = "#172338"    # Slightly darker than before
            border_hover = "rgba(100, 116, 139, 0.4)"
        
        
        # Update labels
        self.title_label.setStyleSheet(f"color: {title_color}; background: transparent;")
        label_style = f"color: {fg_main};"
        self.lbl_pkg_name.setStyleSheet(label_style)
        self.lbl_build_type.setStyleSheet(label_style)
        self.lbl_deps.setStyleSheet(label_style)
        self.lbl_custom.setStyleSheet(label_style)
        
        # Input styles
        input_style = f"""
            QLineEdit {{
                border-radius: 8px;
                border: 1px solid {border};
                padding: 0px 12px; /* Adjusted padding for fixed height */
                background-color: {bg_input};
                color: {fg_main};
            }}
            QLineEdit:hover {{
                border: 1px solid #06b6d4;
            }}
        """
        self.input_pkg_name.setStyleSheet(input_style + "QLineEdit { height: 36px; }") # Default height
        self.input_custom_dep.setStyleSheet(input_style + "QLineEdit { height: 40px; }") # Match button height
        
        self.radio_cmake.set_colors(theme)
        self.radio_python.set_colors(theme)
        
        # Apply checkbox styles
        for checkbox in self.dep_checkboxes.values():
            checkbox.set_colors(theme)
        
        # Scroll area - remove border, keep background transparent
        scroll_style = f"""
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollArea > QWidget > QWidget {{
                background-color: transparent;
            }}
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
        """
        # Find scroll area and apply style
        for i in range(self.layout.count()):
            widget = self.layout.itemAt(i).widget()
            if isinstance(widget, QScrollArea):
                widget.setStyleSheet(scroll_style)
                break
        
        # Buttons
        btn_style = f"""
            QPushButton {{
                background-color: {bg_btn};
                color: {fg_main};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 11px;
                letter-spacing: 1px;
                min-height: 36px;
                text-transform: uppercase;
            }}
            QPushButton:hover {{
                background-color: {bg_hover};
                border: 1px solid {border_hover};
                color: white;
            }}
            QPushButton:pressed {{
                background-color: #172554;
                padding-top: 5px;
                padding-bottom: 3px;
            }}
        """
        self.btn_create.setStyleSheet(btn_style)
        
        # Custom '+' button - squared with rounded corners
        add_btn_style = f"""
            QPushButton {{
                background-color: #06b6d4;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 26px;
                font-weight: bold;
                padding: 0px;
                padding-bottom: 1px;   /* 2px - 1px down */
                padding-left: 13px;    /* 12px + 1px right */
            }}
            QPushButton:hover {{
                background-color: #0891b2;
            }}
        """
        self.btn_add_custom.setStyleSheet(add_btn_style)
        
        self.update()
    
    def paintEvent(self, event):
        """Draw custom background."""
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
        
        path = QPainterPath()
        rect = QRectF(self.rect())  # Convert QRect to QRectF
        r = 16
        
        path.addRoundedRect(rect, r, r)
        p.fillPath(path, bg_color)
        
        # Header strip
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
        pen = QPen(border_color, 1)
        p.setPen(pen)
        p.drawPath(path)
    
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
