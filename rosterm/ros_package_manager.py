# ROSTerm - ROS2 Package Manager Dialog
# Copyright (C) 2026
# GPL v2 only

"""ros_package_manager.py - GTK3 dialog for managing ROS2 packages."""

import os
import subprocess
import threading
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GObject, GLib


class PackageRow(Gtk.ListBoxRow):
    """A row in the package list box."""

    def __init__(self, pkg_name, description, is_installed, parent_dialog):
        super().__init__()
        self.pkg_name = pkg_name
        self.is_installed = is_installed
        self.parent_dialog = parent_dialog

        self.get_style_context().add_class('ros-pkg-row')

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        hbox.set_margin_start(12)
        hbox.set_margin_end(12)
        hbox.set_margin_top(8)
        hbox.set_margin_bottom(8)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        
        lbl_name = Gtk.Label(label=pkg_name)
        lbl_name.set_halign(Gtk.Align.START)
        lbl_name.get_style_context().add_class('ros-pkg-name')
        
        lbl_desc = Gtk.Label(label=description)
        lbl_desc.set_halign(Gtk.Align.START)
        lbl_desc.set_line_wrap(True)
        lbl_desc.set_max_width_chars(60)
        lbl_desc.get_style_context().add_class('ros-pkg-desc')

        vbox.pack_start(lbl_name, False, False, 0)
        vbox.pack_start(lbl_desc, False, False, 0)

        hbox.pack_start(vbox, True, True, 0)

        self.btn_action = Gtk.Button()
        self.btn_action.set_valign(Gtk.Align.CENTER)
        self.btn_action.connect("clicked", self._on_action_clicked)
        self._update_button()

        hbox.pack_start(self.btn_action, False, False, 0)
        self.add(hbox)

    def _update_button(self):
        ctx = self.btn_action.get_style_context()
        if self.is_installed:
            self.btn_action.set_label("Uninstall")
            ctx.remove_class('ros-btn-install')
            ctx.add_class('ros-btn-uninstall')
        else:
            self.btn_action.set_label("Install")
            ctx.remove_class('ros-btn-uninstall')
            ctx.add_class('ros-btn-install')

    def _on_action_clicked(self, widget):
        cmd = ""
        if self.is_installed:
            cmd = f"sudo apt remove -y {self.pkg_name}\n"
        else:
            cmd = f"sudo apt install -y {self.pkg_name}\n"
            
        self.parent_dialog.emit('command-requested', cmd)
        self.parent_dialog.response(Gtk.ResponseType.OK)


class RosPackageManagerDialog(Gtk.Dialog):
    """Dialog for listing and installing/removing ROS2 packages."""

    __gsignals__ = {
        'command-requested': (GObject.SignalFlags.RUN_LAST, None, (str,)),
    }

    def __init__(self, parent_window):
        super().__init__(
            title="ROS2 Package Manager",
            transient_for=parent_window,
            flags=Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT
        )

        self.set_default_size(600, 500)
        self.set_border_width(12)
        self.get_style_context().add_class('ros-dialog')

        self.all_packages = []

        self._build_ui()
        self._apply_css()
        self.show_all()

        # Start loading packages in background
        self._start_loading()

    def _build_ui(self):
        content_area = self.get_content_area()
        content_area.set_spacing(16)

        # Header box
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        
        lbl_title = Gtk.Label(label="Package Manager")
        lbl_title.get_style_context().add_class('ros-dialog-header')
        header_box.pack_start(lbl_title, False, False, 0)

        self.spinner = Gtk.Spinner()
        header_box.pack_start(self.spinner, False, False, 0)
        
        content_area.pack_start(header_box, False, False, 0)

        # Search Bar
        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Search ROS2 packages...")
        self.search_entry.connect("search-changed", self._on_search_changed)
        content_area.pack_start(self.search_entry, False, False, 0)

        # List Box
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.listbox.set_filter_func(self._filter_packages)
        self.listbox.get_style_context().add_class('ros-pkg-list')
        
        scrolled.add(self.listbox)
        content_area.pack_start(scrolled, True, True, 0)

        # Bottom buttons
        self.add_button("Close", Gtk.ResponseType.CANCEL)

    def _start_loading(self):
        self.spinner.start()
        self.search_entry.set_sensitive(False)
        thread = threading.Thread(target=self._fetch_packages)
        thread.daemon = True
        thread.start()

    def _fetch_packages(self):
        """Run apt-cache and dpkg in background to get packages."""
        distro = os.environ.get("ROS_DISTRO")
        if not distro:
            if os.path.exists("/opt/ros"):
                dirs = os.listdir("/opt/ros")
                if dirs:
                    distro = dirs[0]
        
        if not distro:
            GLib.idle_add(self._on_load_error, "ROS_DISTRO not found")
            return

        installed = set()
        try:
            res = subprocess.run(["dpkg-query", "-f", "${Package}\\n", "-W"], 
                                 capture_output=True, text=True)
            if res.returncode == 0:
                installed = set(res.stdout.strip().split('\n'))
        except Exception:
            pass

        packages = []
        try:
            search_pattern = f"^ros-{distro}-"
            res = subprocess.run(["apt-cache", "search", search_pattern], 
                                 capture_output=True, text=True)
            if res.returncode == 0:
                lines = res.stdout.strip().split('\n')
                for line in lines:
                    if ' - ' in line:
                        parts = line.split(' - ', 1)
                        packages.append({
                            'name': parts[0].strip(),
                            'desc': parts[1].strip(),
                            'installed': parts[0].strip() in installed
                        })
        except Exception as e:
            GLib.idle_add(self._on_load_error, str(e))
            return

        GLib.idle_add(self._on_load_success, packages)

    def _on_load_success(self, packages):
        self.spinner.stop()
        self.spinner.hide()
        self.search_entry.set_sensitive(True)
        self.all_packages = packages

        for pkg in packages:
            row = PackageRow(pkg['name'], pkg['desc'], pkg['installed'], self)
            self.listbox.add(row)

        self.listbox.show_all()

    def _on_load_error(self, err_msg):
        self.spinner.stop()
        self.spinner.hide()
        dialog = Gtk.MessageDialog(
            transient_for=self,
            flags=0,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.OK,
            text="Error loading packages"
        )
        dialog.format_secondary_text(err_msg)
        dialog.run()
        dialog.destroy()

    def _on_search_changed(self, entry):
        self.listbox.invalidate_filter()

    def _filter_packages(self, row):
        search_text = self.search_entry.get_text().lower()
        if not search_text:
            return True
        return search_text in row.pkg_name.lower() or search_text in row.get_child().get_children()[0].get_children()[1].get_text().lower()

    def _apply_css(self):
        css = b"""
        .ros-dialog { background-color: #0f172a; color: #e2e8f0; }
        .ros-dialog-header { font-size: 16px; font-weight: bold; color: #06b6d4; }
        .ros-pkg-list { background-color: #020617; }
        .ros-pkg-row { border-bottom: 1px solid #1e293b; }
        .ros-pkg-name { font-weight: bold; font-size: 13px; color: #f8fafc; }
        .ros-pkg-desc { font-size: 11px; color: #94a3b8; }
        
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
        
        .ros-btn-install { background-color: #06b6d4; color: #0f172a; border-color: #06b6d4; }
        .ros-btn-install:hover { background-color: #22d3ee; }
        
        .ros-btn-uninstall { background-color: #ef4444; color: white; border-color: #ef4444; }
        .ros-btn-uninstall:hover { background-color: #f87171; }
        """
        style_provider = Gtk.CssProvider()
        style_provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
