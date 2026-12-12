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
from typing import Dict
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

# Pocketbot D-Bus service (for control methods)
POCKETBOT_SERVICE_NAME = 'com.pocketbot.BleServer'
POCKETBOT_PATH = '/com/pocketbot/BleServer'
POCKETBOT_IFACE = 'com.pocketbot.BleServer'

SERVICE_UUID = '0000b000-0000-1000-8000-00805f9b34fb'
CHAR_B001_UUID = '0000b001-0000-1000-8000-00805f9b34fb'
CHAR_B002_UUID = '0000b002-0000-1000-8000-00805f9b34fb'
CHAR_B003_UUID = '0000b003-0000-1000-8000-00805f9b34fb'

# Global reference to the GATT server for callbacks
_gatt_server_instance = None


class GattCharacteristic(dbus.service.Object):
    """GATT Characteristic"""
    
    # Track subscription state across all characteristics
    subscriptions = {}  # {path: True/False}
    
    def __init__(self, bus, index, uuid, flags, service_path, write_callback=None):
        self.path = service_path + '/char{}'.format(index)
        self.bus = bus
        self.uuid = uuid
        self.flags = flags
        self.notifying = False
        self.value = []
        self.write_callback = write_callback  # Callback for write operations
        
        dbus.service.Object.__init__(self, bus, self.path)
        GattCharacteristic.subscriptions[self.path] = False
    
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
    
    # Signal for property changes (required for notifications)
    @dbus.service.signal(dbus.PROPERTIES_IFACE,
                         signature='sa{sv}as')
    def PropertiesChanged(self, interface, changed, invalidated):
        pass
    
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
        logger.info(f'✓ StartNotify on {self.path}')
        self.notifying = True
        GattCharacteristic.subscriptions[self.path] = True
        
        # Log all subscription status
        for path, subscribed in GattCharacteristic.subscriptions.items():
            char_name = path.split('char')[-1]
            status = "✓ subscribed" if subscribed else "✗ not subscribed"
            logger.debug(f"  B00{char_name}: {status}")
    
    @dbus.service.method('org.bluez.GattCharacteristic1',
                         in_signature='', out_signature='')
    def StopNotify(self):
        logger.info(f'StopNotify on {self.path}')
        self.notifying = False
        GattCharacteristic.subscriptions[self.path] = False
    
    def notify(self, data: bytes):
        """
        Send a notification to subscribed clients.
        Updates the Value property and emits PropertiesChanged signal.
        """
        if not self.notifying:
            logger.warning(f'Notification on {self.path} but notifying={self.notifying}')
        
        # Convert bytes to dbus byte array
        self.value = dbus.Array([dbus.Byte(b) for b in data], signature='y')
        
        # Emit PropertiesChanged signal to BlueZ
        # BlueZ will then send the notification to subscribed clients
        self.PropertiesChanged(
            'org.bluez.GattCharacteristic1',
            {'Value': self.value},
            []
        )
        
        logger.info(f'Notified {self.path}: {len(data)} bytes')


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
        """Send response back to phone via B001 or B003 using GATT notification"""
        try:
            if self.services:
                service = self.services[0]
                if char_index < len(service.characteristics):
                    char = service.characteristics[char_index]
                    # Convert text to bytes
                    data = response_text.encode('utf-8')
                    # Send notification using the notify method
                    char.notify(data)
                    logger.info(f'📤 Sent via B{3+char_index:03d}: {response_text[:100]}...')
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


class PocketbotControlService(dbus.service.Object):
    """
    D-Bus control service for Pocketbot BLE server.
    Exposes methods to send tool requests to the connected phone.
    """
    
    def __init__(self, bus, server_instance):
        """
        Args:
            bus: D-Bus system bus
            server_instance: Reference to PocketbotBleServer for delegating calls
        """
        self.bus = bus
        self.server = server_instance
        
        dbus.service.Object.__init__(self, bus, POCKETBOT_PATH)
        logger.info(f"✓ D-Bus control service registered at {POCKETBOT_PATH}")
    
    @dbus.service.method(POCKETBOT_IFACE,
                         in_signature='sis', out_signature='b')
    def SendToolRequest(self, tool_name, request_id, args_json):
        """
        Send a tool request to the connected phone via B002 notification.
        
        Args:
            tool_name (str): Name of the tool (e.g., 'get_device_info')
            request_id (int): Unique request ID for matching responses
            args_json (str): JSON string of tool arguments
        
        Returns:
            bool: True if request was sent, False if phone not ready
        """
        try:
            # Parse args JSON
            args = {}
            if args_json:
                try:
                    import json
                    args = json.loads(args_json)
                except json.JSONDecodeError as e:
                    logger.error(f"❌ Invalid args JSON: {e}")
                    return False
            
            # Check if phone is ready
            if not self.server.is_phone_ready_for_tools():
                logger.warning(f"❌ Phone not ready for tool requests")
                return False
            
            # Send the request using the server's implementation
            return self.server.send_tool_request_to_phone(tool_name, request_id, args)
        
        except Exception as e:
            logger.error(f"❌ D-Bus SendToolRequest error: {e}")
            return False
    
    @dbus.service.method(POCKETBOT_IFACE,
                         in_signature='', out_signature='b')
    def IsPhoneReady(self):
        """
        Check if phone is connected and ready for tool requests.
        
        Returns:
            bool: True if phone subscribed to B002, False otherwise
        """
        return self.server.is_phone_ready_for_tools()


class PocketbotBleServer:
    """BLE Server with GATT and Advertisement"""
    
    def __init__(self):
        self.mainloop = None
        self.bus = None
        self.adapter_path = None
        self.app = None
        self.advertisement = None
        self.control_service = None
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
    
    def is_phone_ready_for_tools(self) -> bool:
        """Check if phone is connected and subscribed to B002 for tool requests"""
        # Check if B002 (char2) is subscribed
        if not self.app or not self.app.services:
            return False
        
        service = self.app.services[0]
        if len(service.characteristics) < 2:
            return False
        
        # B002 is char index 1
        b002_char = service.characteristics[1]
        is_b002_subscribed = b002_char.notifying
        
        return is_b002_subscribed
    
    def wait_for_phone_ready(self, timeout_seconds: int = 30) -> bool:
        """
        Wait for phone to connect and subscribe to B002.
        Returns True if phone is ready, False if timeout.
        """
        logger.info(f"\n⏳ Waiting for phone to be ready (up to {timeout_seconds}s)...")
        
        start_time = time.time()
        while time.time() - start_time < timeout_seconds:
            if self.is_phone_ready_for_tools():
                logger.info("✅ Phone is ready for tool requests!")
                return True
            
            time.sleep(1)
            elapsed = int(time.time() - start_time)
            logger.debug(f"   Waiting... ({elapsed}s)")
        
        logger.warning(f"⚠️ Phone not ready after {timeout_seconds} seconds")
        return False
    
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
        logger.info("Step 8: Registering D-Bus control service...")
        try:
            # Request a service name on the system bus for external callers
            bus_name = dbus.service.BusName(POCKETBOT_SERVICE_NAME, bus=self.bus)
            # Register the control service on the system bus
            self.control_service = PocketbotControlService(self.bus, self)
            logger.info(f"  Control service registered: {POCKETBOT_SERVICE_NAME}")
            logger.info(f"  Object path: {POCKETBOT_PATH}")
            logger.info("  Available methods:")
            logger.info("    - SendToolRequest(tool_name, request_id, args_json) -> bool")
            logger.info("    - IsPhoneReady() -> bool")
        except Exception as e:
            logger.error(f"⚠️  Control service registration failed: {e}")
            logger.info("   (Continuing - server will work but manual tool requests unavailable)")
            # Non-fatal - continue without D-Bus control
        
        logger.info("")
        logger.info("✅ BLE Server Started Successfully!")
        logger.info(f"   Service UUID: {SERVICE_UUID}")
        logger.info(f"   Local Name: Pocketbot")
        logger.info(f"   Advertisement: Active")
        logger.info(f"   GATT Service: Registered")
        logger.info(f"   Control Service: Ready")
        logger.info("Ready for Buddy Companion discovery...")
        logger.info("")
        logger.info("Press Ctrl+C to stop")
        logger.info("")
    
    def _on_phone_message(self, data: bytes):
        """Callback when phone sends a message via B002"""
        try:
            message = data.decode('utf-8').strip()
            logger.info(f"📱 Phone message: {message}")
            
            # Try to parse as JSON (tool request)
            try:
                import json
                msg_obj = json.loads(message)
                
                if msg_obj.get('type') == 'tool_request':
                    # This is a tool request from Phase 6
                    logger.info(f"🔧 Tool Request: {msg_obj.get('tool')} (ID: {msg_obj.get('id')})")
                    self._handle_tool_request(msg_obj)
                    return
            except json.JSONDecodeError:
                pass
            
            # Not a tool request - process with Gemini if available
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
    
    def _handle_tool_request(self, request_obj: Dict):
        """Handle a Phase 6 tool request from the phone"""
        import json
        
        tool_name = request_obj.get('tool')
        request_id = request_obj.get('id')
        
        try:
            # Build response
            response = {
                "type": "tool_response",
                "id": request_id,
                "tool": tool_name,
                "result": {
                    "status": "not_implemented",
                    "note": "Tool bridge not yet integrated"
                }
            }
            
            # For now, just log that we received it
            logger.info(f"✓ Tool request received: {tool_name}")
            logger.info(f"✓ Would invoke tool handler here")
            
            # Send response back via B001
            if self.app:
                response_json = json.dumps(response)
                self.app.send_response(response_json, char_index=0)
                logger.info(f"📤 Tool response sent: {response_json}")
        except Exception as e:
            logger.error(f"❌ Error handling tool request: {e}")
    
    def send_tool_request_to_phone(self, tool_name: str, request_id: int = 0, args: Dict = None) -> bool:
        """
        Send a tool request to the connected phone via B002 notification.
        
        This simulates Gemini asking the phone for data.
        """
        try:
            if args is None:
                args = {}
            
            request = {
                "type": "tool_request",
                "id": request_id,
                "tool": tool_name,
                "args": args
            }
            
            request_json = json.dumps(request)
            logger.info(f"🔧 Sending tool request: {tool_name} (ID: {request_id})")
            logger.info(f"   Request: {request_json}")
            
            if self.app:
                # Send request via B002 (char_index=1)
                self.app.send_response(request_json, char_index=1)
                logger.info(f"✓ Tool request sent to phone via B002")
                return True
            else:
                logger.error("Application not ready")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error sending tool request: {e}")
            return False
    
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
    
    # Store server instance globally for testing
    global_server = server
    
    logger.info("\n[PHASE 6 TEST MODE]")
    logger.info("Waiting for phone connection and B002 subscription...")
    logger.info("(Give time for Buddy Companion app to connect)\n")
    
    # Main loop with improved test trigger
    try:
        loop = GLib.MainLoop()
        
        # Wait for phone in background, then run test
        def wait_and_test():
            logger.info("\n" + "="*70)
            logger.info("PHASE 6: BLE TOOL REQUEST TEST")
            logger.info("="*70 + "\n")
            
            # Wait for phone to be ready
            if not server.wait_for_phone_ready(timeout_seconds=30):
                logger.error("❌ Phone never connected. Cannot run test.")
                logger.info("Please ensure Buddy Companion app is running on Android device.")
                return False
            
            logger.info("\n📱 Phone is connected and ready!")
            logger.info("Sending test tool requests...\n")
            
            tools = [
                ("get_device_info", 0),
                ("get_battery_level", 1),
                ("get_location", 2),
                ("get_network_info", 3),
            ]
            
            for tool_name, request_id in tools:
                logger.info(f"\n[{request_id+1}/4] Testing {tool_name}...")
                server.send_tool_request_to_phone(tool_name, request_id)
                time.sleep(2)  # Give phone time to respond
            
            logger.info("\n" + "="*70)
            logger.info("TEST SEQUENCE COMPLETE")
            logger.info("="*70)
            logger.info("\n📱 Check Buddy Companion app logs for:")
            logger.info("   - Tool request receipt")
            logger.info("   - Tool execution")
            logger.info("   - Response transmission\n")
            
            return False  # Don't repeat
        
        # Schedule test after minimal delay
        GLib.timeout_add(500, wait_and_test)
        
        loop.run()
    except KeyboardInterrupt:
        logger.info("\nShutting down...")
        sys.exit(0)
