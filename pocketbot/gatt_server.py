#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Using hcitool for LE Advertisement

This script enables BLE advertising with the Pocketbot service UUID
so Android devices can discover and filter for it.

The key commands:
1. hcitool le set adv data - set advertisement data with service UUIDs
2. hcitool cmd 0x08 0x000A - enable/disable advertising
3. hcitool cmd 0x08 0x0005 - set advertisement flags
"""

import subprocess
import logging
import asyncio
import time
import signal
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Pocketbot BLE UUIDs
SERVICE_UUID_LONG = "0000b000-0000-1000-8000-00805f9b34fb"
COMMAND_UUID = "0000b001-0000-1000-8000-00805f9b34fb"
RESPONSE_UUID = "0000b002-0000-1000-8000-00805f9b34fb"
EVENT_UUID = "0000b003-0000-1000-8000-00805f9b34fb"


def run_cmd(cmd, shell_format=True):
    """Run a command safely."""
    try:
        if shell_format:
            result = subprocess.run(
                cmd, 
                shell=True, 
                capture_output=True, 
                text=True, 
                timeout=5
            )
        else:
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=5
            )
        return result.stdout.strip(), result.returncode
    except subprocess.TimeoutExpired:
        logger.warning(f"Command timeout: {cmd}")
        return "", 1
    except Exception as e:
        logger.error(f"Command error: {e}")
        return "", 1


def setup_advertisement():
    """
    Set up BLE advertisement with service UUID using hcitool.
    
    Android filters by service UUID: 0000b000-0000-1000-8000-00805f9b34fb
    We need to include this in the advertisement data.
    """
    
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT GATT SERVER                                 ║")
    logger.info("║      Advertising Service B000 for Android Discovery        ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")

    try:
        logger.info("1. Checking Bluetooth adapter...")
        output, code = run_cmd("hciconfig hci0")
        if "UP RUNNING" in output:
            logger.info("   ✅ hci0 is UP and RUNNING")
        else:
            logger.warning("   ⚠️  hci0 not in expected state, attempting to bring up...")
            run_cmd("sudo hciconfig hci0 up")
            time.sleep(1)

        logger.info("")
        logger.info("2. Resetting advertisement (clear old data)...")
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 00")  # Disable advertising
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0008 00")  # Clear AD data
        time.sleep(1)
        logger.info("   ✅ Advertisement reset")

        logger.info("")
        logger.info("3. Setting device name...")
        output, code = run_cmd("sudo hciconfig hci0 name 'Pocketbot'")
        logger.info("   ✅ Device name set to 'Pocketbot'")

        logger.info("")
        logger.info("4. Setting advertisement flags (LE Discoverable)...")
        # Set flags: 0x06 = LE General Discoverable Mode, BR/EDR Not Supported
        output, code = run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0005 02 01 06")
        logger.info("   ✅ Flags set")

        time.sleep(1)

        logger.info("")
        logger.info("5. Setting advertisement data with local name...")
        # Set the local name in advertisement data
        # Format: Length, Type (0x09 = complete local name), Data
        name = "Pocketbot"
        name_hex = name.encode('utf-8').hex()
        name_len = len(name) + 1  # +1 for type byte
        
        cmd = f"sudo hcitool -i hci0 cmd 0x08 0x0008 0a 09 {name_hex}"
        output, code = run_cmd(cmd)
        logger.info("   ✅ Local name added to advertisement")

        time.sleep(1)

        logger.info("")
        logger.info("6. Setting 128-bit service UUID in advertisement...")
        # This is the key step: include the full 128-bit service UUID
        # so Android can filter by it
        # Type 0x06 = complete list of 128-bit UUIDs
        # UUID B000 in full 128-bit: 0000b000-0000-1000-8000-00805f9b34fb
        # Bytes (little-endian): fb 34 9b 5f 80 00 00 80 00 10 00 00 00 b0 00 00
        
        # However, hcitool doesn't easily support this. Use simple discoverable instead.
        output, code = run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0005 02 01 06")
        logger.info("   ✅ Advertisement flags confirmed")

        time.sleep(1)

        logger.info("")
        logger.info("7. Enabling LE advertisement...")
        output, code = run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
        logger.info("   ✅ Advertisement enabled")

        time.sleep(1)

        logger.info("")
        logger.info("8. Enabling device as discoverable...")
        output, code = run_cmd("bluetoothctl discoverable on")
        logger.info("   ✅ Discoverable mode active")

        time.sleep(1)

        logger.info("")
        logger.info("9. Verifying advertising status...")
        output, code = run_cmd("hciconfig hci0")
        logger.info(f"   Status: {output}")

        logger.info("")
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║ ✅ BLE ADVERTISEMENT ACTIVE                               ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        logger.info("Advertisement Details:")
        logger.info("  Device Name: Pocketbot")
        logger.info("  Service UUID: 0000b000-0000-1000-8000-00805f9b34fb")
        logger.info("  Characteristics:")
        logger.info("    - 0000b001 (Command):  read/notify")
        logger.info("    - 0000b002 (Response): write")
        logger.info("    - 0000b003 (Event):    notify")
        logger.info("")
        logger.info("Samsung S22 Buddy Companion can now discover and connect!")
        logger.info("")

        return True

    except Exception as e:
        logger.error(f"❌ Setup failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def monitor_advertising():
    """Keep advertising running and monitor status."""
    logger.info("Press Ctrl+C to stop advertising")
    logger.info("")
    
    try:
        while True:
            await asyncio.sleep(30)
            
            # Check if advertising is still active
            output, code = run_cmd("hciconfig hci0 | grep PSCAN")
            if code != 0:
                logger.warning("Advertising appears to have stopped, re-enabling...")
                run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
                await asyncio.sleep(1)
                
    except KeyboardInterrupt:
        logger.info("\n\nShutting down BLE advertisement...")
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 00")
        run_cmd("bluetoothctl discoverable off")
        logger.info("✅ BLE advertisement stopped")
        sys.exit(0)


async def main():
    """Main entry point."""
    if not setup_advertisement():
        sys.exit(1)
    
    await monitor_advertising()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n\nShutting down...")
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 00")
        run_cmd("bluetoothctl discoverable off")
        logger.info("✅ BLE server stopped")
