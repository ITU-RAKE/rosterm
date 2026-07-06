#!/usr/bin/python3
#
#    ROSTerm - ROS2 Terminal Emulator (Terminator Fork)
#    Based on Terminator by Chris Jones <cmsj@tenshu.net>
#    Copyright (C) 2006-2010  cmsj@tenshu.net
#
#    This program is free software; you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation, version 2 only.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with this program; if not, write to the Free Software
#    Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301  
#    USA

"""ROSTerm - A ROS2-focused terminal emulator based on Terminator."""

import sys
import os
import psutil
import pwd
try:
    ORIGCWD = os.getcwd()
except OSError:
    ORIGCWD = os.path.expanduser("~")

# Ensure our package is importable
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(SCRIPT_DIR)
if PARENT_DIR not in sys.path:
    sys.path.insert(0, PARENT_DIR)

# Check we have simple basics like Gtk+ and a valid $DISPLAY
try:
    import gi
    gi.require_version('Gtk','3.0')
    # pylint: disable-msg=W0611
    from gi.repository import Gtk, Gdk

    if Gdk.Display.get_default() == None:
        print('You need to run ROSTerm in an X/Wayland environment. ' \
              'Make sure $DISPLAY is properly set')
        sys.exit(1)

except ImportError:
    print('You need to install the python bindings for ' \
           'gobject, gtk and pango to run ROSTerm.')
    sys.exit(1)

from rosterm import optionparse
from rosterm.terminator import Terminator
from rosterm.factory import Factory
from rosterm.version import APP_NAME, APP_VERSION
from rosterm.util import dbg, err
from rosterm.layoutlauncher import LayoutLauncher
from rosterm.configjson import ConfigJson

if __name__ == '__main__':
    # Workaround for IBus interfering with broadcast when using dead keys
    username = pwd.getpwuid(os.getuid()).pw_name
    ibus_running = [p for p in psutil.process_iter() if p.name() == 'ibus-daemon' and p.username() == username]
    ibus_running = len(ibus_running) > 0
    if ibus_running:
        os.environ['IBUS_DISABLE_SNOOPER']='1'

    dbus_service = None

    dbg ("%s starting up, version %s" % (APP_NAME, APP_VERSION))
  
    OPTIONS, dbus_options = optionparse.parse_options()
    if OPTIONS.configjson:
        configjson = ConfigJson()
        layoutname = configjson.extend_config(OPTIONS.configjson)
        if layoutname and ((not OPTIONS.layout) or OPTIONS.layout == 'default'):
            OPTIONS.layout = layoutname
            if not OPTIONS.profile:
               OPTIONS.profile = configjson.get_profile_to_use()
    
    TERMINATOR = Terminator()
    TERMINATOR.set_origcwd(ORIGCWD)

    if OPTIONS.select:
        # launch gui, return selection
        LAYOUTLAUNCHER = LayoutLauncher()
    else:
        # Attempt to import our dbus server. If one exists already we will just
        # connect to that and ask for a new window. If not, we will create one and
        # continue.
        try:
            if OPTIONS.nodbus:
                dbg('dbus disabled by command line')
                raise ImportError
            from rosterm import ipc
            import dbus
            try:
                dbus_service = ipc.DBusService()
            except ipc.DBusException:
                dbg('Unable to become master process, operating via DBus')
                if OPTIONS.working_directory is None:
                    OPTIONS.working_directory = ORIGCWD
                    dbus_options['working_directory'] = ORIGCWD
                optionslist = dbus.Dictionary(dbus_options, signature='ss')
                if OPTIONS.new_tab:
                    dbg('Requesting a new tab')
                    ipc.new_tab_cmdline(optionslist)
                elif OPTIONS.unhide:
                    print('requesting to unhide windows')
                    ipc.unhide_cmdline(optionslist)
                else:
                    dbg('Requesting a new window')
                    ipc.new_window_cmdline(optionslist)
                sys.exit()
        except ImportError:
            dbg('dbus not imported')
            pass

        MAKER = Factory()
        TERMINATOR.set_dbus_data(dbus_service)
        TERMINATOR.reconfigure()
        TERMINATOR.ibus_running = ibus_running

        try:
            dbg('Creating a terminal with layout: %s' % OPTIONS.layout)
            TERMINATOR.create_layout(OPTIONS.layout)
        except (KeyError, ValueError) as ex:
            err('layout creation failed, creating a window ("%s")' % ex)
            TERMINATOR.new_window()
        TERMINATOR.layout_done()

    if OPTIONS.debug and OPTIONS.debug >= 2:
        from rosterm import debugserver
        # pylint: disable-msg=W0611
        import threading

        Gdk.threads_init()
        (DEBUGTHREAD, DEBUGSVR) = debugserver.spawn(locals())
        TERMINATOR.debug_address = DEBUGSVR.server_address

    try:
        Gtk.main()
    except KeyboardInterrupt:
        pass
