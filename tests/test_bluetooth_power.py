"""Exercise the real power observer against a private D-Bus service."""
import importlib.util
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import unittest

OBSERVER = Path(__file__).resolve().parents[1] / 'overlays/stark.bluetooth/events/adapter_power.py'
ADAPTER = '/org/bluez/hci0'


def sample(process):
    if not select.select([process.stdout], [], [], 5)[0]:
        raise AssertionError('Timed out waiting for a power snapshot')
    return json.loads(process.stdout.readline())


def isolated_test():
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib
    import threading

    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    name = dbus.service.BusName('org.bluez', bus=bus)

    class Objects(dbus.service.Object):
        @dbus.service.method('org.freedesktop.DBus.ObjectManager', out_signature='a{oa{sa{sv}}}')
        def GetManagedObjects(self):
            return {ADAPTER: {'org.bluez.Adapter1': {'Powered': dbus.Boolean(False)}}}

        @dbus.service.signal('org.freedesktop.DBus.ObjectManager', signature='oas')
        def InterfacesRemoved(self, path, interfaces):
            pass

    class Radio(dbus.service.Object):
        @dbus.service.signal('org.freedesktop.DBus.Properties', signature='sa{sv}as')
        def PropertiesChanged(self, interface, changed, invalidated):
            pass

    objects = Objects(name, '/')
    radio = Radio(name, ADAPTER)
    loop = GLib.MainLoop()
    dispatcher = threading.Thread(target=loop.run)
    dispatcher.start()
    env = dict(os.environ, DBUS_SYSTEM_BUS_ADDRESS=os.environ['DBUS_SESSION_BUS_ADDRESS'])
    try:
        with subprocess.Popen([sys.executable, '-I', OBSERVER], env=env, stdout=subprocess.PIPE) as proc:
            try:
                assert sample(proc) == {ADAPTER: False}
                for power in (True, False):
                    radio.PropertiesChanged('org.bluez.Adapter1', {'Powered': dbus.Boolean(power)}, [])
                    assert sample(proc) == {ADAPTER: power}
                objects.InterfacesRemoved(ADAPTER, ['org.bluez.Adapter1'])
                assert sample(proc) == {}
            finally:
                proc.terminate()
    finally:
        loop.quit()
        dispatcher.join()


class PowerTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('dbus-run-session') and importlib.util.find_spec('dbus')
                         and importlib.util.find_spec('gi'), 'private D-Bus test dependencies unavailable')
    def test_power_updates_without_devices_or_polling(self):
        subprocess.run(['dbus-run-session', '--', sys.executable, '-B', __file__, '--private'],
                       check=True, timeout=25)


if __name__ == '__main__':
    if sys.argv[1:] == ['--private']:
        isolated_test()
    else:
        unittest.main()
