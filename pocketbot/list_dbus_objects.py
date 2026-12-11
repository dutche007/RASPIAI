#!/usr/bin/env python3
import dbus

bus = dbus.SystemBus()
bluez = bus.get_object('org.bluez', '/')
om = dbus.Interface(bluez, 'org.freedesktop.DBus.ObjectManager')

objects = om.GetManagedObjects()
print("All objects under org.bluez:")
for path in sorted(objects.keys()):
    obj = objects[path]
    interfaces = list(obj.keys())
    print(f"{path}")
    for iface in interfaces:
        print(f"  - {iface}")
