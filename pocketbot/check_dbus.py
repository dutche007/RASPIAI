#!/usr/bin/env python3
"""Check dbus availability."""
try:
    import dbus
    print("✅ dbus-python available")
    print(f"   dbus version: {dbus.__version__}")
except ImportError as e:
    print(f"❌ dbus-python not available: {e}")

try:
    import dbus.service
    print("✅ dbus.service available")
except ImportError as e:
    print(f"❌ dbus.service not available: {e}")

try:
    import dbus.mainloop.glib
    print("✅ dbus.mainloop.glib available")
except ImportError as e:
    print(f"❌ dbus.mainloop.glib not available: {e}")
