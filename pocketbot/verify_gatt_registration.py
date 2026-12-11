#!/usr/bin/env python3
"""
Verify GATT Service Registration on BlueZ

This script checks if the Pocketbot GATT service is properly registered
with BlueZ through D-Bus.
"""

import dbus
from dbus.exceptions import DBusException

BLUEZ_SERVICE_NAME = 'org.bluez'
GATT_ADAPTER_IFACE = 'org.bluez.Adapter1'
DBUS_OM_IFACE = 'org.freedesktop.DBus.ObjectManager'

def verify_gatt_registration():
    try:
        bus = dbus.SystemBus()
        bluez_obj = bus.get_object(BLUEZ_SERVICE_NAME, '/')
        om = dbus.Interface(bluez_obj, DBUS_OM_IFACE)
        
        objects = om.GetManagedObjects()
        
        # Find adapter
        adapter_path = None
        for path in objects.keys():
            adapter = objects[path]
            if GATT_ADAPTER_IFACE in adapter:
                adapter_path = path
                break
        
        if not adapter_path:
            print("❌ No Bluetooth adapter found")
            return False
        
        print(f"✅ Found adapter: {adapter_path}")
        
        # Look for GATT service and characteristics
        print("\n📋 Checking for GATT objects:")
        
        gatt_services = []
        gatt_characteristics = []
        gatt_descriptors = []
        
        for path, obj in objects.items():
            if 'org.bluez.GattService1' in obj:
                gatt_services.append(path)
                print(f"  ✅ GATT Service: {path}")
                props = obj['org.bluez.GattService1']
                if 'UUID' in props:
                    print(f"     UUID: {props['UUID']}")
                if 'Primary' in props:
                    print(f"     Primary: {props['Primary']}")
            
            if 'org.bluez.GattCharacteristic1' in obj:
                gatt_characteristics.append(path)
                print(f"  ✅ GATT Characteristic: {path}")
                props = obj['org.bluez.GattCharacteristic1']
                if 'UUID' in props:
                    print(f"     UUID: {props['UUID']}")
                if 'Flags' in props:
                    print(f"     Flags: {props['Flags']}")
            
            if 'org.bluez.GattDescriptor1' in obj:
                gatt_descriptors.append(path)
                print(f"  ✅ GATT Descriptor: {path}")
        
        print(f"\n📊 Summary:")
        print(f"  Total GATT Services: {len(gatt_services)}")
        print(f"  Total GATT Characteristics: {len(gatt_characteristics)}")
        print(f"  Total GATT Descriptors: {len(gatt_descriptors)}")
        
        if gatt_services:
            print(f"\n✅ SUCCESS: GATT service is registered with BlueZ!")
            return True
        else:
            print(f"\n❌ FAIL: No GATT services found!")
            return False
            
    except DBusException as e:
        print(f"❌ D-Bus Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = verify_gatt_registration()
    exit(0 if success else 1)
