# ROSTerm - ROS2 Workspace Manager & Launcher Dialog
# Copyright (C) 2026

import os
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GObject

class RosWorkspaceUtils:
    """Utility class for parsing ROS2 workspaces."""
    
    @staticmethod
    def get_packages(workspace_path):
        """Find ROS2 packages in the workspace src directory."""
        packages = []
        src_path = os.path.join(workspace_path, 'src')
        if not os.path.exists(src_path):
            return packages
            
        for root, dirs, files in os.walk(src_path):
            if 'package.xml' in files:
                pkg_name = os.path.basename(root)
                packages.append({
                    'name': pkg_name,
                    'path': root
                })
        return sorted(packages, key=lambda x: x['name'])

    @staticmethod
    def get_launch_files(package_path):
        """Find launch files inside a package."""
        launch_files = []
        for root, dirs, files in os.walk(package_path):
            for file in files:
                if file.endswith('.launch.py') or file.endswith('.launch.xml'):
                    launch_files.append(file)
        return sorted(launch_files)

    @staticmethod
    def get_executables(workspace_path, package_name):
        """Find built executables in the install directory."""
        executables = []
        lib_path = os.path.join(workspace_path, 'install', package_name, 'lib', package_name)
        if os.path.exists(lib_path):
            for file in os.listdir(lib_path):
                file_path = os.path.join(lib_path, file)
                if os.path.isfile(file_path) and os.access(file_path, os.X_OK):
                    # Ignore .so files and cmake artifacts
                    if not file.endswith('.so') and not file.endswith('.a'):
                        executables.append(file)
        return sorted(executables)


class RosLauncherTreeDialog(Gtk.Dialog):
    """Dialog displaying a tree of packages and their launch/run targets."""
    
    __gsignals__ = {
        'command-requested': (GObject.SignalFlags.RUN_LAST, None, (str,)),
    }

    def __init__(self, parent_window, workspace_path, action_type):
        """action_type is either 'launch' or 'run'"""
        super().__init__(
            title=f"Select {'Launch File' if action_type == 'launch' else 'Node'} to {action_type.capitalize()}",
            transient_for=parent_window,
            flags=Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT
        )
        self.workspace_path = workspace_path
        self.action_type = action_type
        self.set_default_size(500, 500)
        self.get_style_context().add_class('ros-dialog')

        self._build_ui()
        self._apply_css()
        self.show_all()

    def _build_ui(self):
        content_area = self.get_content_area()
        content_area.set_spacing(8)
        content_area.set_margin_start(12)
        content_area.set_margin_end(12)
        content_area.set_margin_top(12)
        content_area.set_margin_bottom(12)

        lbl_desc = Gtk.Label(label=f"Workspace: {os.path.basename(self.workspace_path)}")
        lbl_desc.set_halign(Gtk.Align.START)
        lbl_desc.get_style_context().add_class('ros-dialog-subheader')
        content_area.pack_start(lbl_desc, False, False, 0)

        # Tree Store: Package Name (str), Target Name (str), Is Package (bool), Full Command (str)
        self.store = Gtk.TreeStore(str, str, bool, str)
        self.treeview = Gtk.TreeView(model=self.store)
        self.treeview.set_headers_visible(False)
        self.treeview.get_style_context().add_class('ros-list-container')

        renderer = Gtk.CellRendererText()
        column = Gtk.TreeViewColumn("Name", renderer, text=0)
        self.treeview.append_column(column)

        self._populate_tree()

        self.treeview.connect('row-activated', self._on_row_activated)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.add(self.treeview)
        content_area.pack_start(scrolled, True, True, 0)

        self.add_button("Cancel", Gtk.ResponseType.CANCEL)

    def _populate_tree(self):
        packages = RosWorkspaceUtils.get_packages(self.workspace_path)
        for pkg in packages:
            pkg_name = pkg['name']
            targets = []
            if self.action_type == 'launch':
                targets = RosWorkspaceUtils.get_launch_files(pkg['path'])
            else:
                targets = RosWorkspaceUtils.get_executables(self.workspace_path, pkg_name)

            if targets:
                # Add package node
                pkg_iter = self.store.append(None, [f"📦 {pkg_name}", "", True, ""])
                for target in targets:
                    icon = "🚀" if self.action_type == 'launch' else "▶️"
                    cmd = f"ros2 {self.action_type} {pkg_name} {target}\n"
                    # We might need to source first!
                    full_cmd = f"cd {self.workspace_path} && source install/setup.bash && {cmd}"
                    self.store.append(pkg_iter, [f"    {icon} {target}", target, False, full_cmd])

        self.treeview.expand_all()

    def _on_row_activated(self, treeview, path, column):
        model = treeview.get_model()
        iter = model.get_iter(path)
        is_pkg = model.get_value(iter, 2)
        full_cmd = model.get_value(iter, 3)

        if not is_pkg and full_cmd:
            self.emit('command-requested', full_cmd)
            self.response(Gtk.ResponseType.OK)

    def _apply_css(self):
        css = b"""
        .ros-dialog { background-color: #0f172a; color: #e2e8f0; }
        .ros-dialog-subheader { font-size: 14px; font-weight: bold; color: #06b6d4; margin-bottom: 8px;}
        .ros-list-container { background-color: #020617; color: #f8fafc; }
        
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
        """
        style_provider = Gtk.CssProvider()
        style_provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

