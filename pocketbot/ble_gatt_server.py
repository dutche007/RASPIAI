#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Proper Bleak Implementation

This creates an actual GATT server (not just advertisement) that:
1. Advertises the Pocketbot service UUID (0000b000-0000-1000-8000-00805f9b34fb)
2. Accepts Android BLE client connections
3. Provides GATT characteristics for command/response/event messaging

The server is discoverable and connectable, so Android apps can:
- Discover "Pocketbot" via BLE scan with service UUID filter
- Connect to the GATT service
- Read/write/notify characteristics
"""

import asyncio
import logging
import sys

from bleak.backends.service import BleakGATTService
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.descriptor import BleakGATTDescriptor

try:
    from bleak_sigspec.utils import local_name_from_kwargs
except ImportError:
    # Fallback if sigspec not available
    local_name_from_kwargs = lambda **kw: kw.get('local_name', 'Pocketbot')

# Try to import the BleakGATTServer - availability varies by platform
try:
    from bleak import BleakGATTServer
except ImportError:
    # Fallback for older Bleak versions
    BleakGATTServer = None

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Pocketbot BLE UUIDs (128-bit)
SERVICE_UUID = "0000b000-0000-1000-8000-00805f9b34fb"
COMMAND_UUID = "0000b001-0000-1000-8000-00805f9b34fb"      # Read/Notify
RESPONSE_UUID = "0000b002-0000-1000-8000-00805f9b34fb"     # Write
EVENT_UUID = "0000b003-0000-1000-8000-00805f9b34fb"        # Notify


class PocketbotGattServer:
    """Pocketbot GATT Server implementation using Bleak."""
    
    def __init__(self):
        self.server = None
        self.is_running = False
        self.client_connected = False
        self.last_command = None
        self.last_response = None
        
    async def handle_read_request(self, char_handle):
        """Handle client read requests."""
        logger.info(f"📖 Read request on characteristic {char_handle}")
        return b"\x00"  # Return dummy data
    
    async def handle_write_request(self, char_handle, data):
        """Handle client write requests."""
        logger.info(f"✍️  Write request on characteristic {char_handle}: {data}")
        self.last_command = data
        return True
    
    async def on_connect(self, name, address):
        """Called when a client connects."""
        logger.info(f"✅ Client connected: {name} ({address})")
        self.client_connected = True
    
    async def on_disconnect(self, name, address):
        """Called when a client disconnects."""
        logger.info(f"❌ Client disconnected: {name} ({address})")
        self.client_connected = False
    
    async def start(self):
        """Start the GATT server."""
        logger.info("")
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║      POCKETBOT BLE GATT SERVER - PROPER BLEAK VERSION      ║")
        logger.info("║      Waiting for Android BLE Client Connections           ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        
        try:
            # Import platform-specific GATT server
            if sys.platform == "linux":
                from bleak.backends.bluezdbus.server import BleakGATTServer as LinuxGATTServer
                ServerClass = LinuxGATTServer
            elif sys.platform == "darwin":
                from bleak.backends.corebluetooth.server import BleakGATTServer as DarwinGATTServer
                ServerClass = DarwinGATTServer
            elif sys.platform == "win32":
                from bleak.backends.winrt.server import BleakGATTServer as WinRTGATTServer
                ServerClass = WinRTGATTServer
            else:
                logger.error(f"❌ Unsupported platform: {sys.platform}")
                return False
            
            logger.info(f"1. Using {ServerClass.__name__} for {sys.platform}")
            
            # Build GATT service definition
            logger.info("2. Building GATT service definition...")
            
            # Create service
            service = BleakGATTService(uuid=SERVICE_UUID, is_primary=True)
            
            # Add Command characteristic (0xB001)
            command_char = BleakGATTCharacteristic(
                uuid=COMMAND_UUID,
                properties=["read", "notify"],
                permissions=["read"],
                description="Pocketbot Command Input"
            )
            service.add_characteristic(command_char)
            
            # Add Response characteristic (0xB002)
            response_char = BleakGATTCharacteristic(
                uuid=RESPONSE_UUID,
                properties=["write"],
                permissions=["write"],
                description="Pocketbot Response Output"
            )
            service.add_characteristic(response_char)
            
            # Add Event characteristic (0xB003)
            event_char = BleakGATTCharacteristic(
                uuid=EVENT_UUID,
                properties=["notify"],
                permissions=["read"],
                description="Pocketbot Event Notifications"
            )
            service.add_characteristic(event_char)
            
            logger.info("   ✅ Service B000 with 3 characteristics defined")
            logger.info("     - B001: Command (read/notify)")
            logger.info("     - B002: Response (write)")
            logger.info("     - B003: Event (notify)")
            
            # Create GATT server
            logger.info("3. Starting GATT server...")
            self.server = ServerClass(
                services=[service],
                local_name="Pocketbot",
            )
            
            await self.server.start()
            self.is_running = True
            
            logger.info("   ✅ GATT server started")
            logger.info("")
            logger.info("╔════════════════════════════════════════════════════════════╗")
            logger.info("║ ✅ GATT SERVER READY FOR CONNECTIONS                      ║")
            logger.info("╚════════════════════════════════════════════════════════════╝")
            logger.info("")
            logger.info("Android Buddy Companion can now:")
            logger.info("  1. Scan for BLE devices")
            logger.info("  2. Discover 'Pocketbot' with service UUID B000")
            logger.info("  3. Connect and interact with characteristics")
            logger.info("")
            logger.info("Press Ctrl+C to stop the server")
            logger.info("")
            
            # Keep server running
            try:
                while True:
                    await asyncio.sleep(1)
                    if self.client_connected:
                        # Optionally do something with connected client
                        pass
            except KeyboardInterrupt:
                logger.info("\n\nShutting down GATT server...")
                await self.server.stop()
                self.is_running = False
                logger.info("✅ GATT server stopped")
                return True
            
        except ImportError as e:
            logger.error(f"❌ GATT server not available: {e}")
            logger.error("   On Raspberry Pi, Bleak GATT server requires:")
            logger.error("   - bluez >= 5.50")
            logger.error("   - dbus (BlueZ D-Bus interface)")
            logger.error("   - python3-dbus")
            logger.error("")
            logger.error("   Try: sudo apt-get install python3-dbus libdbus-1-dev")
            return False
        except Exception as e:
            logger.error(f"❌ Failed to start GATT server: {e}")
            import traceback
            traceback.print_exc()
            return False


async def main():
    """Main entry point."""
    server = PocketbotGattServer()
    success = await server.start()
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
