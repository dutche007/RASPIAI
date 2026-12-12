#!/usr/bin/env python3
"""
Direct test - Inject tool requests into the running GATT server via GLib event loop
"""

import sys
import time
import gi

gi.require_version('GLib', '2.0')
from gi.repository import GLib

def test_via_dbus():
    """
    Attempt to access the GATT server via D-Bus and send tool requests
    """
    import dbus
    import json
    
    logger_print("[TEST] Attempting to send tool requests...")
    
    # Connect to system bus
    bus = dbus.SystemBus()
    
    # Try to find and use the GATT service to send test requests
    # Unfortunately, this is complex because the service is running in its own process
    
    # Instead, let's just trigger tool requests by writing to B002 if we can find it
    
    try:
        om = dbus.Interface(
            bus.get_object('org.bluez', '/'),
            'org.freedesktop.DBus.ObjectManager'
        )
        
        objects = om.GetManagedObjects()
        
        # Find B002
        b002_path = None
        for path, ifaces in objects.items():
            if 'org.bluez.GattCharacteristic1' in ifaces:
                props = ifaces['org.bluez.GattCharacteristic1']
                if props.get('UUID', '').lower() == '0000b002-0000-1000-8000-00805f9b34fb':
                    b002_path = path
                    logger_print(f"[D-Bus] Found B002 at {path}")
                    break
        
        if b002_path:
            # Try to write to B002
            char_proxy = bus.get_object('org.bluez', b002_path)
            char_iface = dbus.Interface(char_proxy, 'org.bluez.GattCharacteristic1')
            
            # Send test tool request
            request = {
                "type": "tool_request",
                "id": 0,
                "tool": "get_device_info",
                "args": {}
            }
            
            json_str = json.dumps(request)
            data = dbus.Array([dbus.Byte(ord(c)) for c in json_str])
            
            logger_print(f"[D-Bus] Writing to B002: {json_str}")
            char_iface.WriteValue(data, {})
            logger_print("[D-Bus] Write succeeded!")
            return True
        else:
            logger_print("[D-Bus] B002 not found in managed objects")
            return False
            
    except Exception as e:
        logger_print(f"[D-Bus] Error: {e}")
        return False


def logger_print(msg):
    """Print with timestamp"""
    import datetime
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


if __name__ == '__main__':
    logger_print("Starting tool request test...")
    
    if test_via_dbus():
        logger_print("✓ Test request sent")
        logger_print("\nWait 2-3 seconds for phone to respond...")
        time.sleep(3)
        
        logger_print("Check GATT server log:")
        logger_print("  tail -20 /home/bob/pocketbot/gatt_server.log")
        
        sys.exit(0)
    else:
        logger_print("❌ Test failed")
        sys.exit(1)
