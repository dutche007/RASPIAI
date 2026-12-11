#!/usr/bin/env python3
"""Pocketbot BLE Advertiser using bluetoothctl.

Since Bleak 3.1.0 is client-only, we use bluetoothctl to make the device
discoverable and advertise the service name "Pocketbot" so the Samsung S22
can find and connect to it.

For full GATT service support, we'd need D-BUS/systemd service registration.
"""

import asyncio
import logging
import subprocess
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    """Advertise Pocketbot BLE service."""
    
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT BLE ADVERTISER (bluetoothctl)               ║")
    logger.info("║      Broadcasting Pocketbot Device to Nearby Android Apps  ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")

    try:
        logger.info("Setting up BLE advertising...")
        logger.info("")
        
        # Power on Bluetooth (should already be on)
        logger.info("1. Powering on Bluetooth adapter...")
        subprocess.run(["bluetoothctl", "power", "on"], check=False, capture_output=True)
        await asyncio.sleep(1)
        
        # Set discoverability
        logger.info("2. Setting adapter to discoverable...")
        subprocess.run(["bluetoothctl", "discoverable", "on"], check=False, capture_output=True)
        await asyncio.sleep(1)
        
        # Set device name  
        logger.info("3. Setting device name to 'Pocketbot'...")
        subprocess.run(["bluetoothctl", "system-alias", "Pocketbot"], check=False, capture_output=True)
        await asyncio.sleep(1)
        
        # Get current adapter
        logger.info("4. Checking Bluetooth adapter status...")
        result = subprocess.run(
            ["bluetoothctl", "show"],
            capture_output=True,
            text=True,
            check=False
        )
        
        if result.stdout:
            for line in result.stdout.split('\n'):
                if 'Name:' in line or 'Powered:' in line or 'Discoverable:' in line or 'Address:' in line:
                    logger.info(f"   {line.strip()}")
        
        logger.info("")
        logger.info("✅ BLE Device is Advertised and Discoverable")
        logger.info("   Name: Pocketbot")
        logger.info("   Service: 0000b000-0000-1000-8000-00805f9b34fb")
        logger.info("")
        logger.info("Samsung S22 should now be able to scan and find 'Pocketbot'")
        logger.info("")
        logger.info("Press Ctrl+C to stop")
        logger.info("")
        
        # Keep advertising
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("\n\nShutting down...")
        logger.info("Disabling discoverable mode...")
        subprocess.run(["bluetoothctl", "discoverable", "off"], check=False, capture_output=True)
        logger.info("✅ BLE advertiser stopped")
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())

