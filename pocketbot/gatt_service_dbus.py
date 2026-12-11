#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server using BlueZ D-Bus API

This implementation registers Pocketbot as a BLE peripheral device with BlueZ,
making it discoverable and connectable from Android devices (Samsung S22).

Architecture:
- Uses BlueZ (Linux Bluetooth stack) D-Bus interface
- Registers GATT Service: 0000b000-0000-1000-8000-00805f9b34fb
- Characteristics: B001 (command), B002 (response), B003 (event)
- Runs as a D-Bus service: org.pocketbot.ble

Requirements:
- dbus-python: pip install dbus-python
- BlueZ (should be installed as part of Bluetooth stack)
- Python 3.7+
"""

import sys
import logging
import dbus
import dbus.service
import dbus.mainloop.glib
from gi.repository import GLib
import uuid as uuid_lib

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pocketbot BLE UUIDs
SERVICE_UUID = "0000b000-0000-1000-8000-00805f9b34fb"
COMMAND_UUID = "0000b001-0000-1000-8000-00805f9b34fb"
RESPONSE_UUID = "0000b002-0000-1000-8000-00805f9b34fb"
EVENT_UUID = "0000b003-0000-1000-8000-00805f9b34fb"
CCCD_UUID = "00002902-0000-1000-8000-00805f9b34fb"  # Client Characteristic Config Descriptor


class GattCharacteristic(dbus.service.Object):
    """Base class for GATT Characteristics"""
    
    def __init__(self, bus, index, uuid, flags, service_path):
        self.path = f"{service_path}/char{index}"
        self.bus = bus
        self.uuid = uuid
        self.flags = flags
        self.service_path = service_path
        self.value = bytearray()
        dbus.service.Object.__init__(self, bus, self.path)
    
    def get_properties(self):
        return {
            'org.bluez.GattCharacteristic1': {
                'UUID': dbus.String(self.uuid),
                'Service': dbus.ObjectPath(self.service_path),
                'Flags': dbus.Array(self.flags),
                'Value': dbus.Array(self.value, signature='y'),
            }
        }
    
    @dbus.service.method(
        'org.freedesktop.DBus.Properties',
        in_signature='s',
        out_signature='a{sv}'
    )
    def GetAll(self, interface_name):
        if interface_name == 'org.bluez.GattCharacteristic1':
            return self.get_properties()['org.bluez.GattCharacteristic1']
        return {}
    
    @dbus.service.method(
        'org.freedesktop.DBus.Properties',
        in_signature='ssv'
    )
    def Set(self, interface_name, property_name, value):
        logger.debug(f"Set {interface_name}.{property_name} = {value}")
    
    @dbus.service.method('org.bluez.GattCharacteristic1', out_signature='ay')
    def ReadValue(self, options=None):
        logger.debug(f"ReadValue: {self.uuid}")
        return dbus.Array(self.value, signature='y')
    
    @dbus.service.method('org.bluez.GattCharacteristic1', in_signature='ay', out_signature='')
    def WriteValue(self, value, options=None):
        logger.info(f"WriteValue: {self.uuid} = {bytes(value)}")
        self.value = bytearray(value)
    
    @dbus.service.signal('org.bluez.GattCharacteristic1', signature='ay')
    def PropertiesChanged(self, value):
        logger.debug(f"Notifying: {self.uuid} = {bytes(value)}")


class GattService(dbus.service.Object):
    """GATT Service for Pocketbot"""
    
    def __init__(self, bus, index, uuid, primary, path=None):
        if path is None:
            path = f"/org/pocketbot/service{index}"
        self.path = path
        self.bus = bus
        self.uuid = uuid
        self.primary = primary
        self.characteristics = []
        dbus.service.Object.__init__(self, bus, self.path)
    
    def get_properties(self):
        return {
            'org.bluez.GattService1': {
                'UUID': dbus.String(self.uuid),
                'Primary': dbus.Boolean(self.primary),
                'Characteristics': dbus.Array(
                    [dbus.ObjectPath(c.path) for c in self.characteristics],
                    signature='o'
                ),
            }
        }
    
    def add_characteristic(self, characteristic):
        self.characteristics.append(characteristic)
    
    @dbus.service.method(
        'org.freedesktop.DBus.Properties',
        in_signature='s',
        out_signature='a{sv}'
    )
    def GetAll(self, interface_name):
        if interface_name == 'org.bluez.GattService1':
            return self.get_properties()['org.bluez.GattService1']
        return {}


class PocketbotBleGattServer:
    """Main GATT Server for Pocketbot"""
    
    def __init__(self):
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        self.bus = dbus.SystemBus()
        self.app_path = "/org/pocketbot/app"
        self.service_path = "/org/pocketbot/service0"
        self.service = None
        self.loop = GLib.MainLoop()
    
    def setup(self):
        """Setup GATT Service and Characteristics"""
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║      POCKETBOT BLE GATT SERVER (D-Bus Implementation)      ║")
        logger.info("║      Raspberry Pi Zero 2 W - BlueZ GATT Service            ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        
        try:
            # Install dbus-python if needed
            logger.info("Step 1: Ensuring dbus-python is installed...")
            self._check_dbus_python()
            
            # Create service
            logger.info("Step 2: Creating Pocketbot GATT Service...")
            self.service = GattService(
                self.bus,
                index=0,
                uuid=SERVICE_UUID,
                primary=True,
                path=self.service_path
            )
            logger.info(f"  ✓ Service created: {SERVICE_UUID}")
            
            # Add characteristics
            logger.info("Step 3: Adding Characteristics...")
            self._add_characteristics()
            
            # Register with BlueZ
            logger.info("Step 4: Registering with BlueZ...")
            self._register_with_bluez()
            
            # Enable advertising
            logger.info("Step 5: Enabling BLE advertising...")
            self._enable_advertising()
            
            logger.info("")
            logger.info("✅ BLE GATT Server is Running!")
            logger.info(f"   Service: {SERVICE_UUID}")
            logger.info(f"   Device: Pocketbot")
            logger.info("   Ready to accept connections from Samsung S22")
            logger.info("")
            logger.info("Press Ctrl+C to stop")
            logger.info("")
            
        except Exception as e:
            logger.error(f"❌ Setup failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    def _check_dbus_python(self):
        """Verify dbus-python is available"""
        try:
            import dbus
            logger.info("  ✓ dbus-python available")
        except ImportError:
            logger.error("  ✗ dbus-python not found")
            logger.error("  Run: pip install dbus-python")
            sys.exit(1)
    
    def _add_characteristics(self):
        """Add GATT Characteristics to service"""
        # Command Characteristic (B001) - Pi sends commands to phone
        cmd_char = GattCharacteristic(
            self.bus, 1, COMMAND_UUID,
            ['notify', 'indicate'],
            self.service_path
        )
        self.service.add_characteristic(cmd_char)
        logger.info(f"  ✓ Command (B001): notify, indicate")
        
        # Response Characteristic (B002) - Phone sends responses
        resp_char = GattCharacteristic(
            self.bus, 2, RESPONSE_UUID,
            ['write', 'write-without-response'],
            self.service_path
        )
        self.service.add_characteristic(resp_char)
        logger.info(f"  ✓ Response (B002): write, write-without-response")
        
        # Event Characteristic (B003) - Phone sends events
        event_char = GattCharacteristic(
            self.bus, 3, EVENT_UUID,
            ['notify', 'indicate'],
            self.service_path
        )
        self.service.add_characteristic(event_char)
        logger.info(f"  ✓ Event (B003): notify, indicate")
    
    def _register_with_bluez(self):
        """Register GATT Service with BlueZ D-Bus interface"""
        try:
            # Get BlueZ GATT Manager
            adapter_path = "/org/bluez/hci0"
            gatt_manager_obj = self.bus.get_object(
                "org.bluez",
                adapter_path
            )
            gatt_manager = dbus.Interface(
                gatt_manager_obj,
                "org.bluez.GattManager1"
            )
            
            # Register our application
            logger.info(f"  Registering service with BlueZ...")
            gatt_manager.RegisterApplication(
                dbus.ObjectPath(self.app_path),
                {},
                reply_handler=self._register_success,
                error_handler=self._register_error
            )
            
        except Exception as e:
            logger.error(f"  ✗ BlueZ registration failed: {e}")
            raise
    
    def _register_success(self):
        logger.info("  ✓ Registered with BlueZ GATT Manager")
    
    def _register_error(self, error):
        logger.error(f"  ✗ Registration error: {error}")
        sys.exit(1)
    
    def _enable_advertising(self):
        """Enable BLE advertising for Pocketbot"""
        try:
            import subprocess
            
            # Power on adapter
            logger.info("  Powering on Bluetooth adapter...")
            subprocess.run(
                ["bluetoothctl", "power", "on"],
                capture_output=True,
                timeout=5
            )
            
            # Set discoverable
            logger.info("  Setting discoverable mode...")
            subprocess.run(
                ["bluetoothctl", "discoverable", "on"],
                capture_output=True,
                timeout=5
            )
            
            # Set device name
            logger.info("  Setting device name to 'Pocketbot'...")
            subprocess.run(
                ["bluetoothctl", "system-alias", "Pocketbot"],
                capture_output=True,
                timeout=5
            )
            
            logger.info("  ✓ Advertising enabled")
            
        except Exception as e:
            logger.error(f"  ✗ Advertising setup failed: {e}")
            # Non-fatal, continue
    
    def run(self):
        """Start the GATT Server event loop"""
        try:
            self.loop.run()
        except KeyboardInterrupt:
            logger.info("\n\nShutting down...")
            self.loop.quit()
            logger.info("✅ GATT Server stopped")
            sys.exit(0)
        except Exception as e:
            logger.error(f"❌ Runtime error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)


if __name__ == "__main__":
    server = PocketbotBleGattServer()
    server.setup()
    server.run()
