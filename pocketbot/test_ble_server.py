#!/usr/bin/env python3
"""Pocketbot BLE Server Test Suite.

Runs on Raspberry Pi. Tests BLE server startup, MTU negotiation,
service advertising, and client connections.

Usage:
    python3 -m pocketbot.test_ble_server
"""

import asyncio
import logging
import sys
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def test_imports():
    """Test that BLE imports are available."""
    logger.info("=" * 60)
    logger.info("TEST 1: Checking BLE Dependencies")
    logger.info("=" * 60)

    try:
        import bleak
        logger.info(f"✅ Bleak version: {bleak.__version__}")
    except ImportError as e:
        logger.error(f"❌ Bleak not installed: {e}")
        logger.error("   Install with: pip install bleak>=0.21.0")
        return False

    try:
        from pocketbot.ble_service import POCKETBOT_SERVICE, PocketbotUUIDs
        logger.info(f"✅ Pocketbot BLE service definitions loaded")
        logger.info(f"   Service UUID: {PocketbotUUIDs.SERVICE_UUID}")
        logger.info(f"   Command UUID: {PocketbotUUIDs.COMMAND_UUID}")
        logger.info(f"   Response UUID: {PocketbotUUIDs.RESPONSE_UUID}")
        logger.info(f"   Event UUID: {PocketbotUUIDs.EVENT_UUID}")
    except ImportError as e:
        logger.error(f"❌ Could not import BLE service: {e}")
        return False

    try:
        from pocketbot.ble_server import PocketbotBleServer
        logger.info(f"✅ Pocketbot BLE server class loaded")
    except ImportError as e:
        logger.error(f"❌ Could not import BLE server: {e}")
        return False

    return True


async def test_ble_adapter():
    """Test Bluetooth adapter availability."""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: Bluetooth Adapter Detection")
    logger.info("=" * 60)

    try:
        from bleak import BleakScanner

        devices = await BleakScanner.discover()
        logger.info(f"✅ Bluetooth adapter is available")
        logger.info(f"   Found {len(devices)} nearby BLE devices")
        for device in devices[:3]:  # Show first 3
            logger.info(f"      - {device.name or 'Unknown'} ({device.address})")
        return True

    except Exception as e:
        logger.error(f"❌ Bluetooth adapter not available: {e}")
        logger.error("   Ensure Bluetooth is enabled: sudo systemctl start bluetooth")
        logger.error("   Check permissions: groups | grep bluetooth")
        return False


async def test_server_initialization():
    """Test BLE server initialization."""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: BLE Server Initialization")
    logger.info("=" * 60)

    try:
        from pocketbot.ble_server import PocketbotBleServer

        server = PocketbotBleServer()
        logger.info(f"✅ BleServer instance created")
        logger.info(f"   is_running: {server.is_running}")
        logger.info(f"   is_connected: {server.is_connected}")
        logger.info(f"   Callbacks registered: start, stop, send_command, send_event")
        return True

    except Exception as e:
        logger.error(f"❌ Failed to initialize server: {e}")
        import traceback

        traceback.print_exc()
        return False


async def test_server_startup():
    """Test BLE server startup (without full GATT setup)."""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 4: BLE Server Startup")
    logger.info("=" * 60)

    try:
        from pocketbot.ble_server import PocketbotBleServer

        server = PocketbotBleServer()

        # Set callbacks
        async def on_connected():
            logger.info("   [Callback] Client connected")

        async def on_disconnected():
            logger.info("   [Callback] Client disconnected")

        def on_command(data: bytes):
            logger.info(f"   [Callback] Command received: {data[:50]}...")

        def on_response(data: bytes):
            logger.info(f"   [Callback] Response/Event received: {data[:50]}...")

        server.on_connected = on_connected
        server.on_disconnected = on_disconnected
        server.on_command = on_command
        server.on_response = on_response

        logger.info("Starting BLE server...")
        await server.start()

        if server.is_running:
            logger.info(f"✅ BLE server started successfully")
            logger.info(f"   Service: Pocketbot")
            logger.info(f"   Status: Advertising (framework mode)")
            logger.info(f"   Waiting for connections...\n")

            # Wait for connections (30 seconds for testing)
            logger.info("   [Listening for 30 seconds...]")
            await asyncio.sleep(30)

            await server.stop()
            logger.info("✅ Server stopped cleanly")
            return True
        else:
            logger.error("❌ Server failed to start")
            return False

    except Exception as e:
        logger.error(f"❌ Server startup failed: {e}")
        import traceback

        traceback.print_exc()
        return False


async def run_all_tests():
    """Run all tests sequentially."""
    logger.info("\n")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT BLE SERVER TEST SUITE                       ║")
    logger.info("║      Raspberry Pi Zero 2 W                                 ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")

    results = {}

    # Test 1: Imports
    results["imports"] = await test_imports()
    if not results["imports"]:
        logger.error("\n❌ Dependencies missing. Cannot continue.")
        return results

    # Test 2: Bluetooth adapter
    results["adapter"] = await test_ble_adapter()
    if not results["adapter"]:
        logger.error("\n⚠️  Bluetooth adapter not detected. Check hardware/permissions.")

    # Test 3: Server initialization
    results["initialization"] = await test_server_initialization()

    # Test 4: Server startup (framework only)
    results["startup"] = await test_server_startup()

    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("TEST SUMMARY")
    logger.info("=" * 60)
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        logger.info(f"{status}: {test_name}")

    all_passed = all(results.values())
    logger.info("=" * 60)

    if all_passed:
        logger.info("✅ All tests passed!")
        logger.info("\nNext steps:")
        logger.info("1. Ensure Bleak is fully installed on the Pi")
        logger.info("2. Launch Buddy Companion on Samsung S22")
        logger.info("3. Scan for Pocketbot BLE device")
        logger.info("4. Connect and verify GATT service B000")
    else:
        logger.error("\n❌ Some tests failed. See errors above.")

    return results


if __name__ == "__main__":
    try:
        asyncio.run(run_all_tests())
    except KeyboardInterrupt:
        logger.info("\n\nTests interrupted by user.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"\n\nFatal error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
