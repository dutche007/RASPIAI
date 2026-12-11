#!/usr/bin/env python3
"""Pocketbot BLE Server Test - Standalone Version for Pi.

This version works without requiring pocketbot as a package.
Copy this file to ~/pocketbot/ and run: python3 test_ble_standalone.py
"""

import asyncio
import logging
import sys

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def test_imports():
    """Test that BLE imports are available."""
    logger.info("=" * 60)
    logger.info("TEST 1: Checking BLE Dependencies")
    logger.info("=" * 60)

    try:
        import bleak
        # Try to get version (not all Bleak versions expose __version__)
        try:
            version = bleak.__version__
        except AttributeError:
            try:
                from importlib.metadata import version
                version = version("bleak")
            except:
                version = "unknown"
        logger.info(f"✅ Bleak installed (version: {version})")
        return True
    except ImportError as e:
        logger.error(f"❌ Bleak not installed: {e}")
        logger.error("   Install with: pip3 install bleak>=0.21.0")
        return False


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
        logger.error("   Ensure Bluetooth is enabled: sudo systemctl status bluetooth")
        logger.error("   Check permissions: groups | grep bluetooth")
        return False


async def test_service_definitions():
    """Test BLE service and characteristic UUIDs."""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: BLE Service Definitions")
    logger.info("=" * 60)

    import uuid

    # Pocketbot Custom GATT Service (from BLE_PROTOCOL.md)
    SERVICE_UUID = uuid.UUID("0000B000-0000-1000-8000-00805F9B34FB")
    COMMAND_UUID = uuid.UUID("0000B001-0000-1000-8000-00805F9B34FB")  # Pi → Phone
    RESPONSE_UUID = uuid.UUID("0000B002-0000-1000-8000-00805F9B34FB")  # Phone → Pi
    EVENT_UUID = uuid.UUID("0000B003-0000-1000-8000-00805F9B34FB")  # Phone → Pi

    logger.info(f"✅ Pocketbot BLE service definitions loaded")
    logger.info(f"   Service UUID (B000): {SERVICE_UUID}")
    logger.info(f"   Command UUID (B001): {COMMAND_UUID}")
    logger.info(f"   Response UUID (B002): {RESPONSE_UUID}")
    logger.info(f"   Event UUID (B003): {EVENT_UUID}")

    return True


async def test_bluetooth_status():
    """Check Bluetooth system status on Pi."""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 4: Bluetooth System Status")
    logger.info("=" * 60)

    import subprocess

    # Check if Bluetooth service is running
    try:
        result = subprocess.run(
            ["sudo", "systemctl", "is-active", "bluetooth"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            logger.info(f"✅ Bluetooth service is running")
        else:
            logger.warning(f"⚠️  Bluetooth service may not be running")
            logger.warning(f"   Run: sudo systemctl start bluetooth")
            return False
    except Exception as e:
        logger.warning(f"⚠️  Could not check Bluetooth service: {e}")

    # Check if user is in bluetooth group
    try:
        result = subprocess.run(
            ["groups"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if "bluetooth" in result.stdout:
            logger.info(f"✅ User is in 'bluetooth' group")
        else:
            logger.warning(f"⚠️  User not in 'bluetooth' group")
            logger.warning(f"   Run: sudo usermod -a -G bluetooth $USER")
            logger.warning(f"   Then log out and log back in")
            return False
    except Exception as e:
        logger.warning(f"⚠️  Could not check group membership: {e}")

    return True


async def test_ble_server_framework():
    """Test BLE server initialization (framework only, no GATT yet)."""
    logger.info("\n" + "=" * 60)
    logger.info("TEST 5: BLE Server Framework")
    logger.info("=" * 60)

    import uuid

    class PocketbotBleServer:
        """Minimal BLE server framework."""

        MIN_MTU = 23
        DEFAULT_MTU = 247
        MAX_MTU = 517
        PAYLOAD_MAX = 512

        def __init__(self):
            self.is_running = False
            self.is_connected = False
            self.negotiated_mtu = self.DEFAULT_MTU
            logger.info(f"✅ PocketbotBleServer instance created")
            logger.info(f"   is_running: {self.is_running}")
            logger.info(f"   is_connected: {self.is_connected}")
            logger.info(f"   negotiated_mtu: {self.negotiated_mtu}")

        async def start(self):
            self.is_running = True
            logger.info(f"✅ BLE server framework initialized (ready for GATT setup)")

        async def stop(self):
            self.is_running = False
            logger.info(f"✅ BLE server stopped")

    try:
        server = PocketbotBleServer()
        await server.start()
        await server.stop()
        return True
    except Exception as e:
        logger.error(f"❌ BLE server framework failed: {e}")
        return False


async def run_all_tests():
    """Run all tests sequentially."""
    logger.info("\n")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT BLE SERVER TEST SUITE                       ║")
    logger.info("║      Raspberry Pi Zero 2 W - Standalone Mode               ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")

    results = {}

    # Test 1: Imports
    results["imports"] = await test_imports()
    if not results["imports"]:
        logger.error("\n❌ Dependencies missing. Cannot continue.")
        logger.error("   Install Bleak: pip3 install bleak>=0.21.0")
        return results

    # Test 2: Bluetooth adapter
    results["adapter"] = await test_ble_adapter()

    # Test 3: Service definitions
    results["service_definitions"] = await test_service_definitions()

    # Test 4: Bluetooth system status
    results["bluetooth_status"] = await test_bluetooth_status()

    # Test 5: Server framework
    results["server_framework"] = await test_ble_server_framework()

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
        logger.info("\n✅ All tests passed!")
        logger.info("\nNext steps:")
        logger.info("1. Install Bleak (if not already): pip3 install bleak>=0.21.0")
        logger.info("2. Copy ble_server.py and ble_service.py to ~/pocketbot/")
        logger.info("3. Launch Buddy Companion on Samsung S22")
        logger.info("4. Scan for Pocketbot BLE device")
        logger.info("5. Connect and verify GATT service B000")
    else:
        logger.error("\n⚠️  Some tests failed. See errors above.")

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
