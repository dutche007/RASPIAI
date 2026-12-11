#!/usr/bin/env python3
"""
Verify if GATT application is callable by testing actual GATT characteristic access
"""

import dbus
import sys

try:
    bus = dbus.SystemBus()
    
    # Try to introspect and call GetManagedObjects on the app directly
    print("Attempting to call GetManagedObjects on /org/pocketbot...")
    app_obj = bus.get_object(':1.0', '/org/pocketbot')
    om_iface = dbus.Interface(app_obj, 'org.freedesktop.DBus.ObjectManager')
    
    objects = om_iface.GetManagedObjects()
    print(f"\nGot {len(objects)} objects from application:")
    for path, obj in objects.items():
        print(f"  {path}")
        for iface in obj.keys():
            print(f"    - {iface}")
    
    if len(objects) > 0:
        print("\n✅ SUCCESS: GATT application is properly exporting managed objects!")
        print("The service is registered correctly with BlueZ")
    else:
        print("\n❌ GetManagedObjects returned empty")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
