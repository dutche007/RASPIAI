#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Working D-Bus Implementation

Fixed version that properly registers with BlueZ using correct D-Bus patterns.
Based on BlueZ test examples that actually work in production.
"""

import os
import sys
import time
import logging
import dbus
import dbus.service
import dbus.mainloop.glib
from gi.repository import GLib
import signal

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

BLUEZ_SERVICE_NAME = 'org.bluez'
GATT_MANAGER_IFACE = 'org.bluez.GattManager1'
GATT_ADAPTER_IFACE = 'org.bluez.Adapter1'
DBUS_PROP_IFACE = 'org.freedesktop.DBus.Properties'
DBUS_OM_IFACE = 'org.freedesktop.DBus.ObjectManager'

SERVICE_UUID = '0000b000-0000-1000-8000-00805f9b34fb'
CHAR_B001_UUID = '0000b001-0000-1000-8000-00805f9b34fb'
CHAR_B002_UUID = '0000b002-0000-1000-8000-00805f9b34fb'
CHAR_B003_UUID = '0000b003-0000-1000-8000-00805f9b34fb'


class GattCharacteristic(dbus.service.Object):
    """GATT Characteristic"""
    
    def __init__(self, bus, index, uuid, flags, service_path):
        self.path = service_path + '/char{}'.format(index)
        self.bus = bus
        self.uuid = uuid
        self.flags = flags
        self.notifying = False
        self.value = []
        self.descriptor = None
        
        dbus.service.Object.__init__(self, bus, self.path)
    
    def get_properties(self):
        return {
            'org.bluez.GattCharacteristic1': {
                'UUID': dbus.String(self.uuid),
                'Service': dbus.ObjectPath(self.path.rsplit('/', 1)[0]),
                'Flags': dbus.Array(self.flags, signature='s'),
                'Notifying': dbus.Boolean(self.notifying),
                'Value': dbus.Array(self.value, signature='y'),
            }
        }
    
    def set_value(self, value):
        self.value = value
    
    @dbus.service.method('org.bluez.GattCharacteristic1',
                         in_signature='a{sv}', out_signature='ay')
    def ReadValue(self, options):
        logger.info(f'ReadValue on {self.path}')
        return self.value
    
    @dbus.service.method('org.bluez.GattCharacteristic1',
                         in_signature='aya{sv}', out_signature='')
    def WriteValue(self, value, options):
        logger.info(f'WriteValue on {self.path}: {bytes(value)}')
        self.value = value
    
    @dbus.service.method('org.bluez.GattCharacteristic1',
                         in_signature='', out_signature='')
    def StartNotify(self):
        logger.info(f'StartNotify on {self.path}')
        self.notifying = True
    
    @dbus.service.method('org.bluez.GattCharacteristic1',
                         in_signature='', out_signature='')
    def StopNotify(self):
        logger.info(f'StopNotify on {self.path}')
        self.notifying = False


class GattService(dbus.service.Object):
    """GATT Service"""
    
    def __init__(self, bus, index, uuid, primary=True):
        self.path = '/org/pocketbot/service{}'.format(index)
        self.bus = bus
        self.uuid = uuid
        self.primary = primary
        self.characteristics = []
        
        dbus.service.Object.__init__(self, bus, self.path)
        self.add_characteristics()
    
    def add_characteristics(self):
        char1 = GattCharacteristic(self.bus, 1, CHAR_B001_UUID,
                                   ['read', 'notify'], self.path)
        self.characteristics.append(char1)
        logger.info(f'Added B001: Read/Notify')
        
        char2 = GattCharacteristic(self.bus, 2, CHAR_B002_UUID,
                                   ['write', 'write-without-response'], self.path)
        self.characteristics.append(char2)
        logger.info(f'Added B002: Write/Write Without Response')
        
        char3 = GattCharacteristic(self.bus, 3, CHAR_B003_UUID,
                                   ['notify'], self.path)
        self.characteristics.append(char3)
        logger.info(f'Added B003: Notify')
    
    def get_properties(self):
        return {
            'org.bluez.GattService1': {
                'UUID': dbus.String(self.uuid),
                'Primary': dbus.Boolean(self.primary),
                'Characteristics': dbus.Array(
                    [dbus.ObjectPath(c.path) for c in self.characteristics],
                    signature='o'),
            }
        }


class Application(dbus.service.Object):
    """BlueZ GATT Application"""
    
    def __init__(self, bus):
        self.path = '/org/pocketbot'
        self.services = []
        dbus.service.Object.__init__(self, bus, self.path)
        self.bus = bus
        
        self.add_service(0, SERVICE_UUID, True)
    
    def add_service(self, index, uuid, primary):
        service = GattService(self.bus, index, uuid, primary)
        self.services.append(service)
        return service
    
    def get_path(self):
        return dbus.ObjectPath(self.path)
    
    @dbus.service.method(DBUS_OM_IFACE, out_signature='a{oa{sa{sv}}}')
    def GetManagedObjects(self):
        """Return all managed objects"""
        response = {}
        
        # Add service
        for service in self.services:
            service_props = service.get_properties()
            response[dbus.ObjectPath(service.path)] = service_props
            
            # Add characteristics
            for char in service.characteristics:
                char_props = char.get_properties()
                response[dbus.ObjectPath(char.path)] = char_props
        
        return response


class PocketbotBleServer:
    """BLE Server"""
    
    def __init__(self):
        self.mainloop = None
        self.bus = None
        self.adapter_path = None
        self.app = None
    
    def setup(self):
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║      POCKETBOT BLE GATT SERVER - BlueZ D-Bus (Fixed)      ║")
        logger.info("║      Proper ObjectManager Implementation                  ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        
        try:
            dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
            self.bus = dbus.SystemBus()
            
            logger.info("Step 1: Finding Bluetooth adapter...")
            bluez_obj = self.bus.get_object(BLUEZ_SERVICE_NAME, '/')
            om = dbus.Interface(bluez_obj, DBUS_OM_IFACE)
            
            objects = om.GetManagedObjects()
            adapter_path = None
            
            for path in objects.keys():
                adapter = objects[path]
                if GATT_ADAPTER_IFACE in adapter:
                    adapter_path = path
                    break
            
            if not adapter_path:
                logger.error("No Bluetooth adapter found")
                sys.exit(1)
            
            self.adapter_path = adapter_path
            logger.info(f"  Found: {adapter_path}")
            
            logger.info("")
            logger.info("Step 2: Creating GATT application...")
            self.app = Application(self.bus)
            logger.info(f"  Application path: {self.app.get_path()}")
            logger.info(f"  Services: {len(self.app.services)}")
            logger.info(f"  Characteristics: {sum(len(s.characteristics) for s in self.app.services)}")
            
            logger.info("")
            logger.info("Step 3: Registering with BlueZ GATT Manager...")
            adapter = self.bus.get_object(BLUEZ_SERVICE_NAME, adapter_path)
            gatt_mgr = dbus.Interface(adapter, GATT_MANAGER_IFACE)
            
            try:
                gatt_mgr.RegisterApplication(self.app.get_path(), {},
                                             reply_handler=self._on_success,
                                             error_handler=self._on_error)
                logger.info("  Registration initiated...")
            except Exception as e:
                logger.error(f"Registration failed: {e}")
                sys.exit(1)
            
            logger.info("")
            logger.info("Step 4: Enabling advertising...")
            props = dbus.Interface(adapter, DBUS_PROP_IFACE)
            props.Set(GATT_ADAPTER_IFACE, 'Powered', dbus.Boolean(True))
            props.Set(GATT_ADAPTER_IFACE, 'Discoverable', dbus.Boolean(True))
            props.Set(GATT_ADAPTER_IFACE, 'DiscoverableTimeout', dbus.UInt32(0))
            logger.info("  Adapter properties set")
            
            logger.info("")
            logger.info("✅ BLE Server Started!")
            logger.info(f"   Service: {SERVICE_UUID}")
            logger.info(f"   Characteristics:")
            logger.info(f"     - B001: Read/Notify")
            logger.info(f"     - B002: Write/Write Without Response")
            logger.info(f"     - B003: Notify")
            logger.info(f"   Ready for Buddy Companion")
            logger.info("")
            logger.info("Press Ctrl+C to stop")
            logger.info("")
            
            self.mainloop = GLib.MainLoop()
            
            def signal_handler(sig, frame):
                logger.info("\nShutting down...")
                self.mainloop.quit()
            
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
            
            self.mainloop.run()
            
        except Exception as e:
            logger.error(f"Setup failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    def _on_success(self):
        logger.info("✅ GATT Application Registered Successfully!")
    
    def _on_error(self, error):
        logger.error(f"❌ GATT Registration Error: {error}")
        sys.exit(1)


if __name__ == '__main__':
    server = PocketbotBleServer()
    server.setup()
