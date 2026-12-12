#!/usr/bin/env python3
"""
Phase 6: Manual tool request sender

Usage: python3 send_tool_request_now.py <tool_name> [request_id] [args_json]

Example:
  python3 send_tool_request_now.py get_device_info
  python3 send_tool_request_now.py get_location 100
  python3 send_tool_request_now.py get_device_info 50 '{}'

This calls the running GATT server via D-Bus to send a tool request to the phone.
No second server is started - uses the existing BLE connection.
"""

import sys
import json
import dbus
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

POCKETBOT_SERVICE_NAME = 'com.pocketbot.BleServer'
POCKETBOT_PATH = '/com/pocketbot/BleServer'
POCKETBOT_IFACE = 'com.pocketbot.BleServer'

def call_server_method(method_name, *args):
    """Call a method on the running Pocketbot BLE server via D-Bus"""
    try:
        bus = dbus.SystemBus()
        server_obj = bus.get_object(POCKETBOT_SERVICE_NAME, POCKETBOT_PATH)
        server_iface = dbus.Interface(server_obj, POCKETBOT_IFACE)
        
        method = getattr(server_iface, method_name)
        result = method(*args)
        return result
        
    except dbus.DBusException as e:
        if 'ServiceUnknown' in str(e):
            logger.error(f"❌ Pocketbot BLE server not found on D-Bus")
            logger.info("\nPossible issues:")
            logger.info("  1. GATT server not running")
            logger.info("     Start with: python3 ~/pocketbot/gatt_server_complete.py")
            logger.info("  2. Server still starting up (wait a moment)")
        else:
            logger.error(f"❌ D-Bus error: {e}")
        return None
    except Exception as e:
        logger.error(f"❌ Error calling server: {e}")
        return None

def check_server_ready():
    """Check if phone is ready for tool requests"""
    logger.info("\n📱 Checking phone connection status...")
    result = call_server_method('IsPhoneReady')
    
    if result is None:
        return False
    
    if result:
        logger.info("✅ Phone is ready for tool requests!")
        return True
    else:
        logger.warning("⚠️  Phone not ready (not subscribed to B002)")
        logger.info("   Ensure Buddy Companion app is running and connected")
        return False

def send_tool_request(tool_name, request_id, args=None):
    """Send a tool request to the phone via the D-Bus interface"""
    if args is None:
        args = {}
    
    # Convert args to JSON string
    args_json = json.dumps(args)
    
    logger.info(f"\n📤 Sending tool request via D-Bus...")
    logger.info(f"   Tool: {tool_name}")
    logger.info(f"   Request ID: {request_id}")
    logger.info(f"   Args: {args_json}")
    
    result = call_server_method('SendToolRequest', tool_name, dbus.Int32(request_id), args_json)
    
    if result is None:
        logger.error("❌ D-Bus call failed")
        return False
    
    if result:
        logger.info("✅ Tool request sent successfully!")
        logger.info("\n📋 Expected flow:")
        logger.info("  1. Android receives notification on B002")
        logger.info("  2. ToolRequestHandler parses request")
        logger.info(f"  3. {tool_name} tool executes")
        logger.info("  4. Result sent back via B001")
        logger.info("  5. Pi receives response")
        return True
    else:
        logger.error("❌ Server rejected request (phone not ready?)")
        return False

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    tool_name = sys.argv[1]
    request_id = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    
    args = {}
    if len(sys.argv) > 3:
        try:
            args = json.loads(sys.argv[3])
        except json.JSONDecodeError as e:
            logger.error(f"❌ Invalid JSON args: {e}")
            sys.exit(1)
    
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      PHASE 6: MANUAL TOOL REQUEST SENDER                   ║")
    logger.info("║      (Via D-Bus to running GATT server)                    ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    
    # Check server readiness
    if not check_server_ready():
        logger.warning("\n⚠️  Sending anyway (server may queue or drop request)...")
    
    # Send the request
    if send_tool_request(tool_name, request_id, args):
        logger.info("\n" + "="*70)
        logger.info("NEXT STEPS")
        logger.info("="*70)
        logger.info("\n1. Watch GATT server logs for:")
        logger.info("   - '📱 Phone message: {\"type\":\"tool_response\",...}'")
        logger.info("   - '✓ Tool response matched request'")
        logger.info("\n2. Watch Android logs (adb logcat | grep -i buddy):")
        logger.info(f"   - 'Tool request received: {tool_name}'")
        logger.info("   - Tool execution and result")
        logger.info("\n3. If response arrives in GATT logs, E2E test PASSED ✓")
        logger.info("="*70 + "\n")
    else:
        logger.error("\n❌ Failed to send tool request")
        sys.exit(1)

if __name__ == '__main__':
    main()
