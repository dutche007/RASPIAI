#!/usr/bin/env python3
"""
Test script to send a BLE notification from Pi to connected Android phone
Tests B001 (read/notify) characteristic
"""

import dbus
import dbus.service
import sys
import time

BLUEZ_SERVICE = 'org.bluez'
GATT_CHAR_IFACE = 'org.bluez.GattCharacteristic1'

def send_notification(char_path, data):
    """Send a notification on the specified characteristic"""
    bus = dbus.SystemBus()
    try:
        char_obj = bus.get_object(BLUEZ_SERVICE, char_path)
        char_iface = dbus.Interface(char_obj, dbus.PROPERTIES_IFACE)
        
        # Convert string to byte array
        byte_data = dbus.Array([dbus.Byte(ord(c)) for c in data], signature='y')
        
        # Set the Value property (this triggers notification)
        char_iface.Set(GATT_CHAR_IFACE, 'Value', byte_data)
        print(f'✅ Sent notification: {data}')
        return True
    except Exception as e:
        print(f'❌ Error sending notification: {e}')
        return False

if __name__ == '__main__':
    print("BLE Notification Test")
    print("=" * 50)
    
    # Path to B001 characteristic (Read/Notify)
    b001_path = '/org/pocketbot/service0/char1'
    
    # Test message
    test_message = "Hello from Pocketbot!"
    
    print(f"Sending to {b001_path}:")
    print(f"Message: {test_message}\n")
    
    success = send_notification(b001_path, test_message)
    
    if success:
        print("\n✅ TEST 6 PASSED - Notification sent successfully!")
        print("   Check your phone - you should see the message in the app log")
    else:
        print("\n❌ TEST 6 FAILED - Could not send notification")
        sys.exit(1)
