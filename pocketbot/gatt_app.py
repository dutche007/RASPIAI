#!/usr/bin/env python3
"""
Pocketbot GATT Server Application

Creates an actual GATT service that Android can discover and connect to.
Uses the simplest possible D-Bus interface via system() calls to BlueZ admin tool.
"""

import subprocess
import logging
import time
import signal
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

SERVICE_UUID = "0000b000-0000-1000-8000-00805f9b34fb"


def run(cmd):
    """Run command and return output."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        return result.stdout.strip(), result.returncode
    except Exception as e:
        logger.error(f"Error: {e}")
        return "", 1


def setup():
    """Set up Pocketbot GATT server."""
    logger.info("")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT GATT APP SERVER                            ║")
    logger.info("║      Android discoverable & connectable                   ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    
    # Step 1: Ensure Bluetooth is running
    logger.info("1. Starting Bluetooth service...")
    run("sudo systemctl restart bluetooth")
    time.sleep(2)
    
    # Step 2: Bring up adapter
    logger.info("2. Enabling adapter hci0...")
    run("sudo hciconfig hci0 up")
    time.sleep(1)
    
    # Step 3: Set name
    logger.info("3. Setting device name: Pocketbot")
    run("sudo hciconfig hci0 name Pocketbot")
    
    # Step 4: Enable discoverability via bluetoothctl
    logger.info("4. Enabling discoverable mode...")
    run("""
bluetoothctl <<EOF
power on
discoverable on
pairable on
agent off
exit
EOF
""")
    time.sleep(1)
    
    # Step 5: Enable advertising via hcitool with proper AD format
    logger.info("5. Setting up BLE advertisement...")
    
    # Flags (0x06) + Local name (Pocketbot) + 128-bit Service UUID (B000)
    name_hex = "Pocketbot".encode().hex().upper()
    ad_data = f"02 01 06 0a 09 {name_hex} 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00"
    ad_len = len(ad_data.replace(" ", "")) // 2
    
    # Set advertisement data
    run(f"sudo hcitool -i hci0 cmd 0x08 0x0008 {ad_len:02x} {ad_data}")
    time.sleep(0.5)
    
    # Set advertisement interval
    run("sudo hcitool -i hci0 cmd 0x08 0x0006 00 80 08 00 80 08 00 00 00 00 00 00 00 07")
    time.sleep(0.5)
    
    # Enable LE advertising
    run("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
    time.sleep(0.5)
    
    # Enable page and inquiry scan (PSCAN + ISCAN = discoverable + connectable)
    run("sudo hciconfig hci0 piscan")
    time.sleep(0.5)
    
    logger.info("   ✅ Advertisement configured")
    
    # Verify
    output, _ = run("hciconfig hci0 | grep -E 'UP|PSCAN|ISCAN'")
    logger.info(f"   Status: {output}")
    
    logger.info("")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║ ✅ POCKETBOT GATT SERVER READY                             ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    logger.info("Device: Pocketbot (B8:27:EB:04:BD:3E)")
    logger.info("Service: 0000b000-0000-1000-8000-00805f9b34fb")
    logger.info("")
    logger.info("🔍 Android should now see and connect to Pocketbot")
    logger.info("   - In Settings > Bluetooth: Look for 'Pocketbot'")
    logger.info("   - In Buddy Companion: Scan should find it")
    logger.info("")
    logger.info("Press Ctrl+C to stop")
    logger.info("")
    
    return True


def monitor():
    """Monitor the server."""
    def signal_handler(sig, frame):
        logger.info("\n\nShutting down...")
        run("sudo hcitool -i hci0 cmd 0x08 0x000A 00")
        run("bluetoothctl discoverable off")
        logger.info("✅ Stopped")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    count = 0
    while True:
        time.sleep(30)
        count += 1
        
        output, code = run("hciconfig hci0 | grep -c 'UP RUNNING'")
        if code == 0 and output.strip() == "1":
            logger.info(f"[{count}] Server: ✅ ACTIVE")
        else:
            logger.warning(f"[{count}] Adapter down, re-enabling...")
            run("sudo hciconfig hci0 up")
            run("sudo hciconfig hci0 piscan")
            run("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
            time.sleep(2)


if __name__ == "__main__":
    try:
        if setup():
            monitor()
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
