#!/usr/bin/env python3
import dbus

bus = dbus.SystemBus()

# Get list of services on the bus
print("All connections on system D-Bus:")
try:
    dbus_obj = bus.get_object('org.freedesktop.DBus', '/org/freedesktop/DBus')
    dbus_iface = dbus.Interface(dbus_obj, 'org.freedesktop.DBus')
    connections = dbus_iface.ListNames()
    
    for conn in connections:
        print(f"  {conn}")
        
    print("\n\nLooking for /org/pocketbot on each connection...")
    for conn in connections:
        try:
            obj = bus.get_object(conn, '/org/pocketbot')
            print(f"  Found /org/pocketbot on connection: {conn}")
            break
        except:
            pass
            
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
