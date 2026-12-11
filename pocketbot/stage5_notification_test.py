#!/usr/bin/env python3
"""
Stage 5 Notification Test Tool
Sends test notifications from Pi to Android during BLE testing.
Useful for verifying notification subscribe/unsubscribe and data flow.
"""

import sys
import time
import dbus
import dbus.service
import dbus.mainloop.glib
from gi.repository import GLib
import logging
import argparse

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

BLUEZ_SERVICE_NAME = 'org.bluez'
DBUS_OM_IFACE = 'org.freedesktop.DBus.ObjectManager'
DBUS_PROP_IFACE = 'org.freedesktop.DBus.Properties'

CHAR_B001_UUID = '0000b001-0000-1000-8000-00805f9b34fb'  # Read/Notify
CHAR_B003_UUID = '0000b003-0000-1000-8000-00805f9b34fb'  # Notify only


def find_characteristic(bus, uuid):
    """Find characteristic by UUID"""
    try:
        bluez_obj = bus.get_object(BLUEZ_SERVICE_NAME, '/')
        om = dbus.Interface(bluez_obj, DBUS_OM_IFACE)
        objects = om.GetManagedObjects()
        
        for path in objects.keys():
            obj = objects[path]
            if 'org.bluez.GattCharacteristic1' in obj:
                props = obj['org.bluez.GattCharacteristic1']
                if props.get('UUID', '') == uuid:
                    return path, objects[path]
        
        return None, None
    except Exception as e:
        logger.error(f"Error finding characteristic: {e}")
        return None, None


def send_notification_b001(bus, data, repeat=1, interval=1):
    """Send notification on B001 (Read/Notify)"""
    logger.info(f"\n📤 Testing B001 Notifications ({repeat} messages)")
    logger.info("=" * 60)
    
    path, obj = find_characteristic(bus, CHAR_B001_UUID)
    if not path:
        logger.error("❌ B001 characteristic not found")
        return False
    
    logger.info(f"Found B001 at: {path}")
    
    try:
        char = bus.get_object(BLUEZ_SERVICE_NAME, path)
        props = dbus.Interface(char, DBUS_PROP_IFACE)
        
        for i in range(repeat):
            # Convert data to byte array
            byte_data = dbus.Array([dbus.Byte(ord(c) if isinstance(c, str) else c) 
                                   for c in str(data)], signature='y')
            
            logger.info(f"\nMessage {i+1}: Sending notification...")
            logger.info(f"  Data: {data}")
            logger.info(f"  Bytes: {list(byte_data)}")
            
            # Set the Value property (triggers notification)
            props.Set('org.bluez.GattCharacteristic1', 'Value', byte_data)
            
            logger.info(f"  ✅ Notification sent")
            
            if i < repeat - 1:
                time.sleep(interval)
        
        logger.info("\n✅ B001 notification test complete")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to send B001 notification: {e}")
        import traceback
        traceback.print_exc()
        return False


def send_notification_b003(bus, data, repeat=1, interval=1):
    """Send notification on B003 (Notify only)"""
    logger.info(f"\n📤 Testing B003 Notifications ({repeat} messages)")
    logger.info("=" * 60)
    
    path, obj = find_characteristic(bus, CHAR_B003_UUID)
    if not path:
        logger.error("❌ B003 characteristic not found")
        return False
    
    logger.info(f"Found B003 at: {path}")
    
    try:
        char = bus.get_object(BLUEZ_SERVICE_NAME, path)
        props = dbus.Interface(char, DBUS_PROP_IFACE)
        
        for i in range(repeat):
            byte_data = dbus.Array([dbus.Byte(ord(c) if isinstance(c, str) else c) 
                                   for c in str(data)], signature='y')
            
            logger.info(f"\nMessage {i+1}: Sending notification...")
            logger.info(f"  Data: {data}")
            logger.info(f"  Bytes: {list(byte_data)}")
            
            props.Set('org.bluez.GattCharacteristic1', 'Value', byte_data)
            
            logger.info(f"  ✅ Notification sent")
            
            if i < repeat - 1:
                time.sleep(interval)
        
        logger.info("\n✅ B003 notification test complete")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to send B003 notification: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_notifications_interactive(bus):
    """Interactive notification testing"""
    logger.info("\n" + "=" * 60)
    logger.info("Interactive Notification Testing")
    logger.info("=" * 60)
    logger.info("\nMake sure Android app is subscribed to notifications")
    logger.info("then type messages to send to the device.\n")
    
    try:
        while True:
            message = input("Enter message (or 'quit' to exit): ").strip()
            
            if message.lower() == 'quit':
                break
            
            if not message:
                continue
            
            char = input("Send on B001 or B003? (1/3): ").strip()
            
            if char == '1':
                send_notification_b001(bus, message)
            elif char == '3':
                send_notification_b003(bus, message)
            else:
                logger.warning("Invalid choice. Use 1 or 3.")
            
            time.sleep(0.5)
        
        logger.info("\nNotification testing complete")
        return True
        
    except KeyboardInterrupt:
        logger.info("\nNotification testing cancelled")
        return True
    except Exception as e:
        logger.error(f"❌ Error during interactive testing: {e}")
        return False


def test_pulse_notifications(bus, duration=30, interval=2):
    """Send periodic pulse notifications to verify continuous connection"""
    logger.info("\n" + "=" * 60)
    logger.info(f"Pulse Notifications Test ({duration}s, every {interval}s)")
    logger.info("=" * 60)
    logger.info("Sending periodic pulses to test subscription...\n")
    
    try:
        start_time = time.time()
        pulse_count = 0
        
        while time.time() - start_time < duration:
            pulse_count += 1
            message = f"Pulse#{pulse_count}"
            
            logger.info(f"Sending pulse {pulse_count}...")
            send_notification_b001(bus, message)
            
            time.sleep(interval)
        
        logger.info(f"\n✅ Sent {pulse_count} pulses over {duration}s")
        return True
        
    except KeyboardInterrupt:
        logger.info("\nPulse testing cancelled")
        return True
    except Exception as e:
        logger.error(f"❌ Error during pulse testing: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Stage 5 Notification Test Tool for Pocketbot BLE'
    )
    parser.add_argument('--b001', nargs='?', const='Hello B001',
                       help='Send notification on B001 (default: "Hello B001")')
    parser.add_argument('--b003', nargs='?', const='Hello B003',
                       help='Send notification on B003 (default: "Hello B003")')
    parser.add_argument('--interactive', '-i', action='store_true',
                       help='Interactive mode - enter messages manually')
    parser.add_argument('--pulse', action='store_true',
                       help='Pulse mode - send periodic notifications')
    parser.add_argument('--duration', type=int, default=30,
                       help='Duration for pulse mode (default: 30s)')
    parser.add_argument('--interval', type=int, default=2,
                       help='Interval between pulses (default: 2s)')
    parser.add_argument('--repeat', type=int, default=1,
                       help='Number of times to repeat message (default: 1)')
    
    args = parser.parse_args()
    
    logger.info("\n╔════════════════════════════════════════════════════════════╗")
    logger.info("║      Stage 5 Notification Test Tool                       ║")
    logger.info("║      Pocketbot BLE Android Testing                        ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    
    try:
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        bus = dbus.SystemBus()
        logger.info("\n✅ Connected to D-Bus system bus")
    except Exception as e:
        logger.error(f"❌ Failed to connect to D-Bus: {e}")
        sys.exit(1)
    
    if args.interactive:
        test_notifications_interactive(bus)
    elif args.pulse:
        test_pulse_notifications(bus, args.duration, args.interval)
    elif args.b001:
        send_notification_b001(bus, args.b001, args.repeat)
    elif args.b003:
        send_notification_b003(bus, args.b003, args.repeat)
    else:
        # Default: Send test message on both
        logger.info("\nNo arguments provided. Running default test...")
        logger.info("(Use --help for options)\n")
        send_notification_b001(bus, "Test from B001")
        time.sleep(1)
        send_notification_b003(bus, "Test from B003")
    
    logger.info("\n✅ Test tool complete")


if __name__ == '__main__':
    main()
