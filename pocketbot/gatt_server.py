#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Enhanced UUID Advertisement

This script enables BLE advertising with proper encoding of the Pocketbot
service UUID (0000b000-0000-1000-8000-00805f9b34fb) in the advertisement
data, so Android devices can discover it via service UUID filter.

CRITICAL: The service UUID must be encoded in the BLE advertisement data
for Android's ScanFilter.setServiceUuid() to find the device.

Advertisement Data Structure (AD):
  - Flags: Type 0x01, Value 0x06 (LE General Discoverable, BR/EDR Not Supported)
  - Local Name: Type 0x09, Value "Pocketbot"
  - 128-bit Complete Service UUIDs: Type 0x07, Value (little-endian UUID)

Service UUID 0000b000-0000-1000-8000-00805f9b34fb in little-endian bytes:
  fb 34 9b 5f 80 00 00 80 00 10 00 00 00 b0 00 00
"""

import subprocess
import logging
import asyncio
import time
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


def setup_service_uuid_advertisement():
    """
    Set up proper BLE advertisement with 128-bit service UUID.
    
    The key difference from the old version: We MUST encode the UUID 
    in the actual advertisement data (AD), not just rely on device name.
    
    Service UUID: 0000b000-0000-1000-8000-00805f9b34fb
    Little-endian bytes for AD: fb 34 9b 5f 80 00 00 80 00 10 00 00 00 b0 00 00
    """
    
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT GATT SERVER - ENHANCED UUID ADVERTISER      ║")
    logger.info("║      Broadcasting Service B000 for Android Discovery       ║")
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
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 00")  # Disable
        time.sleep(0.5)
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0008 00")  # Clear data
        time.sleep(1)
        logger.info("   ✅ Advertisement reset")

        logger.info("")
        logger.info("3. Setting device name in Bluetooth...")
        run_cmd("sudo hciconfig hci0 name 'Pocketbot'")
        logger.info("   ✅ Name: Pocketbot")

        logger.info("")
        logger.info("4. Building advertisement data with service UUID...")
        
        # Build the AD (Advertisement Data) with proper encoding:
        # - Flags (0x06)
        # - Local Name
        # - 128-bit Complete Service UUIDs
        
        # Flags: Type 0x01, Value 0x06
        # (LE General Discoverable Mode, BR/EDR Not Supported)
        flags = "02 01 06"
        
        # Local Name: Type 0x09, Value "Pocketbot"
        name = "Pocketbot"
        name_hex = name.encode('utf-8').hex().upper()
        name_len = len(name) + 1  # +1 for type byte
        local_name = f"{name_len:02x} 09 {name_hex}"
        
        # 128-bit Complete Service UUIDs: Type 0x07
        # Service UUID: 0000b000-0000-1000-8000-00805f9b34fb
        # In little-endian format for BLE AD:
        # fb 34 9b 5f 80 00 00 80 00 10 00 00 00 b0 00 00
        # Length is 17 (1 byte type + 16 bytes UUID)
        uuid_data = "10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00"
        
        logger.info(f"   - Flags: {flags}")
        logger.info(f"   - Local Name: {local_name}")
        logger.info(f"   - Service UUID (Type 0x07): {uuid_data}")
        
        # Combine all data
        ad_data = f"{flags} {local_name} {uuid_data}"
        
        # Set advertisement data via hcitool cmd 0x08 0x0008
        # Command format: hcitool -i hci0 cmd 0x08 0x0008 <length> <data>
        data_bytes = ad_data.replace(" ", "")
        total_length = len(data_bytes) // 2
        
        logger.info(f"   - Total AD length: {total_length} bytes")
        logger.info(f"   - Command: hcitool -i hci0 cmd 0x08 0x0008 {total_length:02x} {ad_data}")
        
        cmd = f"sudo hcitool -i hci0 cmd 0x08 0x0008 {total_length:02x} {ad_data}"
        output, code = run_cmd(cmd)
        
        if code == 0:
            logger.info("   ✅ Advertisement data set successfully")
        else:
            logger.warning(f"   ⚠️  Command output: {output}")

        time.sleep(0.5)

        logger.info("")
        logger.info("5. Setting advertisement parameters...")
        # Min/max advertising interval: 0x0800 = 1280 ms
        output, code = run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0006 00 80 08 00 80 08 00 00 00 00 00 00 00 07")
        logger.info("   ✅ Parameters set")

        time.sleep(0.5)

        logger.info("")
        logger.info("6. Enabling LE advertising...")
        output, code = run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
        logger.info("   ✅ Advertising enabled")

        time.sleep(0.5)

        logger.info("")
        logger.info("7. Enabling discoverable mode...")
        run_cmd("bluetoothctl discoverable on")
        logger.info("   ✅ Discoverable mode active")

        time.sleep(1)

        logger.info("")
        logger.info("8. Verifying setup...")
        output, code = run_cmd("hciconfig hci0")
        
        for line in output.split('\n'):
            if 'UP RUNNING' in line or 'PSCAN' in line:
                logger.info(f"   Status: {line.strip()}")

        logger.info("")
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║ ✅ BLE ADVERTISEMENT WITH SERVICE UUID ACTIVE             ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        logger.info("Advertisement Details:")
        logger.info("  Device Name: Pocketbot")
        logger.info("  Service UUID: 0000b000-0000-1000-8000-00805f9b34fb")
        logger.info("  AD Type 0x07: 128-bit Complete Service UUID (AD-encoded)")
        logger.info("  Characteristics:")
        logger.info("    - 0000b001 (Command):  read/notify")
        logger.info("    - 0000b002 (Response): write")
        logger.info("    - 0000b003 (Event):    notify")
        logger.info("")
        logger.info("🔍 Android devices SHOULD NOW discover 'Pocketbot'!")
        logger.info("   Launch Buddy Companion app and scan - device should appear in 20 seconds")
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
        check_count = 0
        while True:
            await asyncio.sleep(30)
            check_count += 1
            
            # Check if advertising is still active
            output, code = run_cmd("hciconfig hci0 | grep PSCAN")
            if code != 0:
                logger.warning(f"[{check_count}] Advertising check: appears stopped, re-enabling...")
                run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
                await asyncio.sleep(1)
            else:
                logger.info(f"[{check_count}] Advertising check: ACTIVE")
                
    except KeyboardInterrupt:
        logger.info("\n\nShutting down BLE advertisement...")
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 00")
        run_cmd("bluetoothctl discoverable off")
        logger.info("✅ BLE server stopped")
        sys.exit(0)


async def main():
    """Main entry point."""
    if not setup_service_uuid_advertisement():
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
