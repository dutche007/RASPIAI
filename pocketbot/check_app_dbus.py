#!/usr/bin/env python3
"""Check if Application object is on D-Bus"""

import dbus
import sys

try:
    bus = dbus.SystemBus()
    obj = bus.get_object('org.pocketbot', '/org/pocketbot')
    print("Found org.pocketbot on system bus")
    iface = dbus.Interface(obj, 'org.freedesktop.DBus.Introspectable')
    xml = iface.Introspect()
    if 'ObjectManager' in xml:
        print("ObjectManager interface is present")
        print("\nFull introspection:")
        print(xml[:500])
    else:
        print("ObjectManager interface NOT found!")
except DBusException as e:
    print(f"Could not find org.pocketbot on D-Bus: {e}")
    sys.exit(1)
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
