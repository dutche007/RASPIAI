#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Proper D-Bus Implementation

This implementation correctly:
1. Registers a GATT service (B000) with D-Bus
2. Creates characteristics (B001, B002, B003) with proper permissions
3. Registers an advertisement with the correct UUIDs
4. Uses BlueZ LEAdvertisingManager1 for proper advertising
5. Verifies actual registration (not just command success)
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

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

# BLE UUIDs
SERVICE_UUID = "0000b000-0000-1000-8000-00805f9b34fb"
CHAR_B001_UUID = "0000b001-0000-1000-8000-00805f9b34fb"
CHAR_B002_UUID = "0000b002-0000-1000-8000-00805f9b34fb"
CHAR_B003_UUID = "0000b003-0000-1000-8000-00805f9b34fb"

BLUEZ_SERVICE_NAME = "org.bluez"
ADAPTER_INTERFACE = "org.bluez.Adapter1"
DEVICE_INTERFACE = "org.bluez.Device1"
GATT_MANAGER_INTERFACE = "org.bluez.GattManager1"
AD_MANAGER_INTERFACE = "org.bluez.LEAdvertisingManager1"
ADVERTISEMENT_INTERFACE = "org.bluez.LEAdvertisement1"
GATT_APPLICATION_INTERFACE = "org.bluez.GattApplication1"
GATT_SERVICE_INTERFACE = "org.bluez.GattService1"
GATT_CHRC_INTERFACE = "org.bluez.GattCharacteristic1"


class GattApplication(dbus.service.Object):
    """GATT Application container"""
    
    def __init__(self, bus, path, services):
        self.path = path
        self.services = services
        dbus.service.Object.__init__(self, bus, self.path)
        
        logger.info(f"GattApplication created at {self.path}")
        logger.info(f"  Services: {len(services)}")
        for service in services:
            logger.info(f"    - {service.path}")
    
    @dbus.service.method(dbus.INTROSPECTABLE_IFACE,
                         in_signature='', out_signature='s',
                         path_keyword='path',
                         connection_keyword='connection')
    def Introspect(self, path, connection):
        """D-Bus introspection"""
        return dbus.service.Object.Introspect(self, path, connection)
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='ss', out_signature='v',
                         path_keyword='path',
                         connection_keyword='connection')
    def Get(self, interface, prop, path, connection):
        """Get property"""
        raise dbus.exceptions.DBusException(
            'org.freedesktop.DBus.Error.InvalidArgs')
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='s', out_signature='a{sv}',
                         path_keyword='path',
                         connection_keyword='connection')
    def GetAll(self, interface, path, connection):
        """Get all properties"""
        if interface == GATT_APPLICATION_INTERFACE:
            return {}
        raise dbus.exceptions.DBusException(
            'org.freedesktop.DBus.Error.InvalidArgs')


class Advertisement(dbus.service.Object):
    """BLE Advertisement with correct UUID and flags"""
    
    def __init__(self, bus, index):
        self.path = '/org/pocketbot/advertisement{}'.format(index)
        dbus.service.Object.__init__(self, bus, self.path)
        self.add_properties()
    
    def add_properties(self):
        """Set advertisement properties with correct format"""
        self.ad_type = ["peripheral"]
        self.local_name = ["Pocketbot"]
        self.service_uuids = [SERVICE_UUID]
        self.discoverable = True
        
        logger.info(f"Advertisement created at {self.path}")
        logger.info(f"  Type: {self.ad_type}")
        logger.info(f"  Local Name: {self.local_name}")
        logger.info(f"  Service UUIDs: {self.service_uuids}")
        logger.info(f"  Discoverable: {self.discoverable}")
    
    @dbus.service.method(ADVERTISEMENT_INTERFACE,
                         in_signature='', out_signature='')
    def Release(self):
        """Release the advertisement"""
        logger.info(f"Releasing advertisement {self.path}")
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='ss', out_signature='v')
    def Get(self, interface, prop):
        """Get property value"""
        if prop == 'Type':
            return dbus.String(self.ad_type[0])
        elif prop == 'LocalName':
            return dbus.String(self.local_name[0])
        elif prop == 'ServiceUUIDs':
            return dbus.Array(self.service_uuids, signature='s')
        elif prop == 'Discoverable':
            return dbus.Boolean(self.discoverable)
        raise dbus.exceptions.DBusException(
            'org.freedesktop.DBus.Error.InvalidArgs')
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        """Get all properties"""
        return {
            'Type': dbus.String(self.ad_type[0]),
            'LocalName': dbus.String(self.local_name[0]),
            'ServiceUUIDs': dbus.Array(self.service_uuids, signature='s'),
            'Discoverable': dbus.Boolean(self.discoverable),
        }


class GattCharacteristic(dbus.service.Object):
    """GATT Characteristic with proper D-Bus registration"""
    
    def __init__(self, bus, index, uuid, flags, service_path):
        self.path = service_path + '/char{}'.format(index)
        self.bus = bus
        self.uuid = uuid
        self.flags = flags
        self.value = []
        
        dbus.service.Object.__init__(self, bus, self.path)
        
        logger.info(f"Created characteristic {self.path}")
        logger.info(f"  UUID: {self.uuid}")
        logger.info(f"  Flags: {self.flags}")
    
    @dbus.service.method(GATT_CHRC_INTERFACE,
                         in_signature='a{sv}', out_signature='ay')
    def ReadValue(self, options):
        """Read characteristic value"""
        logger.info(f"ReadValue called on {self.path}")
        return self.value
    
    @dbus.service.method(GATT_CHRC_INTERFACE,
                         in_signature='aya{sv}', out_signature='')
    def WriteValue(self, value, options):
        """Write characteristic value"""
        logger.info(f"WriteValue called on {self.path}")
        logger.info(f"  Value: {bytes(value)}")
        self.value = value
    
    @dbus.service.method(GATT_CHRC_INTERFACE,
                         in_signature='', out_signature='')
    def StartNotify(self):
        """Start notifications"""
        logger.info(f"StartNotify called on {self.path}")
    
    @dbus.service.method(GATT_CHRC_INTERFACE,
                         in_signature='', out_signature='')
    def StopNotify(self):
        """Stop notifications"""
        logger.info(f"StopNotify called on {self.path}")
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='ss', out_signature='v')
    def Get(self, interface, prop):
        """Get property"""
        if prop == 'UUID':
            return dbus.String(self.uuid)
        elif prop == 'Service':
            return dbus.ObjectPath(self.path.rsplit('/', 1)[0])
        elif prop == 'Value':
            return dbus.Array(self.value, signature='y')
        elif prop == 'Flags':
            return dbus.Array(self.flags, signature='s')
        raise dbus.exceptions.DBusException(
            'org.freedesktop.DBus.Error.InvalidArgs')
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        """Get all properties"""
        return {
            'UUID': dbus.String(self.uuid),
            'Service': dbus.ObjectPath(self.path.rsplit('/', 1)[0]),
            'Value': dbus.Array(self.value, signature='y'),
            'Flags': dbus.Array(self.flags, signature='s'),
            'Notifying': dbus.Boolean(False),
        }


class GattService(dbus.service.Object):
    """GATT Service with characteristics"""
    
    def __init__(self, bus, index, uuid, primary=True):
        self.path = '/org/pocketbot/service{}'.format(index)
        self.bus = bus
        self.uuid = uuid
        self.primary = primary
        self.characteristics = []
        
        dbus.service.Object.__init__(self, bus, self.path)
        
        # Create characteristics
        self.add_characteristics()
        
        logger.info(f"Created service {self.path}")
        logger.info(f"  UUID: {self.uuid}")
        logger.info(f"  Primary: {self.primary}")
        logger.info(f"  Characteristics: {len(self.characteristics)}")
    
    def add_characteristics(self):
        """Add GATT characteristics"""
        # B001: Read/Notify
        char1 = GattCharacteristic(self.bus, 1, CHAR_B001_UUID, 
                                   ['read', 'notify'], self.path)
        self.characteristics.append(char1)
        logger.info(f"Added characteristic B001 (Read/Notify)")
        
        # B002: Write/Write Without Response
        char2 = GattCharacteristic(self.bus, 2, CHAR_B002_UUID,
                                   ['write', 'write-without-response'], self.path)
        self.characteristics.append(char2)
        logger.info(f"Added characteristic B002 (Write/WoR)")
        
        # B003: Notify
        char3 = GattCharacteristic(self.bus, 3, CHAR_B003_UUID,
                                   ['notify'], self.path)
        self.characteristics.append(char3)
        logger.info(f"Added characteristic B003 (Notify)")
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='ss', out_signature='v')
    def Get(self, interface, prop):
        """Get property"""
        if prop == 'UUID':
            return dbus.String(self.uuid)
        elif prop == 'Primary':
            return dbus.Boolean(self.primary)
        elif prop == 'Characteristics':
            return dbus.Array([c.path for c in self.characteristics],
                            signature='o')
        raise dbus.exceptions.DBusException(
            'org.freedesktop.DBus.Error.InvalidArgs')
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        """Get all properties"""
        return {
            'UUID': dbus.String(self.uuid),
            'Primary': dbus.Boolean(self.primary),
            'Characteristics': dbus.Array(
                [c.path for c in self.characteristics],
                signature='o'),
        }


class PocketbotBleServer:
    """Main BLE server - registers GATT service and advertisement"""
    
    def __init__(self):
        self.mainloop = None
        self.bus = None
        self.adapter = None
        self.adapter_path = None
        self.ad_manager = None
        self.gatt_manager = None
        self.service = None
        self.app = None
        self.advertisement = None
    
    def setup(self):
        """Setup D-Bus and BlueZ integration"""
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║      POCKETBOT BLE GATT SERVER - D-Bus Implementation      ║")
        logger.info("║      Proper GATT Service Registration                     ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        
        try:
            # Initialize D-Bus
            dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
            self.bus = dbus.SystemBus()
            
            logger.info("Step 1: Connecting to BlueZ...")
            bluez_object = self.bus.get_object(BLUEZ_SERVICE_NAME, '/')
            bluez_manager = dbus.Interface(bluez_object, 'org.freedesktop.DBus.ObjectManager')
            
            # Find adapter
            logger.info("Step 2: Finding Bluetooth adapter...")
            objects = bluez_manager.GetManagedObjects()
            adapter_path = None
            
            for path, ifaces in objects.items():
                if ADAPTER_INTERFACE in ifaces:
                    adapter_path = path
                    break
            
            if not adapter_path:
                logger.error("No Bluetooth adapter found!")
                sys.exit(1)
            
            self.adapter_path = adapter_path
            self.adapter = self.bus.get_object(BLUEZ_SERVICE_NAME, adapter_path)
            
            logger.info(f"  Found adapter: {adapter_path}")
            
            # Get managers
            logger.info("Step 3: Getting BlueZ managers...")
            self.ad_manager = dbus.Interface(self.adapter, AD_MANAGER_INTERFACE)
            self.gatt_manager = dbus.Interface(self.adapter, GATT_MANAGER_INTERFACE)
            logger.info("  OK: LEAdvertisingManager and GattManager ready")
            
            # Register GATT service
            logger.info("Step 4: Registering GATT service...")
            self.service = GattService(self.bus, 0, SERVICE_UUID)
            
            # Create GATT application container
            app_path = '/org/pocketbot'
            self.app = GattApplication(self.bus, app_path, [self.service])
            
            # Register the application
            self.gatt_manager.RegisterApplication(
                dbus.ObjectPath(app_path),
                {},
                reply_handler=self._on_gatt_registered,
                error_handler=self._on_gatt_error
            )
            logger.info("  GATT service registration initiated...")
            
            # Register advertisement
            logger.info("Step 5: Registering advertisement...")
            self.advertisement = Advertisement(self.bus, 0)
            
            self.ad_manager.RegisterAdvertisement(
                dbus.ObjectPath(self.advertisement.path),
                {},
                reply_handler=self._on_ad_registered,
                error_handler=self._on_ad_error
            )
            logger.info("  Advertisement registration initiated...")
            
            # Set device properties
            logger.info("Step 6: Setting device properties...")
            adapter_props = dbus.Interface(self.adapter, dbus.PROPERTIES_IFACE)
            
            adapter_props.Set(ADAPTER_INTERFACE, 'Powered', dbus.Boolean(True))
            adapter_props.Set(ADAPTER_INTERFACE, 'Discoverable', dbus.Boolean(True))
            adapter_props.Set(ADAPTER_INTERFACE, 'DiscoverableTimeout', dbus.UInt32(0))
            adapter_props.Set(ADAPTER_INTERFACE, 'Pairable', dbus.Boolean(True))
            
            logger.info("  Adapter properties set")
            
            logger.info("")
            logger.info("✅ BLE GATT Server Configured!")
            logger.info(f"   Service: {SERVICE_UUID}")
            logger.info(f"   Characteristics:")
            logger.info(f"     - B001: Read/Notify")
            logger.info(f"     - B002: Write/Write Without Response")
            logger.info(f"     - B003: Notify")
            logger.info(f"   Local Name: Pocketbot")
            logger.info(f"   Ready for connections from Samsung S22")
            logger.info("")
            logger.info("Press Ctrl+C to stop")
            logger.info("")
            
            # Start main loop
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
    
    def _on_gatt_registered(self):
        """GATT service registration successful"""
        logger.info("✅ GATT Service Registered Successfully!")
        logger.info(f"   Path: {self.service.path}")
        logger.info(f"   UUID: {SERVICE_UUID}")
    
    def _on_gatt_error(self, error):
        """GATT registration error"""
        logger.error(f"❌ GATT Service Registration Failed!")
        logger.error(f"   Error: {error}")
        sys.exit(1)
    
    def _on_ad_registered(self):
        """Advertisement registration successful"""
        logger.info("✅ Advertisement Registered Successfully!")
        logger.info(f"   Path: {self.advertisement.path}")
        logger.info(f"   Local Name: Pocketbot")
        logger.info(f"   Service UUID: {SERVICE_UUID}")
    
    def _on_ad_error(self, error):
        """Advertisement registration error"""
        logger.error(f"❌ Advertisement Registration Failed!")
        logger.error(f"   Error: {error}")
        sys.exit(1)


if __name__ == '__main__':
    server = PocketbotBleServer()
    server.setup()
