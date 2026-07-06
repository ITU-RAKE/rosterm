# ROSTerm - ROS2 Topic Viewer Dialog
# Copyright (C) 2026
# GPL v2 only

"""ros_topic_viewer.py - GTK3 dialog for viewing and interacting with ROS2 topics."""

import subprocess
import threading
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GObject, GLib


class TopicRow(Gtk.ListBoxRow):
    """A row in the topic list."""
    def __init__(self, topic_name, topic_type, parent_dialog):
        super().__init__()
        self.topic_name = topic_name
        self.topic_type = topic_type
        self.parent_dialog = parent_dialog

        self.get_style_context().add_class('ros-list-row')

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        hbox.set_margin_start(12)
        hbox.set_margin_end(12)
        hbox.set_margin_top(8)
        hbox.set_margin_bottom(8)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        
        lbl_name = Gtk.Label(label=topic_name)
        lbl_name.set_halign(Gtk.Align.START)
        lbl_name.get_style_context().add_class('ros-item-title')
        
        lbl_type = Gtk.Label(label=f"Type: {topic_type}")
        lbl_type.set_halign(Gtk.Align.START)
        lbl_type.get_style_context().add_class('ros-item-subtitle')

        vbox.pack_start(lbl_name, False, False, 0)
        vbox.pack_start(lbl_type, False, False, 0)

        hbox.pack_start(vbox, True, True, 0)

        # Buttons
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        
        btn_echo = Gtk.Button(label="Echo")
        btn_echo.connect("clicked", lambda w: self._send_cmd("echo"))
        btn_echo.get_style_context().add_class('ros-btn-action')
        
        btn_info = Gtk.Button(label="Info")
        btn_info.connect("clicked", lambda w: self._send_cmd("info"))
        btn_info.get_style_context().add_class('ros-btn-action')
        
        btn_hz = Gtk.Button(label="Hz")
        btn_hz.connect("clicked", lambda w: self._send_cmd("hz"))
        btn_hz.get_style_context().add_class('ros-btn-action')

        btn_box.pack_start(btn_echo, False, False, 0)
        btn_box.pack_start(btn_info, False, False, 0)
        btn_box.pack_start(btn_hz, False, False, 0)

        hbox.pack_start(btn_box, False, False, 0)
        self.add(hbox)

    def _send_cmd(self, action):
        cmd = f"ros2 topic {action} {self.topic_name}\n"
        self.parent_dialog.emit('command-requested', cmd)
        self.parent_dialog.response(Gtk.ResponseType.OK)


class RosTopicViewerDialog(Gtk.Dialog):
    """Dialog for listing ROS2 topics."""

    __gsignals__ = {
        'command-requested': (GObject.SignalFlags.RUN_LAST, None, (str,)),
    }

    def __init__(self, parent_window):
        super().__init__(
            title="ROS2 Topic Viewer",
            transient_for=parent_window,
            flags=Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT
        )

        self.set_default_size(600, 450)
        self.set_border_width(12)
        self.get_style_context().add_class('ros-dialog')

        self._build_ui()
        self._apply_css()
        self.show_all()

        self._start_loading()

    def _build_ui(self):
        content_area = self.get_content_area()
        content_area.set_spacing(16)

        # Header box
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        
        lbl_title = Gtk.Label(label="Active Topics")
        lbl_title.get_style_context().add_class('ros-dialog-header')
        header_box.pack_start(lbl_title, False, False, 0)

        self.spinner = Gtk.Spinner()
        header_box.pack_start(self.spinner, False, False, 0)
        
        btn_refresh = Gtk.Button(label="↻ Refresh")
        btn_refresh.connect("clicked", lambda w: self._start_loading())
        btn_refresh.get_style_context().add_class('ros-btn-secondary')
        header_box.pack_end(btn_refresh, False, False, 0)

        content_area.pack_start(header_box, False, False, 0)

        # Search Bar
        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Search topics...")
        self.search_entry.connect("search-changed", self._on_search_changed)
        content_area.pack_start(self.search_entry, False, False, 0)

        # List Box
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.listbox.set_filter_func(self._filter_items)
        self.listbox.get_style_context().add_class('ros-list-container')
        
        scrolled.add(self.listbox)
        content_area.pack_start(scrolled, True, True, 0)

        self.add_button("Close", Gtk.ResponseType.CANCEL)

    def _start_loading(self):
        # Clear existing
        for child in self.listbox.get_children():
            self.listbox.remove(child)
            
        self.spinner.start()
        self.spinner.show()
        thread = threading.Thread(target=self._fetch_topics)
        thread.daemon = True
        thread.start()

    def _fetch_topics(self):
        topics = []
        try:
            res = subprocess.run(["ros2", "topic", "list", "-t"], 
                                 capture_output=True, text=True)
            if res.returncode == 0:
                lines = res.stdout.strip().split('\n')
                for line in lines:
                    if not line: continue
                    # format: /topic_name [msg_type]
                    parts = line.split('[')
                    name = parts[0].strip()
                    msg_type = parts[1].strip(']') if len(parts) > 1 else "Unknown"
                    topics.append({'name': name, 'type': msg_type})
        except Exception as e:
            GLib.idle_add(self._on_load_error, str(e))
            return

        GLib.idle_add(self._on_load_success, topics)

    def _on_load_success(self, topics):
        self.spinner.stop()
        self.spinner.hide()

        for t in topics:
            row = TopicRow(t['name'], t['type'], self)
            self.listbox.add(row)

        self.listbox.show_all()

    def _on_load_error(self, err_msg):
        self.spinner.stop()
        self.spinner.hide()
        lbl = Gtk.Label(label=f"Failed to load topics: {err_msg}")
        self.listbox.add(lbl)
        self.listbox.show_all()

    def _on_search_changed(self, entry):
        self.listbox.invalidate_filter()

    def _filter_items(self, row):
        search_text = self.search_entry.get_text().lower()
        if not search_text: return True
        if not hasattr(row, 'topic_name'): return True # For error label
        return search_text in row.topic_name.lower() or search_text in row.topic_type.lower()

    def _apply_css(self):
        css = b"""
        .ros-dialog { background-color: #0f172a; color: #e2e8f0; }
        .ros-dialog-header { font-size: 16px; font-weight: bold; color: #06b6d4; }
        .ros-list-container { background-color: #020617; }
        .ros-list-row { border-bottom: 1px solid #1e293b; }
        .ros-item-title { font-weight: bold; font-size: 13px; color: #f8fafc; }
        .ros-item-subtitle { font-size: 11px; color: #94a3b8; }
        
        button {
            background-image: none;
            background-color: #1e293b;
            color: #e2e8f0;
            border: 1px solid #334155;
            border-radius: 6px;
            padding: 4px 10px;
            font-weight: bold;
            box-shadow: none;
            text-shadow: none;
        }
        button:hover {
            background-color: #334155;
            border-color: #475569;
        }
        
        .ros-btn-action { background-color: #0f172a; color: #38bdf8; border: 1px solid #0f172a; }
        .ros-btn-action:hover { background-color: #1e293b; color: #7dd3fc; border: 1px solid #1e293b; }
        
        .ros-btn-secondary { background-color: transparent; color: #94a3b8; border: 1px solid #334155; }
        .ros-btn-secondary:hover { background-color: #1e293b; color: #f8fafc; }
        """
        style_provider = Gtk.CssProvider()
        style_provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
