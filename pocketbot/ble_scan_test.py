#!/usr/bin/env python3
"""
Pocketbot BLE Discovery Test - Run on Laptop
Tests if the Pi's BLE advertisement is discoverable with the service UUID filter.

This script simulates what the Android S22 does:
1. Scan for BLE devices
2. Filter for service UUID 0000b000
3. Report what's discovered

Run this on your laptop to debug Pi advertisement issues.
Usage:
  python ble_scan_test.py
  - Scans for 10 seconds
  - Filters for Pocketbot (name) and service UUID
  - Shows raw advertisement data
"""

import asyncio
import logging
from bleak import BleakScanner, BleakClient, AdvertisementData
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
import struct

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

POCKETBOT_SERVICE_UUID = "0000b000-0000-1000-8000-00805f9b34fb"


def parse_advertisement_data(adv_data: AdvertisementData) -> dict:
    """Parse and display advertisement data structure."""
    info = {
        "name": adv_data.local_name,
        "tx_power": adv_data.tx_power,
        "rssi": None,
        "flags": None,
        "service_uuids": adv_data.service_uuids,
        "service_data": adv_data.service_data,
        "manufacturer_data": adv_data.manufacturer_data,
        "raw_data": adv_data.raw,
    }
    return info


async def scan_for_pocketbot(scan_seconds: int = 10) -> None:
    """
    Scan for BLE devices and filter for Pocketbot.
    """
    
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║      POCKETBOT BLE DISCOVERY TEST                           ║")
    logger.info("║      Testing Pi Advertisement from Laptop                   ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    
    logger.info(f"Scanning for BLE devices ({scan_seconds} seconds)...")
    logger.info("")
    
    pocketbot_devices = []
    all_devices = []
    
    async with BleakScanner() as scanner:
        for device in scanner.discovered_devices:
            adv_data = scanner.get_last_advertisement(device)
            all_devices.append((device, adv_data))
            
            # Check if this is Pocketbot
            if adv_data.local_name and "pocketbot" in adv_data.local_name.lower():
                pocketbot_devices.append((device, adv_data))
            
            # Also check for service UUID
            if POCKETBOT_SERVICE_UUID.lower() in [uuid.lower() for uuid in adv_data.service_uuids]:
                if (device, adv_data) not in pocketbot_devices:
                    pocketbot_devices.append((device, adv_data))
        
        await asyncio.sleep(scan_seconds)
    
    # Scan again to catch any new devices
    logger.info("")
    logger.info("Second scan pass to ensure we didn't miss anything...")
    
    async with BleakScanner() as scanner:
        for device in scanner.discovered_devices:
            adv_data = scanner.get_last_advertisement(device)
            
            if (device, adv_data) not in all_devices:
                all_devices.append((device, adv_data))
                
                if adv_data.local_name and "pocketbot" in adv_data.local_name.lower():
                    if (device, adv_data) not in pocketbot_devices:
                        pocketbot_devices.append((device, adv_data))
                
                if POCKETBOT_SERVICE_UUID.lower() in [uuid.lower() for uuid in adv_data.service_uuids]:
                    if (device, adv_data) not in pocketbot_devices:
                        pocketbot_devices.append((device, adv_data))
        
        await asyncio.sleep(2)
    
    logger.info("")
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║ SCAN RESULTS                                               ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    
    if pocketbot_devices:
        logger.info(f"✅ FOUND {len(pocketbot_devices)} Pocketbot device(s)!")
        logger.info("")
        
        for device, adv_data in pocketbot_devices:
            logger.info(f"Device: {device.name}")
            logger.info(f"  Address: {device.address}")
            logger.info(f"  RSSI: {adv_data.rssi}")
            logger.info(f"  Local Name: {adv_data.local_name}")
            logger.info("")
            
            info = parse_advertisement_data(adv_data)
            
            logger.info(f"  Advertised Service UUIDs ({len(adv_data.service_uuids)}):")
            if adv_data.service_uuids:
                for uuid in adv_data.service_uuids:
                    match = "✅ MATCH!" if uuid.lower() == POCKETBOT_SERVICE_UUID.lower() else ""
                    logger.info(f"    - {uuid} {match}")
            else:
                logger.warning("    ⚠️  NO SERVICE UUIDs ADVERTISED!")
            
            logger.info("")
            logger.info(f"  Flags: {info['flags']}")
            logger.info(f"  TX Power: {info['tx_power']}")
            logger.info(f"  Service Data: {bool(info['service_data'])}")
            logger.info(f"  Manufacturer Data: {bool(info['manufacturer_data'])}")
            logger.info("")
            
            if info['raw_data']:
                logger.info(f"  Raw Advertisement Data ({len(info['raw_data'])} bytes):")
                hex_data = ' '.join(f'{b:02x}' for b in info['raw_data'])
                logger.info(f"    {hex_data}")
                logger.info("")
                
                # Try to parse the raw data
                logger.info("  Parsed Advertisement Structure:")
                try:
                    offset = 0
                    while offset < len(info['raw_data']):
                        length = info['raw_data'][offset]
                        if length == 0:
                            break
                        
                        ad_type = info['raw_data'][offset + 1]
                        ad_data = info['raw_data'][offset + 2:offset + 1 + length]
                        
                        type_names = {
                            0x01: "Flags",
                            0x02: "16-bit Service UUIDs (incomplete)",
                            0x03: "16-bit Service UUIDs (complete)",
                            0x04: "32-bit Service UUIDs (incomplete)",
                            0x05: "32-bit Service UUIDs (complete)",
                            0x06: "128-bit Service UUIDs (incomplete)",
                            0x07: "128-bit Service UUIDs (complete)",
                            0x08: "Local Name (shortened)",
                            0x09: "Local Name (complete)",
                            0x0a: "TX Power Level",
                            0x0d: "Class of Device",
                            0x0e: "Simple Pairing Hash",
                            0x0f: "Simple Pairing Rand",
                            0x10: "Security Manager Out-of-Band Flags",
                            0x14: "16-bit Service Data",
                            0x15: "Public Target Address",
                            0x16: "Random Target Address",
                            0x17: "Appearance",
                            0x18: "Advertising Interval",
                            0x19: "LE Bluetooth Device Address",
                            0x1a: "LE Role",
                            0x1b: "Simple Pairing Hash C-256",
                            0x1c: "Simple Pairing Rand C-256",
                            0x1f: "32-bit Service Data",
                            0x20: "Service Data - 128-bit UUID",
                            0x21: "LE Secure Connections Confirmation Value",
                            0x22: "LE Secure Connections Random Value",
                            0x24: "URI",
                            0x25: "Indoor Positioning",
                            0x26: "Transport Discovery Data",
                            0x27: "LE Supported Features",
                            0x28: "Channel Map Update Indication",
                            0x29: "PB-ADV",
                            0x2a: "Mesh Message",
                            0x2b: "Mesh Beacon",
                            0x2c: "Big Info",
                            0x3d: "3D Information Data",
                        }
                        
                        type_name = type_names.get(ad_type, f"Unknown (0x{ad_type:02x})")
                        logger.info(f"    [{offset:3d}] Type 0x{ad_type:02x} ({type_name}): {len(ad_data)} bytes")
                        
                        if ad_data:
                            hex_str = ' '.join(f'{b:02x}' for b in ad_data)
                            logger.info(f"           {hex_str}")
                        
                        offset += 1 + length
                        
                except Exception as e:
                    logger.error(f"    Error parsing: {e}")
                
                logger.info("")
        
        logger.info("╔════════════════════════════════════════════════════════════╗")
        logger.info("║ ✅ DISCOVERY SUCCESS                                        ║")
        logger.info("║ Pocketbot is properly advertising and discoverable!        ║")
        logger.info("╚════════════════════════════════════════════════════════════╝")
        
    else:
        logger.warning("")
        logger.warning("❌ POCKETBOT NOT FOUND!")
        logger.warning("")
        logger.warning(f"Total devices found: {len(all_devices)}")
        logger.warning("")
        
        if all_devices:
            logger.info("All discovered devices:")
            for device, adv_data in all_devices:
                name = adv_data.local_name or "[unnamed]"
                logger.info(f"  - {device.address}: {name}")
                if adv_data.service_uuids:
                    logger.info(f"    Service UUIDs: {', '.join(adv_data.service_uuids)}")
        else:
            logger.warning("No BLE devices found at all!")
        
        logger.warning("")
        logger.warning("╔════════════════════════════════════════════════════════════╗")
        logger.warning("║ ❌ DISCOVERY FAILURE                                       ║")
        logger.warning("║ Troubleshooting steps:                                     ║")
        logger.warning("║ 1. Verify Pi Bluetooth is enabled: hciconfig hci0 up      ║")
        logger.warning("║ 2. Verify BLE server is running on Pi                      ║")
        logger.warning("║ 3. Check RF-kill status: rfkill list                       ║")
        logger.warning("║ 4. Verify service UUID is in advertisement data           ║")
        logger.warning("║ 5. Check laptop BLE adapter: hciconfig                     ║")
        logger.warning("╚════════════════════════════════════════════════════════════╝")
        
        return False
    
    return True


async def test_connection(device: BLEDevice) -> bool:
    """Try to connect to Pocketbot and discover services."""
    logger.info("╔════════════════════════════════════════════════════════════╗")
    logger.info("║ TESTING BLE CONNECTION                                     ║")
    logger.info("╚════════════════════════════════════════════════════════════╝")
    logger.info("")
    
    try:
        logger.info(f"Connecting to {device.name} ({device.address})...")
        
        async with BleakClient(device.address) as client:
            logger.info(f"✅ Connected!")
            logger.info("")
            
            logger.info("Discovering services...")
            services = await client.get_services()
            
            logger.info(f"Found {len(services)} services:")
            for service in services:
                logger.info(f"  Service: {service.uuid}")
                logger.info(f"    Characteristics: {len(service.characteristics)}")
                
                for char in service.characteristics:
                    logger.info(f"      {char.uuid}")
                    logger.info(f"        Properties: {char.properties}")
                    
                    if 'read' in char.properties:
                        try:
                            value = await client.read_gatt_char(char.uuid)
                            logger.info(f"        Value: {value.hex() if value else 'empty'}")
                        except Exception as e:
                            logger.debug(f"        (read failed: {e})")
            
            logger.info("")
            logger.info("✅ Connection test successful!")
            return True
            
    except Exception as e:
        logger.error(f"❌ Connection failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Main test."""
    try:
        success = await scan_for_pocketbot(scan_seconds=10)
        
        if success:
            logger.info("")
            logger.info("Would you like to test connection? (requires manual confirmation)")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
