# SPDX-License-Identifier: GPL-3.0-only
"""Publish adapter power snapshots from BlueZ signals, shared by all bar instances."""
import json
import signal

from gi.repository import Gio, GLib


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    manager = Gio.DBusObjectManagerClient.new_for_bus_sync(
        Gio.BusType.SYSTEM, Gio.DBusObjectManagerClientFlags.DO_NOT_AUTO_START,
        'org.bluez', '/', None, None, None)
    previous = None

    def publish(*_):
        nonlocal previous
        states = {}
        for obj in manager.get_objects():
            adapter = obj.get_interface('org.bluez.Adapter1')
            if adapter is not None:
                power = adapter.get_cached_property('Powered')
                if power is not None:
                    states[obj.get_object_path()] = power.get_boolean()
        if states != previous:
            print(json.dumps(states), flush=True)
            previous = states

    def properties_changed(_manager, _obj, interface, changed, invalidated):
        if interface.get_interface_name() == 'org.bluez.Adapter1' and (
                changed.lookup_value('Powered', None) is not None or 'Powered' in invalidated):
            publish()

    manager.connect('interface-proxy-properties-changed', properties_changed)
    manager.connect('object-added', publish)
    manager.connect('object-removed', publish)
    manager.connect('interface-added', publish)
    manager.connect('interface-removed', publish)
    manager.connect('notify::name-owner', publish)
    publish()
    GLib.MainLoop().run()


if __name__ == '__main__':
    main()
