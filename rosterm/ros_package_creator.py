# ROSTerm - ROS2 Package Creator Dialog
# Copyright (C) 2026
# GPL v2 only

"""ros_package_creator.py - GTK3 dialog for creating ROS2 packages."""

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GObject

class RosPackageCreatorDialog(Gtk.Dialog):
    """Modern GTK3 dialog for creating ROS2 packages."""

    def __init__(self, parent_window, workspace_path):
        super().__init__(
            title="Create ROS2 Package",
            transient_for=parent_window,
            flags=Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT
        )
        self.workspace_path = workspace_path

        self.set_default_size(500, -1)
        self.set_border_width(12)
        
        # Apply CSS class
        self.get_style_context().add_class('ros-dialog')

        self.common_deps = [
            'rclcpp', 'rclpy', 'std_msgs', 'geometry_msgs', 'sensor_msgs',
            'nav_msgs', 'tf2', 'tf2_ros', 'cv_bridge', 'image_transport',
            'rosidl_default_generators'
        ]

        self._build_ui()
        self._apply_css()
        
        self.show_all()

    def _build_ui(self):
        content_area = self.get_content_area()
        content_area.set_spacing(16)

        # Header
        header = Gtk.Label(label="Create ROS2 Package")
        header.get_style_context().add_class('ros-dialog-header')
        header.set_halign(Gtk.Align.START)
        content_area.pack_start(header, False, False, 0)

        # Form layout using Grid
        grid = Gtk.Grid()
        grid.set_column_spacing(12)
        grid.set_row_spacing(12)
        grid.set_margin_start(10)
        grid.set_margin_end(10)
        content_area.pack_start(grid, True, True, 0)

        # Package Name
        lbl_name = Gtk.Label(label="Package Name:")
        lbl_name.set_halign(Gtk.Align.START)
        grid.attach(lbl_name, 0, 0, 1, 1)

        self.entry_name = Gtk.Entry()
        self.entry_name.set_placeholder_text("my_robot_controller")
        self.entry_name.set_hexpand(True)
        grid.attach(self.entry_name, 1, 0, 1, 1)

        # Build Type
        lbl_type = Gtk.Label(label="Build Type:")
        lbl_type.set_halign(Gtk.Align.START)
        grid.attach(lbl_type, 0, 1, 1, 1)

        box_type = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        self.rb_cmake = Gtk.RadioButton.new_with_label_from_widget(None, "ament_cmake")
        self.rb_python = Gtk.RadioButton.new_with_label_from_widget(self.rb_cmake, "ament_python")
        box_type.pack_start(self.rb_cmake, False, False, 0)
        box_type.pack_start(self.rb_python, False, False, 0)
        grid.attach(box_type, 1, 1, 1, 1)

        # Dependencies Title
        lbl_deps_title = Gtk.Label(label="Dependencies:")
        lbl_deps_title.get_style_context().add_class('ros-dialog-subheader')
        lbl_deps_title.set_halign(Gtk.Align.START)
        lbl_deps_title.set_margin_top(12)
        grid.attach(lbl_deps_title, 0, 2, 2, 1)

        # Common Dependencies (FlowBox for wrapping)
        self.dep_checkboxes = {}
        flowbox = Gtk.FlowBox()
        flowbox.set_valign(Gtk.Align.START)
        flowbox.set_max_children_per_line(3)
        flowbox.set_selection_mode(Gtk.SelectionMode.NONE)
        
        for dep in self.common_deps:
            cb = Gtk.CheckButton(label=dep)
            self.dep_checkboxes[dep] = cb
            flowbox.add(cb)
            
        grid.attach(flowbox, 0, 3, 2, 1)

        # Custom Dependencies
        lbl_custom_deps = Gtk.Label(label="Custom Dependencies (space separated):")
        lbl_custom_deps.set_halign(Gtk.Align.START)
        lbl_custom_deps.set_margin_top(8)
        grid.attach(lbl_custom_deps, 0, 4, 2, 1)

        self.entry_custom_deps = Gtk.Entry()
        self.entry_custom_deps.set_placeholder_text("custom_msg rviz2 ...")
        grid.attach(self.entry_custom_deps, 0, 5, 2, 1)

        # Action Area Buttons
        self.add_button("Cancel", Gtk.ResponseType.CANCEL)
        
        btn_create = self.add_button("Create Package", Gtk.ResponseType.ACCEPT)
        btn_create.get_style_context().add_class('ros-btn-primary')

        self.entry_name.connect("changed", self._on_name_changed)
        self.set_response_sensitive(Gtk.ResponseType.ACCEPT, False)

    def _on_name_changed(self, entry):
        """Enable 'Create' button only if package name is not empty."""
        has_text = len(entry.get_text().strip()) > 0
        self.set_response_sensitive(Gtk.ResponseType.ACCEPT, has_text)

    def get_command(self):
        """Generate the ros2 pkg create command based on inputs."""
        pkg_name = self.entry_name.get_text().strip()
        if not pkg_name:
            return ""

        build_type = "ament_cmake" if self.rb_cmake.get_active() else "ament_python"
        
        # Gather dependencies
        selected_deps = [dep for dep, cb in self.dep_checkboxes.items() if cb.get_active()]
        
        custom_deps_text = self.entry_custom_deps.get_text().strip()
        if custom_deps_text:
            selected_deps.extend(custom_deps_text.split())

        import os
        src_path = os.path.join(self.workspace_path, "src")
        
        # Build command
        cmd = f"cd {src_path} && ros2 pkg create --build-type {build_type} {pkg_name}"
        
        if selected_deps:
            deps_str = " ".join(selected_deps)
            cmd += f" --dependencies {deps_str}"

        return cmd + "\n"

    def _apply_css(self):
        css = b"""
        .ros-dialog {
            background-color: #0f172a;
            color: #e2e8f0;
        }
        
        .ros-dialog-header {
            font-size: 16px;
            font-weight: bold;
            color: #06b6d4;
            padding-bottom: 8px;
            border-bottom: 1px solid #1e293b;
        }

        .ros-dialog-subheader {
            font-size: 12px;
            font-weight: bold;
            color: #94a3b8;
        }

        button {
            background-image: none;
            background-color: #1e293b;
            color: #e2e8f0;
            border: 1px solid #334155;
            border-radius: 6px;
            padding: 6px 16px;
            font-weight: bold;
            box-shadow: none;
            text-shadow: none;
        }
        button:hover {
            background-color: #334155;
            border-color: #475569;
        }

        .ros-btn-primary {
            background-color: #06b6d4;
            color: #0f172a;
            border-color: #06b6d4;
        }
        .ros-btn-primary:hover {
            background-color: #22d3ee;
        }
        """
        style_provider = Gtk.CssProvider()
        style_provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
