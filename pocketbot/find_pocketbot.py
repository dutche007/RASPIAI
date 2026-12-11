#!/usr/bin/env python3
"""Check if /org/pocketbot objects are on any bus"""

import dbus
import sys

# Try system bus
try:
    bus = dbus.SystemBus()
    for name in [':1.0', ':1.1', ':1.2', ':1.750', ':1.756']:
        try:
            obj = bus.get_object(name, '/org/pocketbot')
            print(f"Found /org/pocketbot on connection {name}")
            break
        except:
            pass
except Exception as e:
    print(f"Error on system bus: {e}")

# Try session bus
try:
    bus = dbus.SessionBus()
    for name in [':1.0', ':1.1', ':1.2', ':1.750', ':1.756']:
        try:
            obj = bus.get_object(name, '/org/pocketbot')
            print(f"Found /org/pocketbot on session bus connection {name}")
            break
        except:
            pass
except Exception as e:
    print(f"Error on session bus: {e}")

print("Could not find /org/pocketbot on any bus")
