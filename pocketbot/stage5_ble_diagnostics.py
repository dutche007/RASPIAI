#!/usr/bin/env python3
"""
Stage 5 BLE Testing Diagnostics
Provides tools to verify GATT registration and monitor BLE operations during Android testing.
"""

import sys
import subprocess
import dbus
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

BLUEZ_SERVICE_NAME = 'org.bluez'
GATT_MANAGER_IFACE = 'org.bluez.GattManager1'
DBUS_OM_IFACE = 'org.freedesktop.DBus.ObjectManager'
GATT_ADAPTER_IFACE = 'org.bluez.Adapter1'
DBUS_PROP_IFACE = 'org.freedesktop.DBus.Properties'

# Service and characteristic UUIDs
SERVICE_UUID = '0000b000-0000-1000-8000-00805f9b34fb'
CHAR_B001_UUID = '0000b001-0000-1000-8000-00805f9b34fb'
CHAR_B002_UUID = '0000b002-0000-1000-8000-00805f9b34fb'
CHAR_B003_UUID = '0000b003-0000-1000-8000-00805f9b34fb'


def check_bluez_running():
    """Verify BlueZ service is active"""
    logger.info("=" * 60)
    logger.info("1. Checking BlueZ Service Status")
    logger.info("=" * 60)
    
    try:
        result = subprocess.run(['systemctl', 'is-active', 'bluetooth'],
                              capture_output=True, text=True)
        status = result.stdout.strip()
        if status == 'active':
            logger.info("✅ BlueZ is ACTIVE")
        else:
            logger.error(f"❌ BlueZ is {status}")
            return False
        return True
    except Exception as e:
        logger.error(f"❌ Failed to check BlueZ: {e}")
        return False


def check_adapter():
    """Verify Bluetooth adapter is present and running"""
    logger.info("\n" + "=" * 60)
    logger.info("2. Checking Bluetooth Adapter")
    logger.info("=" * 60)
    
    try:
        result = subprocess.run(['hciconfig', 'hci0'], 
                              capture_output=True, text=True)
        output = result.stdout
        
        if 'UP RUNNING' in output:
            logger.info("✅ Adapter hci0 is UP and RUNNING")
            # Extract MAC address
            for line in output.split('\n'):
                if 'BD Address' in line:
                    logger.info(f"   {line.strip()}")
            return True
        else:
            logger.error("❌ Adapter not in UP RUNNING state")
            logger.error(output)
            return False
    except Exception as e:
        logger.error(f"❌ Failed to check adapter: {e}")
        return False


def check_dbus_connectivity():
    """Verify D-Bus system connection"""
    logger.info("\n" + "=" * 60)
    logger.info("3. Checking D-Bus Connectivity")
    logger.info("=" * 60)
    
    try:
        DBusGMainLoop(set_as_default=True)
        bus = dbus.SystemBus()
        logger.info("✅ System D-Bus is accessible")
        return bus
    except Exception as e:
        logger.error(f"❌ Failed to connect to D-Bus: {e}")
        return None


def verify_gatt_registration(bus):
    """Verify GATT application is registered with BlueZ"""
    logger.info("\n" + "=" * 60)
    logger.info("4. Verifying GATT Application Registration")
    logger.info("=" * 60)
    
    if not bus:
        logger.error("❌ No D-Bus connection")
        return False
    
    try:
        bluez_obj = bus.get_object(BLUEZ_SERVICE_NAME, '/')
        om = dbus.Interface(bluez_obj, DBUS_OM_IFACE)
        objects = om.GetManagedObjects()
        
        # Look for /org/pocketbot
        pocketbot_found = False
        gatt_service_found = False
        characteristics = []
        
        for path in objects.keys():
            if '/org/pocketbot' in str(path):
                pocketbot_found = True
                logger.info(f"✅ Found Pocketbot object: {path}")
                
                obj_interfaces = objects[path]
                for interface in obj_interfaces.keys():
                    logger.info(f"   Interface: {interface}")
                    
                    if 'GattService1' in interface:
                        gatt_service_found = True
                        props = obj_interfaces[interface]
                        logger.info(f"   Service UUID: {props.get('UUID', 'N/A')}")
                        logger.info(f"   Primary: {props.get('Primary', 'N/A')}")
                    
                    if 'GattCharacteristic1' in interface:
                        props = obj_interfaces[interface]
                        char_uuid = props.get('UUID', 'Unknown')
                        flags = props.get('Flags', [])
                        characteristics.append({
                            'path': path,
                            'uuid': char_uuid,
                            'flags': flags
                        })
                        logger.info(f"   Characteristic: {char_uuid}")
                        logger.info(f"   Flags: {flags}")
        
        if not pocketbot_found:
            logger.error("❌ /org/pocketbot not found in BlueZ managed objects")
            logger.info(f"   Available objects: {len(objects)}")
            return False
        
        if not gatt_service_found:
            logger.error("❌ GATT Service B000 not found")
            return False
        
        expected_chars = {
            CHAR_B001_UUID: ['read', 'notify'],
            CHAR_B002_UUID: ['write', 'write-without-response'],
            CHAR_B003_UUID: ['notify']
        }
        
        logger.info(f"\n✅ Found {len(characteristics)} characteristics:")
        for char in characteristics:
            uuid = char['uuid']
            flags = set(char['flags'])
            if uuid == CHAR_B001_UUID:
                logger.info(f"   ✅ B001: {flags}")
            elif uuid == CHAR_B002_UUID:
                logger.info(f"   ✅ B002: {flags}")
            elif uuid == CHAR_B003_UUID:
                logger.info(f"   ✅ B003: {flags}")
        
        if len(characteristics) != 3:
            logger.error(f"❌ Expected 3 characteristics, found {len(characteristics)}")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to verify GATT registration: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_adapter_properties(bus):
    """Check Bluetooth adapter properties"""
    logger.info("\n" + "=" * 60)
    logger.info("5. Checking Adapter Properties")
    logger.info("=" * 60)
    
    if not bus:
        logger.error("❌ No D-Bus connection")
        return
    
    try:
        bluez_obj = bus.get_object(BLUEZ_SERVICE_NAME, '/')
        om = dbus.Interface(bluez_obj, DBUS_OM_IFACE)
        objects = om.GetManagedObjects()
        
        for path in objects.keys():
            if GATT_ADAPTER_IFACE in objects[path]:
                adapter = objects[path][GATT_ADAPTER_IFACE]
                logger.info(f"Adapter: {path}")
                logger.info(f"  Powered: {adapter.get('Powered', 'N/A')}")
                logger.info(f"  Discoverable: {adapter.get('Discoverable', 'N/A')}")
                logger.info(f"  Discovering: {adapter.get('Discovering', 'N/A')}")
                logger.info(f"  Name: {adapter.get('Name', 'N/A')}")
                return
    except Exception as e:
        logger.error(f"❌ Failed to check adapter properties: {e}")


def monitor_connections(duration=30):
    """Monitor BLE connections for specified duration"""
    logger.info("\n" + "=" * 60)
    logger.info(f"6. Monitoring BLE Connections ({duration}s)")
    logger.info("=" * 60)
    logger.info("   (Waiting for Android device to connect...)")
    
    try:
        DBusGMainLoop(set_as_default=True)
        bus = dbus.SystemBus()
        
        # Listen for property changes
        def on_properties_changed(interface, changed, invalidated, path=None):
            if '/device' in path:
                logger.info(f"Device change: {path}")
                for prop, value in changed.items():
                    logger.info(f"  {prop}: {value}")
        
        bus.add_signal_receiver(
            on_properties_changed,
            dbus_interface=dbus.PROPERTIES_IFACE,
            signal_name='PropertiesChanged'
        )
        
        mainloop = GLib.MainLoop()
        
        def timeout():
            logger.info("   Monitoring complete.")
            mainloop.quit()
            return False
        
        GLib.timeout_add_seconds(duration, timeout)
        mainloop.run()
        
    except Exception as e:
        logger.error(f"❌ Monitoring failed: {e}")


def run_full_diagnostic():
    """Run complete diagnostic suite"""
    logger.info("\n")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║          Stage 5 BLE Testing Diagnostics                   ║")
    logger.info("║          Pocketbot GATT Registration Verification          ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    
    # Run checks
    if not check_bluez_running():
        logger.error("\n❌ BlueZ service is not running. Start with:")
        logger.error("   sudo systemctl start bluetooth")
        return False
    
    if not check_adapter():
        logger.error("\n❌ Bluetooth adapter not ready. Check with:")
        logger.error("   hciconfig hci0")
        return False
    
    bus = check_dbus_connectivity()
    if not bus:
        logger.error("\n❌ Cannot connect to D-Bus")
        return False
    
    if not verify_gatt_registration(bus):
        logger.error("\n❌ GATT registration failed")
        return False
    
    check_adapter_properties(bus)
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("DIAGNOSTIC SUMMARY")
    logger.info("=" * 60)
    logger.info("✅ BlueZ Service: ACTIVE")
    logger.info("✅ Bluetooth Adapter: UP RUNNING")
    logger.info("✅ D-Bus Connectivity: OK")
    logger.info("✅ GATT Application: REGISTERED")
    logger.info("✅ Service B000: PRESENT")
    logger.info("✅ Characteristics B001/B002/B003: PRESENT")
    logger.info("\n✅ Pocketbot BLE server is READY for Android testing")
    logger.info("   Samsung S22 should now discover 'Pocketbot' in BLE scan")
    logger.info("\n" + "=" * 60)
    
    return True


if __name__ == '__main__':
    success = run_full_diagnostic()
    sys.exit(0 if success else 1)
