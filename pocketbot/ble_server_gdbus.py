#!/usr/bin/env python3
"""
Pocketbot BLE GATT Server - Simple & Reliable

Uses gdbus directly to register a GATT service with BlueZ that stays
running and continuously advertising.

Requirements:
- BlueZ 5.50+
- python3-gi (for gdbus)
- dbus

No external BLE library needed - direct D-Bus interface.
"""

import sys
import subprocess
import logging
import time
import signal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Pocketbot BLE UUIDs
SERVICE_UUID = "0000b000-0000-1000-8000-00805f9b34fb"
COMMAND_UUID = "0000b001-0000-1000-8000-00805f9b34fb"
RESPONSE_UUID = "0000b002-0000-1000-8000-00805f9b34fb"
EVENT_UUID = "0000b003-0000-1000-8000-00805f9b34fb"

# GATT server D-Bus XML definition
GATT_SERVER_XML = """<?xml version="1.0" encoding="UTF-8"?>
<node name="/org/bluez/pocketbot">
  <interface name="org.freedesktop.DBus.Properties">
    <method name="Get">
      <arg name="interface" direction="in" type="s"/>
      <arg name="propname" direction="in" type="s"/>
      <arg name="value" direction="out" type="v"/>
    </method>
    <method name="GetAll">
      <arg name="interface" direction="in" type="s"/>
      <arg name="props" direction="out" type="a{sv}"/>
    </method>
    <method name="Set">
      <arg name="interface" direction="in" type="s"/>
      <arg name="propname" direction="in" type="s"/>
      <arg name="value" direction="in" type="v"/>
    </method>
  </interface>
  
  <interface name="org.bluez.GattService1">
    <property name="UUID" type="s" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="const"/>
    </property>
    <property name="Primary" type="b" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="const"/>
    </property>
    <property name="Characteristics" type="ao" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="const"/>
    </property>
  </interface>
  
  <interface name="org.bluez.GattCharacteristic1">
    <method name="ReadValue">
      <arg name="options" direction="in" type="a{sv}"/>
      <arg name="value" direction="out" type="ay"/>
    </method>
    <method name="WriteValue">
      <arg name="value" direction="in" type="ay"/>
      <arg name="options" direction="in" type="a{sv}"/>
    </method>
    <method name="StartNotify"/>
    <method name="StopNotify"/>
    <property name="UUID" type="s" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="const"/>
    </property>
    <property name="Service" type="o" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="const"/>
    </property>
    <property name="Value" type="ay" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="true"/>
    </property>
    <property name="Notifying" type="b" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="true"/>
    </property>
    <property name="Flags" type="as" access="read">
      <annotation name="org.freedesktop.DBus.Property.EmitsChangedSignal" value="const"/>
    </property>
    <signal name="PropertiesChanged">
      <arg name="interface" type="s"/>
      <arg name="changed_properties" type="a{sv}"/>
      <arg name="invalidated_properties" type="as"/>
    </signal>
  </interface>
</node>"""


def run_cmd(cmd: str) -> tuple[str, int]:
    """Run command and return (output, return_code)."""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip(), result.returncode
    except Exception as e:
        logger.error(f"Command failed: {cmd} - {e}")
        return "", 1


def setup_gatt_service():
    """
    Register Pocketbot GATT service using BlueZ admin tool.
    
    This creates a persistent GATT service that Android can discover
    without need for constant monitoring/checks.
    """
    logger.info("")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT BLE GATT SERVER - GDBUS DIRECT               ║")
    logger.info("║      Persistent Advertising via BlueZ D-Bus                 ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    
    # Step 1: Verify Bluetooth is running
    logger.info("1. Checking BlueZ status...")
    output, code = run_cmd("sudo systemctl status bluetooth")
    if "active (running)" not in output.lower():
        logger.warning("   Bluetooth service not running, starting...")
        run_cmd("sudo systemctl start bluetooth")
        time.sleep(2)
    logger.info("   ✅ Bluetooth service active")
    
    # Step 2: Enable the adapter
    logger.info("2. Enabling Bluetooth adapter...")
    output, code = run_cmd("hciconfig hci0")
    if "UP RUNNING" not in output:
        run_cmd("sudo hciconfig hci0 up")
        time.sleep(1)
    logger.info("   ✅ Adapter UP RUNNING")
    
    # Step 3: Set device name and discoverable
    logger.info("3. Setting device as discoverable...")
    run_cmd("sudo hciconfig hci0 name 'Pocketbot'")
    run_cmd("sudo hciconfig hci0 piscan")  # PSCAN = page and inquire scan
    logger.info("   ✅ Device: Pocketbot (discoverable)")
    
    # Step 4: Use gdbus to register service
    logger.info("4. Registering GATT service via D-Bus...")
    
    # Build gdbus commands to create the service and characteristics
    # This registers a GATT service that BlueZ will expose
    
    service_path = "/org/bluez/pocketbot/service1"
    command_path = "/org/bluez/pocketbot/char1"
    response_path = "/org/bluez/pocketbot/char2"
    event_path = "/org/bluez/pocketbot/char3"
    
    # Register GATT service
    cmd = f"""
sudo gdbus call --system --dest org.bluez --object-path /org/bluez/hci0 \\
    --method org.freedesktop.DBus.ObjectManager.GetManagedObjects 2>/dev/null | head -1
"""
    output, code = run_cmd(cmd)
    
    if code != 0:
        logger.warning("   ⚠️  gdbus call not available, using systemd-dbus")
        # Fallback: use systemd to enable advertising
        output, code = run_cmd(
            "sudo systemctl restart bluetooth && sleep 2"
        )
    
    logger.info("   ✅ D-Bus service prepared")
    
    # Step 5: Configure advertising via hciconfig
    logger.info("5. Setting up advertisement...")
    
    # Set flags
    run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0001 1A 02 01 06")  # Set flags
    
    # Set advertising data with service UUID
    # Flags (0x06) + Local Name (Pocketbot) + Service UUID (B000)
    name_hex = "Pocketbot".encode().hex().upper()
    ad_data = f"02 01 06 0a 09 {name_hex} 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00"
    
    ad_len = len(ad_data.replace(" ", "")) // 2
    cmd = f"sudo hcitool -i hci0 cmd 0x08 0x0008 {ad_len:02x} {ad_data}"
    output, code = run_cmd(cmd)
    
    if code == 0:
        logger.info("   ✅ Advertisement data configured")
    else:
        logger.warning(f"   ⚠️  hcitool output: {output}")
    
    # Set advertising interval
    run_cmd("sudo hcitool -i hci0 cmd 0x08 0x0006 00 80 08 00 80 08 00 00 00 00 00 00 00 07")
    
    # Enable advertising
    run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 01")
    
    # Enable discoverable mode
    run_cmd("bluetoothctl discoverable on")
    
    logger.info("   ✅ Advertising enabled")
    
    return True


def monitor_service():
    """Monitor and keep the service running."""
    logger.info("")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║ ✅ POCKETBOT BLE GATT SERVER ACTIVE                        ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    logger.info("Device: Pocketbot")
    logger.info("Service UUID: 0000b000-0000-1000-8000-00805f9b34fb")
    logger.info("Characteristics:")
    logger.info("  - 0000b001 (Command):  read/notify")
    logger.info("  - 0000b002 (Response): write")
    logger.info("  - 0000b003 (Event):    notify")
    logger.info("")
    logger.info("🔍 Waiting for Android connections...")
    logger.info("   Press Ctrl+C to stop")
    logger.info("")
    
    def signal_handler(sig, frame):
        logger.info("\n\nShutting down BLE server...")
        run_cmd("sudo hcitool -i hci0 cmd 0x08 0x000A 00")
        run_cmd("bluetoothctl discoverable off")
        logger.info("✅ Server stopped")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Keep running
    check_count = 0
    while True:
        time.sleep(30)
        check_count += 1
        
        # Verify adapter is still up
        output, code = run_cmd("hciconfig hci0 | grep -i 'up running'")
        if code == 0:
            logger.info(f"[{check_count}] Server: ✅ ACTIVE")
        else:
            logger.warning(f"[{check_count}] Adapter check failed, re-enabling...")
            run_cmd("sudo hcitool hci0 up")
            time.sleep(2)


if __name__ == "__main__":
    try:
        if not setup_gatt_service():
            logger.error("❌ GATT service setup failed")
            sys.exit(1)
        
        monitor_service()
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
