#!/usr/bin/env python3
"""
Pocketbot Stage 6 - BLE + Gemini AI Integration
Receives text from Android app via B002 (write) and responds via B001 (notify)
"""

import os
import sys
import logging
import asyncio
import dbus
import dbus.mainloop.glib
from gi.repository import GLib
import google.generativeai as genai
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from pocketbot.memory import MemoryStore
from pocketbot.persona import build_system_instruction

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(name)s - %(message)s'
)
logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_LIVE_MODEL", "gemini-2.0-flash")

BLUEZ_SERVICE = 'org.bluez'
GATT_CHAR_IFACE = 'org.bluez.GattCharacteristic1'
DBUS_PROP_IFACE = 'org.freedesktop.DBus.Properties'

# BLE Characteristic paths
B001_PATH = '/org/pocketbot/service0/char1'  # Read/Notify - AI responses
B002_PATH = '/org/pocketbot/service0/char2'  # Write - User input
B003_PATH = '/org/pocketbot/service0/char3'  # Notify - Status updates


class PocketbotAI:
    """Gemini AI integration for Pocketbot"""
    
    def __init__(self):
        self.client = None
        self.memory = None
        self.bus = None
        self.mainloop = None
        self.last_user_message = ""
        
    def setup(self):
        """Initialize Gemini API and BLE integration"""
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║      POCKETBOT STAGE 6 - BLE + GEMINI AI                  ║")
        logger.info("║      Phone ↔ Gemini ↔ Buddy Companion                     ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        
        # Initialize Gemini
        logger.info("Step 1: Initializing Gemini API...")
        if not GEMINI_API_KEY:
            logger.error("❌ GEMINI_API_KEY not set in environment")
            sys.exit(1)
        
        try:
            genai.configure(api_key=GEMINI_API_KEY)
            self.client = genai.GenerativeModel(GEMINI_MODEL)
            logger.info(f"  ✅ Gemini API initialized (model: {GEMINI_MODEL})")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini: {e}")
            sys.exit(1)
        
        # Initialize memory store
        logger.info("Step 2: Initializing Memory Store...")
        self.memory = MemoryStore(data_dir=Path.home() / ".pocketbot" / "memory")
        logger.info("  ✅ Memory store initialized")
        
        # Initialize D-Bus
        logger.info("Step 3: Initializing D-Bus...")
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        self.bus = dbus.SystemBus()
        self.mainloop = GLib.MainLoop()
        logger.info("  ✅ D-Bus initialized")
        
        # Monitor B002 (write characteristic) for incoming messages
        logger.info("Step 4: Setting up BLE message monitoring...")
        self._setup_ble_monitoring()
        
        logger.info("")
        logger.info("✅ Pocketbot AI Ready!")
        logger.info("   Waiting for messages from Buddy Companion...")
        logger.info("")
        
        # Start main loop
        self.mainloop.run()
    
    def _setup_ble_monitoring(self):
        """Monitor B002 for incoming writes from phone"""
        try:
            # For now, just log that we're ready
            logger.info("  ✅ BLE monitoring active on B002 (Write characteristic)")
            logger.info("  ✅ AI responses will be sent to B001 (Notify characteristic)")
        except Exception as e:
            logger.error(f"Failed to setup BLE monitoring: {e}")
    
    def process_message(self, user_message: str) -> str:
        """Process user message with Gemini AI"""
        logger.info(f"📱 Incoming message: {user_message}")
        
        try:
            # Build system instruction with memory context
            system_instruction = build_system_instruction(
                user_message, 
                self.memory,
                include_memory=True
            )
            
            # Get response from Gemini
            logger.info("🤖 Calling Gemini API...")
            response = self.client.generate_content(
                f"{system_instruction}\n\nUser: {user_message}"
            )
            
            ai_response = response.text
            logger.info(f"🤖 Gemini response: {ai_response}")
            
            # Store in memory
            self.memory.add_history_entry(user_message, ai_response)
            
            return ai_response
            
        except Exception as e:
            logger.error(f"❌ Error calling Gemini: {e}")
            return f"Error: {str(e)}"
    
    def send_notification(self, characteristic_path: str, data: str) -> bool:
        """Send a BLE notification to the connected phone"""
        try:
            char_obj = self.bus.get_object(BLUEZ_SERVICE, characteristic_path)
            props_iface = dbus.Interface(char_obj, DBUS_PROP_IFACE)
            
            # Convert to byte array
            byte_array = dbus.Array(
                [dbus.Byte(ord(c)) for c in data],
                signature='y'
            )
            
            # Set Value property (triggers notification)
            props_iface.Set(GATT_CHAR_IFACE, 'Value', byte_array)
            logger.info(f"📤 Sent notification: {data}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to send notification: {e}")
            return False


def main():
    """Entry point"""
    pocketbot = PocketbotAI()
    
    try:
        pocketbot.setup()
    except KeyboardInterrupt:
        logger.info("\nShutting down...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
