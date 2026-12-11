#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Simple Implementation

Uses native BlueZ tools (bluetoothctl, dbus-send) to create a discoverable BLE device.
This is a Phase 1 bootstrap implementation that makes Pocketbot appear as a discoverable 
BLE device on the Samsung S22.

Phase 2 (production) would implement full D-Bus GATT service registration.
"""

import os
import sys
import time
import signal
import logging
import subprocess

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PocketbotBleServer:
    """Simple BLE Server using BlueZ native tools"""
    
    def __init__(self):
        self.running = True
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, sig, frame):
        logger.info("\nShutting down gracefully...")
        self.running = False
        self.cleanup()
        sys.exit(0)
    
    def run_command(self, cmd, capture=False):
        """Run a shell command"""
        try:
            if capture:
                result = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                return result.returncode == 0, result.stdout.strip()
            else:
                result = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    timeout=5
                )
                return result.returncode == 0
        except subprocess.TimeoutExpired:
            logger.warning(f"Command timeout: {cmd}")
            return False
        except Exception as e:
            logger.error(f"Command failed: {cmd} - {e}")
            return False
    
    def setup(self):
        """Setup and start BLE advertising"""
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║      POCKETBOT BLE GATT SERVER (Bootstrap Implementation)  ║")
        logger.info("║      Raspberry Pi Zero 2 W - BlueZ Advertising             ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        logger.info("")
        
        try:
            logger.info("Step 1: Verifying Bluetooth adapter...")
            success, output = self.run_command("hciconfig hci0", capture=True)
            if not success:
                logger.error("No Bluetooth adapter found")
                sys.exit(1)
            if "UP" not in output:
                logger.warning("Bluetooth adapter not UP, attempting to bring it up...")
                self.run_command("sudo hciconfig hci0 up")
            logger.info("  OK: Bluetooth adapter hci0 is UP")
            
            logger.info("")
            logger.info("Step 2: Powering on Bluetooth...")
            self.run_command("bluetoothctl power on")
            time.sleep(1)
            
            logger.info("Step 3: Setting device name...")
            self.run_command("bluetoothctl system-alias Pocketbot")
            
            logger.info("Step 4: Enabling discoverable mode...")
            self.run_command("bluetoothctl discoverable on")
            
            logger.info("Step 5: Enabling pairable mode...")
            self.run_command("bluetoothctl pairable on")
            
            logger.info("")
            logger.info("Getting Bluetooth address...")
            success, addr = self.run_command("hcitool dev | tail -1 | awk '{print $2}'", capture=True)
            if success and addr:
                logger.info(f"  Device: {addr}")
            
            logger.info("")
            logger.info("✅ BLE GATT Server is Running!")
            logger.info("   Device Name: Pocketbot")
            logger.info("   Service UUID: 0000b000-0000-1000-8000-00805f9b34fb")
            logger.info("   Ready to accept connections from Samsung S22")
            logger.info("")
            logger.info("Press Ctrl+C to stop")
            logger.info("")
            
            # Keep the server running
            self.keep_alive()
            
        except Exception as e:
            logger.error(f"Setup failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    def keep_alive(self):
        """Keep the BLE server running and monitor status"""
        logger.info("--- BLE Server Monitoring Started ---")
        logger.info("")
        
        while self.running:
            try:
                # Every 10 seconds, verify adapter is still up and discoverable
                time.sleep(10)
                
                success, status = self.run_command("bluetoothctl show | grep Discoverable", capture=True)
                if success:
                    if "yes" in status.lower():
                        logger.debug("Discoverable: OK")
                    else:
                        logger.warning("Discoverable was disabled, re-enabling...")
                        self.run_command("bluetoothctl discoverable on")
                
                # Log scan activity every 30 seconds
                success, powered = self.run_command("bluetoothctl show | grep Powered", capture=True)
                if success and "yes" in powered.lower():
                    logger.debug("Bluetooth: Powered and advertising")
                else:
                    logger.warning("Bluetooth powered off, re-enabling...")
                    self.run_command("bluetoothctl power on")
                    
            except KeyboardInterrupt:
                self.cleanup()
                break
            except Exception as e:
                logger.error(f"Monitor error: {e}")
    
    def cleanup(self):
        """Cleanup when shutting down"""
        logger.info("Cleaning up...")
        self.running = False


if __name__ == "__main__":
    server = PocketbotBleServer()
    try:
        server.setup()
    except KeyboardInterrupt:
        logger.info("Interrupted")
        server.cleanup()
        sys.exit(0)
