#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Complete Implementation with Gemini Bridge

Registers both:
1. GATT Service (B000) with characteristics
2. LEAdvertisement with service UUID
3. Gemini AI bridge for B002 write/B001 notify

Phone → B002 (write) → Gemini → B001 (notify) → Phone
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

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Import BLE phone tools bridge
try:
    from tools.ble_phone import BlePhoneToolsBridge
    BLE_TOOLS_AVAILABLE = True
except ImportError:
    BLE_TOOLS_AVAILABLE = False
    BlePhoneToolsBridge = None

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

BLUEZ_SERVICE_NAME = 'org.bluez'
GATT_MANAGER_IFACE = 'org.bluez.GattManager1'
AD_MANAGER_IFACE = 'org.bluez.LEAdvertisingManager1'
GATT_ADAPTER_IFACE = 'org.bluez.Adapter1'
AD_IFACE = 'org.bluez.LEAdvertisement1'
DBUS_PROP_IFACE = 'org.freedesktop.DBus.Properties'
DBUS_OM_IFACE = 'org.freedesktop.DBus.ObjectManager'

SERVICE_UUID = '0000b000-0000-1000-8000-00805f9b34fb'
CHAR_B001_UUID = '0000b001-0000-1000-8000-00805f9b34fb'
CHAR_B002_UUID = '0000b002-0000-1000-8000-00805f9b34fb'
CHAR_B003_UUID = '0000b003-0000-1000-8000-00805f9b34fb'

# Global reference to the GATT server for callbacks
_gatt_server_instance = None


class GattCharacteristic(dbus.service.Object):
    """GATT Characteristic"""
    
    def __init__(self, bus, index, uuid, flags, service_path, write_callback=None):
        self.path = service_path + '/char{}'.format(index)
        self.bus = bus
        self.uuid = uuid
        self.flags = flags
        self.notifying = False
        self.value = []
        self.write_callback = write_callback  # Callback for write operations
        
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
    
    # Expose Properties interface for D-Bus discovery
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        """D-Bus Properties.GetAll() - required for BlueZ discovery"""
        logger.debug(f'GetAll({interface}) on {self.path}')
        return self.get_properties().get(interface, {})
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='ss', out_signature='v')
    def Get(self, interface, prop):
        """D-Bus Properties.Get() - required for BlueZ discovery"""
        logger.debug(f'Get({interface}, {prop}) on {self.path}')
        props = self.get_properties().get(interface, {})
        return props.get(prop)
    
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
        
        # Call registered callback if this is a writable characteristic
        if self.write_callback:
            try:
                self.write_callback(bytes(value))
            except Exception as e:
                logger.error(f'Error in write callback: {e}')
    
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
        logger.info(f'  - B001: Read/Notify')
        
        # B002 is writable - attach write callback if server instance available
        char2 = GattCharacteristic(self.bus, 2, CHAR_B002_UUID,
                                   ['write', 'write-without-response'], self.path,
                                   write_callback=self._on_b002_write if hasattr(self, '_on_b002_write') else None)
        self.characteristics.append(char2)
        logger.info(f'  - B002: Write/Write Without Response')
        
        char3 = GattCharacteristic(self.bus, 3, CHAR_B003_UUID,
                                   ['notify'], self.path)
        self.characteristics.append(char3)
        logger.info(f'  - B003: Notify')
    
    def _on_b002_write(self, data: bytes):
        """Callback when phone writes to B002 (write characteristic)"""
        logger.info(f'📱 Received from phone: {data}')
        # This will be overridden by Application class
    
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
    
    # Expose Properties interface for D-Bus discovery
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        """D-Bus Properties.GetAll() - required for BlueZ discovery"""
        logger.debug(f'GetAll({interface}) on {self.path}')
        return self.get_properties().get(interface, {})
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='ss', out_signature='v')
    def Get(self, interface, prop):
        """D-Bus Properties.Get() - required for BlueZ discovery"""
        logger.debug(f'Get({interface}, {prop}) on {self.path}')
        props = self.get_properties().get(interface, {})
        return props.get(prop)


class Application(dbus.service.Object):
    """BlueZ GATT Application"""
    
    def __init__(self, bus):
        self.path = '/org/pocketbot'
        self.services = []
        dbus.service.Object.__init__(self, bus, self.path)
        self.bus = bus
        self.message_callback = None  # Will be set by server
        
        self.add_service(0, SERVICE_UUID, True)
    
    def add_service(self, index, uuid, primary):
        service = GattService(self.bus, index, uuid, primary)
        self.services.append(service)
        return service
    
    def set_message_callback(self, callback):
        """Set callback for when phone sends a message via B002"""
        self.message_callback = callback
        # Wire up the callback to B002
        for service in self.services:
            for i, char in enumerate(service.characteristics):
                if i == 1:  # B002 is char index 1
                    char.write_callback = callback
                    logger.info(f'✓ Message callback wired to B002')
    
    def send_response(self, response_text: str, char_index: int = 0):
        """Send response back to phone via B001 or B003"""
        try:
            if self.services:
                service = self.services[0]
                if char_index < len(service.characteristics):
                    char = service.characteristics[char_index]
                    # Convert text to bytes and set as value
                    byte_array = [ord(c) for c in response_text]
                    char.value = byte_array
                    logger.info(f'📤 Sent response via B{3+char_index:03d}: {response_text}')
                    return True
        except Exception as e:
            logger.error(f'Error sending response: {e}')
        return False
    
    def get_path(self):
        return dbus.ObjectPath(self.path)
    
    @dbus.service.method(DBUS_OM_IFACE, out_signature='a{oa{sa{sv}}}')
    def GetManagedObjects(self):
        """Return all managed objects"""
        logger.info(f'✓ BlueZ called GetManagedObjects() on GATT application')
        response = {}
        
        for service in self.services:
            service_props = service.get_properties()
            response[dbus.ObjectPath(service.path)] = service_props
            
            for char in service.characteristics:
                char_props = char.get_properties()
                response[dbus.ObjectPath(char.path)] = char_props
        
        logger.info(f'  Returning {len(response)} objects to BlueZ')
        return response


class Advertisement(dbus.service.Object):
    """BLE Advertisement"""
    
    def __init__(self, bus, index):
        self.path = '/org/pocketbot/advertisement{}'.format(index)
        self.bus = bus
        dbus.service.Object.__init__(self, bus, self.path)
        
        self.ad_type = 'peripheral'
        self.discoverable = True
        self.local_name = 'Pocketbot'
        self.service_uuids = [SERVICE_UUID]
        self.include_tx_power = True
    
    def get_properties(self):
        return {
            AD_IFACE: {
                'Type': dbus.String(self.ad_type),
                'ServiceUUIDs': dbus.Array(self.service_uuids, signature='s'),
                'LocalName': dbus.String(self.local_name),
                'Discoverable': dbus.Boolean(self.discoverable),
                'IncludeTxPower': dbus.Boolean(self.include_tx_power),
            }
        }
    
    def get_path(self):
        return dbus.ObjectPath(self.path)
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        return self.get_properties()[interface]
    
    @dbus.service.method(dbus.PROPERTIES_IFACE,
                         in_signature='ss', out_signature='v')
    def Get(self, interface, prop):
        return self.get_properties()[interface][prop]
    
    @dbus.service.method(AD_IFACE, in_signature='', out_signature='')
    def Release(self):
        logger.info(f'Advertisement Released: {self.path}')


class PocketbotBleServer:
    """BLE Server with GATT and Advertisement"""
    
    def __init__(self):
        self.mainloop = None
        self.bus = None
        self.adapter_path = None
        self.app = None
        self.advertisement = None
        self.gemini_client = None
        self._setup_gemini()
    
    def _setup_gemini(self):
        """Initialize Gemini API if available"""
        if not GEMINI_AVAILABLE:
            logger.warning("⚠️ google-generativeai not installed - Gemini integration disabled")
            return
        
        api_key = os.environ.get("GEMINI_API_KEY", "")
        if not api_key:
            logger.warning("⚠️ GEMINI_API_KEY not set - Gemini integration disabled")
            return
        
        try:
            genai.configure(api_key=api_key)
            self.gemini_client = genai.GenerativeModel(
                os.environ.get("GEMINI_LIVE_MODEL", "gemini-2.0-flash")
            )
            logger.info("✓ Gemini API initialized")
        except Exception as e:
            logger.error(f"⚠️ Failed to initialize Gemini: {e}")
    
    def process_message_with_gemini(self, user_message: str) -> str:
        """Process message with Gemini and return response"""
        if not self.gemini_client:
            return "Gemini not available"
        
        try:
            logger.info(f"🤖 Calling Gemini with: {user_message}")
            response = self.gemini_client.generate_content(user_message)
            result = response.text
            logger.info(f"🤖 Gemini responded: {result}")
            return result
        except Exception as e:
            logger.error(f"❌ Gemini error: {e}")
            return f"Error: {str(e)}"
    
    def setup(self):
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║      POCKETBOT BLE GATT SERVER - Complete                 ║")
        logger.info("║      GATT Service + Advertisement (Both Required)          ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        
        try:
            # CRITICAL FIX: Set up D-Bus main loop BEFORE creating/registering objects
            # D-Bus needs an active event loop to process method calls like GetManagedObjects()
            logger.info("Step 0: Initializing D-Bus main loop...")
            dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
            self.mainloop = GLib.MainLoop()
            logger.info("  Main loop initialized")
            
            # Schedule the actual setup to run within the main loop
            def run_setup():
                try:
                    self._run_setup()
                except Exception as e:
                    logger.error(f"Setup failed: {e}")
                    import traceback
                    traceback.print_exc()
                    self.mainloop.quit()
                    sys.exit(1)
            
            GLib.idle_add(run_setup)
            
            # Set up signal handlers before running loop
            def signal_handler(sig, frame):
                logger.info("\nShutting down...")
                self.mainloop.quit()
            
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
            
            logger.info("Step 1: Starting D-Bus main loop...")
            logger.info("")
            self.mainloop.run()
            
        except Exception as e:
            logger.error(f"Setup failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    def _run_setup(self):
        """Setup code that runs in the D-Bus main loop"""
        logger.info("Step 2: Finding Bluetooth adapter...")
        self.bus = dbus.SystemBus()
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
        logger.info("Step 3: Creating GATT application...")
        self.app = Application(self.bus)
        logger.info(f"  Application: {self.app.get_path()}")
        logger.info(f"  Service: {SERVICE_UUID}")
        logger.info(f"  Characteristics:")
        
        # Wire up message callback to process incoming writes from phone
        if self.gemini_client:
            self.app.set_message_callback(self._on_phone_message)
            logger.info("  ✓ Gemini bridge active - will process phone messages")
        
        adapter = self.bus.get_object(BLUEZ_SERVICE_NAME, adapter_path)
        gatt_mgr = dbus.Interface(adapter, GATT_MANAGER_IFACE)
        
        logger.info("")
        logger.info("Step 4: Registering GATT service...")
        try:
            gatt_mgr.RegisterApplication(self.app.get_path(), {},
                                         reply_handler=self._on_gatt_success,
                                         error_handler=self._on_gatt_error)
            logger.info("  GATT Registration initiated...")
        except Exception as e:
            logger.error(f"GATT Registration failed: {e}")
            sys.exit(1)
        
        logger.info("")
        logger.info("Step 5: Creating advertisement...")
        self.advertisement = Advertisement(self.bus, 0)
        logger.info(f"  Advertisement: {self.advertisement.get_path()}")
        logger.info(f"  Local Name: Pocketbot")
        logger.info(f"  Service UUID: {SERVICE_UUID}")
        
        ad_mgr = dbus.Interface(adapter, AD_MANAGER_IFACE)
        
        logger.info("")
        logger.info("Step 6: Registering advertisement...")
        try:
            ad_mgr.RegisterAdvertisement(self.advertisement.get_path(), {},
                                        reply_handler=self._on_ad_success,
                                        error_handler=self._on_ad_error)
            logger.info("  Advertisement Registration initiated...")
        except Exception as e:
            logger.error(f"Advertisement Registration failed: {e}")
            sys.exit(1)
        
        logger.info("")
        logger.info("Step 7: Setting adapter properties...")
        props = dbus.Interface(adapter, DBUS_PROP_IFACE)
        props.Set(GATT_ADAPTER_IFACE, 'Powered', dbus.Boolean(True))
        props.Set(GATT_ADAPTER_IFACE, 'Discoverable', dbus.Boolean(True))
        props.Set(GATT_ADAPTER_IFACE, 'DiscoverableTimeout', dbus.UInt32(0))
        logger.info("  Adapter properties set")
        
        logger.info("")
        logger.info("✅ BLE Server Started Successfully!")
        logger.info(f"   Service UUID: {SERVICE_UUID}")
        logger.info(f"   Local Name: Pocketbot")
        logger.info(f"   Advertisement: Active")
        logger.info(f"   GATT Service: Registered")
        logger.info("")
        logger.info("Ready for Buddy Companion discovery...")
        logger.info("")
        logger.info("Press Ctrl+C to stop")
        logger.info("")
    
    def _on_phone_message(self, data: bytes):
        """Callback when phone sends a message via B002"""
        try:
            message = data.decode('utf-8').strip()
            logger.info(f"📱 Phone message: {message}")
            
            # Process with Gemini if available
            if self.gemini_client:
                response = self.process_message_with_gemini(message)
                # Send response back via B001
                if self.app:
                    self.app.send_response(response, char_index=0)
                    logger.info(f"📤 Sent response: {response}")
            else:
                logger.warning("Gemini not available - ignoring message")
                
        except Exception as e:
            logger.error(f"❌ Error processing phone message: {e}")
    
    def _on_gatt_success(self):
        logger.info("✅ GATT Application Registered!")
    
    def _on_gatt_error(self, error):
        logger.error(f"❌ GATT Error: {error}")
        sys.exit(1)
    
    def _on_ad_success(self):
        logger.info("✅ Advertisement Registered!")
    
    def _on_ad_error(self, error):
        logger.error(f"❌ Advertisement Error: {error}")
        sys.exit(1)


if __name__ == '__main__':
    server = PocketbotBleServer()
    server.setup()
