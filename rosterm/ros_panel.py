# ROSTerm - ROS2 Side Panel
# Copyright (C) 2026
# GPL v2 only

"""ros_panel.py - Collapsible ROS2 tools side panel for ROSTerm."""

import os
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GObject, Pango

from .config import Config
from .terminator import Terminator
from .prefseditor import PrefsEditor

class RosSettingsDialog(Gtk.Dialog):
    def __init__(self, parent):
        super().__init__(title="ROSTerm Quick Settings", transient_for=parent, flags=Gtk.DialogFlags.MODAL)
        self.add_button(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL)
        self.add_button(Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        self.set_default_size(300, 250)
        self.set_border_width(15)
        
        self.config = Config()
        
        vbox = self.get_content_area()
        vbox.set_spacing(10)
        
        # Font Options
        self.sysfont_chk = Gtk.CheckButton(label="Use system default font")
        self.sysfont_chk.set_active(self.config['use_system_font'])
        self.sysfont_chk.connect('toggled', self._on_sysfont_toggled)
        vbox.pack_start(self.sysfont_chk, False, False, 0)
        
        hbox_font = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox_font.pack_start(Gtk.Label(label="Terminal Font:"), False, False, 0)
        self.font_btn = Gtk.FontButton()
        if self.config['font']:
            self.font_btn.set_font(self.config['font'])
        self.font_btn.set_sensitive(not self.config['use_system_font'])
        hbox_font.pack_start(self.font_btn, True, True, 0)
        vbox.pack_start(hbox_font, False, False, 0)
        
        # Cursor Shape
        hbox_cursor = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox_cursor.pack_start(Gtk.Label(label="Cursor Shape:"), False, False, 0)
        self.cursor_combo = Gtk.ComboBoxText()
        self.cursor_combo.append("block", "Block")
        self.cursor_combo.append("ibeam", "I-Beam")
        self.cursor_combo.append("underline", "Underline")
        self.cursor_combo.set_active_id(self.config['cursor_shape'])
        hbox_cursor.pack_start(self.cursor_combo, True, True, 0)
        vbox.pack_start(hbox_cursor, False, False, 0)
        
        # Cursor Blink
        hbox_blink = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox_blink.pack_start(Gtk.Label(label="Cursor Blinking:"), False, False, 0)
        self.blink_switch = Gtk.Switch()
        self.blink_switch.set_active(self.config['cursor_blink'])
        hbox_blink.pack_start(self.blink_switch, False, False, 0)
        vbox.pack_start(hbox_blink, False, False, 0)
        
        # Separator
        sep = Gtk.Separator()
        sep.set_margin_top(10)
        sep.set_margin_bottom(10)
        vbox.pack_start(sep, False, False, 0)
        
        # Advanced / Keybindings Button
        adv_btn = Gtk.Button(label="Advanced Settings & Shortcuts...")
        adv_btn.connect('clicked', self.on_advanced_clicked)
        vbox.pack_start(adv_btn, False, False, 0)
        
        self.show_all()

    def _on_sysfont_toggled(self, widget):
        self.font_btn.set_sensitive(not widget.get_active())

    def on_advanced_clicked(self, widget):
        self.response(Gtk.ResponseType.APPLY)
        
    def save_settings(self):
        self.config['use_system_font'] = self.sysfont_chk.get_active()
        self.config['font'] = self.font_btn.get_font()
        self.config['cursor_shape'] = self.cursor_combo.get_active_id()
        self.config['cursor_blink'] = self.blink_switch.get_active()
        
        self.config.save()
        Terminator().reconfigure()


class RosToolButton(Gtk.Button):
    """A styled tool button with icon and label that adapts to panel width."""

    def __init__(self, icon_name, label_text, tooltip=""):
        super().__init__()
        self.set_can_focus(False)
        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_tooltip_text(tooltip or label_text)
        self.get_style_context().add_class('ros-tool-button')

        self._icon_name = icon_name
        self._label_text = label_text

        # Content box
        self._box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._box.set_halign(Gtk.Align.START)

        # Icon (always visible)
        self._icon = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.DND)
        self._icon.set_pixel_size(20)
        self._icon.set_halign(Gtk.Align.CENTER)
        self._icon.set_valign(Gtk.Align.CENTER)
        self._icon.set_size_request(30, 30)
        self._box.pack_start(self._icon, False, False, 0)

        # Label (hidden in collapsed mode)
        self._label = Gtk.Label(label=label_text)
        self._label.set_halign(Gtk.Align.START)
        self._label.set_ellipsize(Pango.EllipsizeMode.END)
        self._box.pack_start(self._label, True, True, 0)

        self.add(self._box)
        self.show_all()

    def set_collapsed(self, collapsed):
        """Toggle between icon-only and icon+text mode."""
        if collapsed:
            self._label.hide()
            self._box.set_halign(Gtk.Align.CENTER)
            self._icon.set_halign(Gtk.Align.CENTER)
        else:
            self._label.show()
            self._box.set_halign(Gtk.Align.START)
            self._icon.set_halign(Gtk.Align.START)

    def set_label_text(self, text):
        self._label.set_text(text)
        self.set_tooltip_text(text)


class RosPanel(Gtk.Box):
    """Collapsible ROS2 tools side panel.
    
    Provides quick-access buttons for common ROS2 commands
    and opens dialogs for package creation/management.
    
    Signals:
        command-requested(str): Emitted when a command should be sent to terminal
        package-create-requested(): Emitted to open package creator
        package-manage-requested(): Emitted to open package manager
    """

    __gsignals__ = {
        'command-requested': (GObject.SignalFlags.RUN_LAST, None, (str,)),
        'package-create-requested': (GObject.SignalFlags.RUN_LAST, None, (str,)),
        'package-manage-requested': (GObject.SignalFlags.RUN_LAST, None, ()),
        'topic-viewer-requested': (GObject.SignalFlags.RUN_LAST, None, ()),
        'node-viewer-requested': (GObject.SignalFlags.RUN_LAST, None, ()),
        'launch-viewer-requested': (GObject.SignalFlags.RUN_LAST, None, (str,)),
        'run-viewer-requested': (GObject.SignalFlags.RUN_LAST, None, (str,)),
        'workspace-select-requested': (GObject.SignalFlags.RUN_LAST, None, ()),
        'no-workspace-warning-requested': (GObject.SignalFlags.RUN_LAST, None, ()),
    }

    EXPANDED_WIDTH = 200
    COLLAPSED_WIDTH = 56
    SNAP_THRESHOLD = 130

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.set_name('ros-panel')
        self.get_style_context().add_class('ros-panel')

        self._is_collapsed = False
        self.workspace_path = None

        self._build_ui()
        self._apply_css()

    def set_workspace(self, path):
        """Set the active workspace path and update UI."""
        self.workspace_path = path
        if self.workspace_path:
            name = os.path.basename(self.workspace_path)
            self._btn_ws.set_label_text(name)
        else:
            self._btn_ws.set_label_text("Select Workspace")
            self._btn_ws.set_tooltip_text("Click to select a ROS2 workspace")

    def _build_ui(self):
        """Build the panel UI."""
        # --- Header ---
        self._header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self._header.set_size_request(-1, 40)
        self._header.get_style_context().add_class('ros-panel-header')

        self._title_label = Gtk.Label(label="ROS2 TOOLS")
        self._title_label.get_style_context().add_class('ros-panel-title')
        self._title_label.set_halign(Gtk.Align.CENTER)
        self._title_label.set_hexpand(True)
        self._header.pack_start(self._title_label, True, True, 0)

        # Grid icon for collapsed mode
        self._grid_icon = Gtk.Image.new_from_icon_name("view-grid-symbolic", Gtk.IconSize.BUTTON)
        self._grid_icon.set_pixel_size(24)
        self._grid_icon.set_halign(Gtk.Align.CENTER)
        self._grid_icon.set_hexpand(True)
        self._grid_icon.set_no_show_all(True)
        self._header.pack_start(self._grid_icon, True, True, 0)

        self.pack_start(self._header, False, False, 0)

        # Workspace selector button
        self._btn_ws = RosToolButton("folder-open-symbolic", "Select Workspace")
        self._btn_ws.connect('clicked', lambda w: self.emit('workspace-select-requested'))
        self.pack_start(self._btn_ws, False, False, 0)

        # Separator
        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.get_style_context().add_class('ros-panel-separator')
        self.pack_start(sep, False, False, 0)

        # --- Scrollable Button Area ---
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)

        self._button_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self._button_box.set_margin_top(4)
        self._button_box.set_margin_bottom(4)
        self._button_box.set_margin_start(4)
        self._button_box.set_margin_end(4)

        # --- Command Buttons ---
        self._buttons = {}

        def _on_ws_cmd_clicked(base_cmd):
            if not self.workspace_path:
                self.emit('no-workspace-warning-requested')
            else:
                self.emit('command-requested', f"cd {self.workspace_path} && {base_cmd}\n")

        # Build
        btn = RosToolButton("system-run-symbolic", "Build", "colcon build")
        btn.connect('clicked', lambda w: _on_ws_cmd_clicked('colcon build'))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['build'] = btn

        # Source
        btn = RosToolButton("view-refresh-symbolic", "Source", "source install/setup.bash")
        btn.connect('clicked', lambda w: _on_ws_cmd_clicked('source install/setup.bash'))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['source'] = btn

        # Create Package
        btn = RosToolButton("package-x-generic-symbolic", "Create PKG", "Create ROS2 package")
        btn.connect('clicked', lambda w: self.emit('package-create-requested', self.workspace_path) if self.workspace_path else self.emit('no-workspace-warning-requested'))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['create_pkg'] = btn

        # Package Manager
        btn = RosToolButton("system-software-install-symbolic", "PKG Manager", "Manage ROS2 packages")
        btn.connect('clicked', lambda w: self.emit('package-manage-requested'))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['pkg_manager'] = btn

        # Clean
        btn = RosToolButton("edit-clear-symbolic", "Clean", "rm -rf build install log")
        btn.connect('clicked', lambda w: _on_ws_cmd_clicked('rm -rf build install log'))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['clean'] = btn

        # Launch
        btn = RosToolButton("media-playback-start-symbolic", "Launch", "ros2 launch")
        btn.connect('clicked', lambda w: self.emit('launch-viewer-requested', self.workspace_path or ""))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['launch'] = btn

        # Run Node
        btn = RosToolButton("application-x-executable-symbolic", "Run Node", "ros2 run")
        btn.connect('clicked', lambda w: self.emit('run-viewer-requested', self.workspace_path or ""))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['run'] = btn

        # Topic List (new!)
        btn = RosToolButton("network-wireless-symbolic", "Topics", "View ROS2 Topics")
        btn.connect('clicked', lambda w: self.emit('topic-viewer-requested'))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['topics'] = btn

        # Node List (new!)
        btn = RosToolButton("network-workgroup-symbolic", "Nodes", "View ROS2 Nodes")
        btn.connect('clicked', lambda w: self.emit('node-viewer-requested'))
        self._button_box.pack_start(btn, False, False, 0)
        self._buttons['nodes'] = btn

        scroll.add(self._button_box)
        self.pack_start(scroll, True, True, 0)

        # --- Bottom Section ---
        bottom_sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        bottom_sep.get_style_context().add_class('ros-panel-separator')
        self.pack_start(bottom_sep, False, False, 0)
        # Settings button at bottom
        self._btn_settings = RosToolButton("preferences-system-symbolic", "Settings", "ROSTerm Preferences")
        self._btn_settings.get_style_context().add_class('ros-settings-button')
        self._btn_settings.connect('clicked', self._on_settings_clicked)
        self.pack_start(self._btn_settings, False, False, 4)

        self.show_all()

    def _on_settings_clicked(self, widget):
        dialog = RosSettingsDialog(self.get_toplevel())
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            dialog.save_settings()
            dialog.destroy()
        elif response == Gtk.ResponseType.APPLY:
            dialog.destroy()
            term = Terminator().last_focused_term
            if not term and Terminator().terminals:
                term = Terminator().terminals[0]
            PrefsEditor(term)
        else:
            dialog.destroy()

    def get_settings_button(self):
        """Return the settings button for external connection."""
        return self._btn_settings
    def do_size_allocate(self, allocation):
        """Handle panel resize — toggle collapsed mode."""
        Gtk.Box.do_size_allocate(self, allocation)

        was_collapsed = self._is_collapsed
        self._is_collapsed = allocation.width < self.SNAP_THRESHOLD

        if was_collapsed != self._is_collapsed:
            self._update_collapsed_state()

    def _update_collapsed_state(self):
        """Update UI for collapsed/expanded state."""
        if self._is_collapsed:
            self._title_label.hide()
            self._grid_icon.show()
            self._btn_ws.hide()
        else:
            self._title_label.show()
            self._grid_icon.hide()
            self._btn_ws.show()

        for btn in self._buttons.values():
            btn.set_collapsed(self._is_collapsed)
        self._btn_settings.set_collapsed(self._is_collapsed)
    def _apply_css(self):
        """Apply custom CSS styling to the panel."""
        css = b"""
        .ros-panel {
            background-color: #0f172a;
        }

        .ros-panel-header {
            background-color: #020617;
            padding: 0 8px;
        }

        .ros-panel-title {
            color: #06b6d4;
            font-weight: bold;
            font-size: 11px;
            letter-spacing: 2px;
        }

        .ros-panel-separator {
            background-color: #1e293b;
            min-height: 1px;
        }

        .ros-tool-button {
            background-color: transparent;
            color: #94a3b8;
            border: none;
            border-radius: 6px;
            padding: 8px 12px;
            min-height: 36px;
            transition: all 150ms ease;
        }

        .ros-tool-button:hover {
            background-color: rgba(6, 182, 212, 0.1);
            color: #06b6d4;
        }

        .ros-tool-button:active {
            background-color: rgba(6, 182, 212, 0.2);
        }

        .ros-settings-button {
            color: #64748b;
        }

        .ros-settings-button:hover {
            color: #94a3b8;
            background-color: rgba(100, 116, 139, 0.1);
        }

        /* Scrollbar styling */
        .ros-panel scrollbar {
            background-color: transparent;
        }

        .ros-panel scrollbar slider {
            background-color: #334155;
            border-radius: 4px;
            min-width: 4px;
            min-height: 30px;
        }

        .ros-panel scrollbar slider:hover {
            background-color: #06b6d4;
        }
        """

        style_provider = Gtk.CssProvider()
        style_provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 10
        )
