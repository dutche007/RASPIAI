#!/usr/bin/env python3
"""
Pocketbot BLE D-Bus Diagnostic Tool

Tests:
1. Is the application object exported on the system bus?
2. Does the object implement ObjectManager.GetManagedObjects()?
3. Can we call it successfully?
4. Does BlueZ actually have the GATT application registered?
5. Are characteristics accessible?
"""

import dbus
import sys
import time

def test_1_object_on_dbus():
    """Test 1: Is /org/pocketbot exported on system bus?"""
    print("\n" + "="*70)
    print("TEST 1: Check if /org/pocketbot is exported on D-Bus")
    print("="*70)
    
    try:
        bus = dbus.SystemBus()
        
        # Try to get the object from the current process
        # First, find which connection has /org/pocketbot
        dbus_obj = bus.get_object('org.freedesktop.DBus', '/org/freedesktop/DBus')
        dbus_iface = dbus.Interface(dbus_obj, 'org.freedesktop.DBus')
        connections = dbus_iface.ListNames()
        
        found_connection = None
        for conn in connections:
            if conn.startswith(':'):  # Only check unique names (not well-known names)
                try:
                    obj = bus.get_object(conn, '/org/pocketbot', cache_attrs=False)
                    # Try to introspect
                    introspect_iface = dbus.Interface(obj, 'org.freedesktop.DBus.Introspectable')
                    xml = introspect_iface.Introspect()
                    if 'ObjectManager' in xml:
                        found_connection = conn
                        print(f"✓ Found /org/pocketbot on connection: {conn}")
                        print(f"✓ ObjectManager interface is exported")
                        return bus, found_connection
                except:
                    pass
        
        if not found_connection:
            print("✗ Could not find /org/pocketbot on any D-Bus connection")
            return None, None
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return None, None


def test_2_getmanagedobjects(bus, connection):
    """Test 2: Can we call GetManagedObjects()?"""
    print("\n" + "="*70)
    print("TEST 2: Call GetManagedObjects() on application")
    print("="*70)
    
    if not bus or not connection:
        print("✗ Skipped (application not found on D-Bus)")
        return False
    
    try:
        obj = bus.get_object(connection, '/org/pocketbot')
        om_iface = dbus.Interface(obj, 'org.freedesktop.DBus.ObjectManager')
        
        objects = om_iface.GetManagedObjects()
        print(f"✓ GetManagedObjects() succeeded")
        print(f"✓ Returned {len(objects)} managed objects:")
        
        for path, obj_dict in objects.items():
            print(f"\n  {path}")
            for iface_name in obj_dict.keys():
                print(f"    - {iface_name}")
        
        return len(objects) > 0
        
    except Exception as e:
        print(f"✗ Error calling GetManagedObjects(): {e}")
        return False


def test_3_bluez_registration():
    """Test 3: Does BlueZ have /org/pocketbot registered?"""
    print("\n" + "="*70)
    print("TEST 3: Check BlueZ's view of registered applications")
    print("="*70)
    
    try:
        bus = dbus.SystemBus()
        
        # Query BlueZ to see registered applications
        # (This is implicit - we just check if GetManagedObjects on the adapter shows our services)
        bluez = bus.get_object('org.bluez', '/')
        om_iface = dbus.Interface(bluez, 'org.freedesktop.DBus.ObjectManager')
        
        objects = om_iface.GetManagedObjects()
        
        gatt_services = []
        gatt_chars = []
        
        for path in objects.keys():
            if 'GattService1' in objects[path]:
                gatt_services.append(path)
            if 'GattCharacteristic1' in objects[path]:
                gatt_chars.append(path)
        
        print(f"✓ BlueZ reports {len(gatt_services)} GATT services")
        print(f"✓ BlueZ reports {len(gatt_chars)} GATT characteristics")
        
        # Check specifically for Pocketbot service
        pocketbot_service = None
        for service_path in gatt_services:
            if 'pocketbot' in service_path.lower():
                pocketbot_service = service_path
                print(f"✓ Found Pocketbot service: {service_path}")
                break
        
        if not pocketbot_service:
            print("✗ Pocketbot GATT service not found in BlueZ's managed objects")
            print("  (This is expected if services are registered externally)")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def test_4_characteristics(bus, connection):
    """Test 4: Can we access characteristics?"""
    print("\n" + "="*70)
    print("TEST 4: Try to access characteristic methods")
    print("="*70)
    
    if not bus or not connection:
        print("✗ Skipped (application not found on D-Bus)")
        return False
    
    try:
        obj = bus.get_object(connection, '/org/pocketbot')
        om_iface = dbus.Interface(obj, 'org.freedesktop.DBus.ObjectManager')
        objects = om_iface.GetManagedObjects()
        
        # Find first characteristic
        char_path = None
        for path in objects.keys():
            if 'char' in path and 'GattCharacteristic1' in objects[path]:
                char_path = path
                break
        
        if not char_path:
            print("✗ No characteristics found")
            return False
        
        print(f"✓ Found characteristic: {char_path}")
        
        # Try to call GetAll on it
        char_obj = bus.get_object(connection, char_path)
        props_iface = dbus.Interface(char_obj, 'org.freedesktop.DBus.Properties')
        props = props_iface.GetAll('org.bluez.GattCharacteristic1')
        
        print(f"✓ Successfully called GetAll on characteristic")
        print(f"  UUID: {props.get('UUID', 'N/A')}")
        print(f"  Flags: {props.get('Flags', 'N/A')}")
        print(f"  Notifying: {props.get('Notifying', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("\n" + "#"*70)
    print("# POCKETBOT BLE D-BUS DIAGNOSTIC")
    print("#"*70)
    
    # Test 1
    bus, connection = test_1_object_on_dbus()
    
    # Test 2
    has_objects = test_2_getmanagedobjects(bus, connection)
    
    # Test 3
    test_3_bluez_registration()
    
    # Test 4
    test_4_characteristics(bus, connection)
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    
    if bus and connection:
        print("✓ Application is exported on D-Bus")
        if has_objects:
            print("✓ Application has managed objects (GATT services/characteristics)")
            print("\n✅ DIAGNOSIS: D-Bus export is working correctly")
            print("   The application is properly registered.")
            print("   If Buddy Companion can't find it, the issue is in:")
            print("   - Advertisement (service UUID not broadcast)")
            print("   - Bluetooth adapter settings")
            print("   - Android app scan filter")
        else:
            print("✗ Application returns no managed objects from GetManagedObjects()")
            print("\n❌ DIAGNOSIS: GATT services not being exported correctly")
    else:
        print("✗ Application not found on D-Bus")
        print("   Possible causes:")
        print("   - Server process crashed")
        print("   - Server hasn't fully initialized")
        print("   - Server is on a different bus or connection")
        print("\n❌ DIAGNOSIS: Check if gatt_server_complete.py is running")


if __name__ == '__main__':
    main()
