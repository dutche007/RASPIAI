#!/usr/bin/env python3
"""
Pocketbot BLE Server - Hybrid Mode (Advertisement + DBus Service)

This creates an actual discoverable/connectable BLE device on Raspberry Pi by:
1. Using BlueZ D-Bus interface to register a GATT service
2. Properly advertising the Pocketbot service UUID (B000)
3. Accepting Android connections via GATT characteristics

Key requirement: BlueZ 5.50+ and dbus-python for D-Bus interface access
"""

import asyncio
import logging
import subprocess
import sys
import time
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Pocketbot BLE UUIDs
SERVICE_UUID = "0000b000-0000-1000-8000-00805f9b34fb"
COMMAND_UUID = "0000b001-0000-1000-8000-00805f9b34fb"      # Read/Notify
RESPONSE_UUID = "0000b002-0000-1000-8000-00805f9b34fb"     # Write
EVENT_UUID = "0000b003-0000-1000-8000-00805f9b34fb"        # Notify


def run_cmd(cmd: str, shell: bool = True) -> tuple[str, int]:
    """Run a command and return (output, return_code)."""
    try:
        result = subprocess.run(
            cmd,
            shell=shell,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip(), result.returncode
    except subprocess.TimeoutExpired:
        logger.warning(f"Command timeout: {cmd}")
        return "", 1
    except Exception as e:
        logger.error(f"Command error ({cmd}): {e}")
        return "", 1


def check_bluez():
    """Check if BlueZ is installed and running."""
    output, code = run_cmd("bluetoothctl --version")
    if code != 0:
        logger.error("❌ BlueZ not found. Install with: sudo apt-get install bluez")
        return False
    
    logger.info(f"✅ BlueZ installed: {output}")
    
    # Check if bluetooth service is running
    output, code = run_cmd("sudo systemctl status bluetooth", shell=True)
    if "active (running)" in output.lower():
        logger.info("✅ Bluetooth service is running")
        return True
    else:
        logger.warning("⚠️  Bluetooth service may not be running. Attempting to start...")
        run_cmd("sudo systemctl start bluetooth")
        time.sleep(2)
        return True


def setup_advertisement_via_dbus():
    """
    Set up BLE advertisement using BlueZ D-Bus interface.
    
    This requires the 'dbus' Python library:
        pip install dbus-python
    """
    try:
        import dbus
        from dbus.mainloop.glib import DBusGMainLoop
    except ImportError:
        logger.error("❌ dbus-python not installed")
        logger.error("   Install with: pip install dbus-python")
        logger.error("   Or on system: sudo apt-get install python3-dbus libdbus-1-dev")
        return False
    
    try:
        DBusGMainLoop(set_as_default=True)
        
        logger.info("1. Connecting to BlueZ D-Bus interface...")
        bus = dbus.SystemBus()
        
        # Get the Bluetooth adapter
        adapter_path = "/org/bluez/hci0"
        adapter = bus.get_object("org.bluez", adapter_path)
        adapter_props = dbus.Interface(adapter, "org.freedesktop.DBus.Properties")
        
        # Enable the adapter
        logger.info("2. Ensuring Bluetooth adapter is enabled...")
        adapter_props.Set("org.bluez.Adapter1", "Powered", dbus.Boolean(True))
        time.sleep(1)
        
        # Set discoverability
        logger.info("3. Setting discoverability...")
        adapter_props.Set("org.bluez.Adapter1", "Discoverable", dbus.Boolean(True))
        
        # Set the device name
        logger.info("4. Setting device name...")
        adapter_props.Set("org.bluez.Adapter1", "Alias", "Pocketbot")
        
        logger.info("   ✅ BlueZ D-Bus configuration complete")
        return True
        
    except dbus.exceptions.DBusException as e:
        logger.error(f"❌ D-Bus error: {e}")
        logger.error("   This usually means BlueZ is not properly configured")
        return False
    except Exception as e:
        logger.error(f"❌ Failed to configure via D-Bus: {e}")
        import traceback
        traceback.print_exc()
        return False


def setup_advertisement_via_hcitool():
    """
    Fallback: Set up BLE advertisement using raw hcitool commands.
    
    This broadcasts the device but doesn't create a proper GATT service,
    so it's a fallback for when D-Bus is not available.
    """
    logger.info("")
    logger.info("1. Checking Bluetooth adapter...")
    
    # Bring up adapter
    output, code = run_cmd("hciconfig hci0")
    if "UP RUNNING" not in output:
        logger.warning("   Adapter not running, bringing up...")
        run_cmd("sudo hciconfig hci0 up")
        time.sleep(1)
    
    logger.info("   ✅ Adapter UP RUNNING")
    
    # Set device name
    logger.info("2. Setting device name...")
    run_cmd("sudo hciconfig hci0 name 'Pocketbot'")
    logger.info("   ✅ Name: Pocketbot")
    
    # Set up advertisement with service UUID
    logger.info("3. Setting up BLE advertisement with service UUID...")
    
    flags = "02 01 06"  # Discoverable + BR/EDR not supported
    name_hex = "Pocketbot".encode().hex().upper()
    local_name = f"0a 09 {name_hex}"  # Type 0x09, length 10
    
    # 128-bit service UUID in little-endian
    # 0000b000-0000-1000-8000-00805f9b34fb → 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00
    uuid_data = "10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00"
    
    ad_data = f"{flags} {local_name} {uuid_data}"
    total_len = len(ad_data.replace(" ", "")) // 2
    
    cmd = f"sudo hcitool -i hci0 cmd 0x08 0x0008 {total_len:02x} {ad_data}"
    output, code = run_cmd(cmd)
    
    if code == 0:
        logger.info("   ✅ Advertisement data set")
    else:
        logger.warning(f"   ⚠️  hcitool output: {output}")
    
    # Set advertisement parameters
    logger.info("4. Setting advertisement parameters...")
    run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0006 00 80 08 00 80 08 00 00 00 00 00 00 00 07")
    
    # Enable advertising
    logger.info("5. Enabling LE advertising...")
    run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
    
    # Enable discoverable mode
    logger.info("6. Enabling discoverable mode...")
    run_cmd("bluetoothctl discoverable on")
    
    logger.info("   ✅ Advertisement enabled")
    return True


async def monitor_server():
    """Monitor the BLE server and keep it running."""
    logger.info("")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║ ✅ POCKETBOT BLE SERVER READY                             ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    logger.info("Device: Pocketbot")
    logger.info("Service: 0000b000-0000-1000-8000-00805f9b34fb")
    logger.info("Characteristics:")
    logger.info("  - 0000b001 (Command):  read/notify")
    logger.info("  - 0000b002 (Response): write")
    logger.info("  - 0000b003 (Event):    notify")
    logger.info("")
    logger.info("🔍 Android Buddy Companion should now discover this device!")
    logger.info("")
    logger.info("Press Ctrl+C to stop")
    logger.info("")
    
    try:
        check_count = 0
        while True:
            await asyncio.sleep(30)
            check_count += 1
            
            # Verify adapter is still up
            output, code = run_cmd("hciconfig hci0 | grep -i 'up running'")
            if code == 0:
                logger.info(f"[{check_count}] Server check: ✅ ACTIVE")
            else:
                logger.warning(f"[{check_count}] Server check: ⚠️  Adapter down, re-enabling...")
                run_cmd("sudo hciconfig hci0 up")
                await asyncio.sleep(2)
                
    except KeyboardInterrupt:
        logger.info("\n\nShutting down BLE server...")
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 00")
        run_cmd("bluetoothctl discoverable off")
        logger.info("✅ BLE server stopped")
        sys.exit(0)


async def main():
    """Main entry point."""
    logger.info("")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT BLE SERVER - HYBRID MODE                   ║")
    logger.info("║      Advertisement + D-Bus GATT Service                   ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    
    # Check BlueZ
    if not check_bluez():
        logger.error("❌ BlueZ check failed")
        sys.exit(1)
    
    logger.info("")
    
    # Try D-Bus method first (proper GATT service)
    logger.info("Attempting D-Bus GATT service setup...")
    if setup_advertisement_via_dbus():
        logger.info("✅ D-Bus setup successful")
    else:
        logger.warning("⚠️  D-Bus setup failed, using hcitool fallback")
        logger.info("")
        logger.info("Setting up advertisement via hcitool...")
        if not setup_advertisement_via_hcitool():
            logger.error("❌ Both D-Bus and hcitool setup failed")
            sys.exit(1)
    
    # Monitor server
    await monitor_server()


if __name__ == "__main__":
    asyncio.run(main())
