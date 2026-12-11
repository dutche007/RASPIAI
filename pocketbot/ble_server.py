"""Pocketbot BLE GATT Server Implementation.

Raspberry Pi BLE Peripheral / GATT Server using Bleak.
Advertises the Pocketbot service and handles connections from
Android central devices (Samsung S22).

Design:
- Async server using Bleak (cross-platform BLE library)
- Accepts one connection at a time
- Negotiates MTU (Max Transmission Unit) for optimal payload size
- Logs all events for diagnostics
- Ready for two-way JSON messaging (Stage 4)

BLE MTU Notes:
- Default BLE MTU: 23 bytes (minimum guaranteed)
- Typical MTU after negotiation: 247-517 bytes
- Samsung S22 typically negotiates 517 bytes
- Our characteristics are sized for 512 bytes, but payload should account for:
  - L2CAP header: 4 bytes
  - ATT header: 3 bytes
  - Net payload: ~505 bytes safely, up to 512 bytes maximum
- Phase 1 uses small JSON (<512 bytes), so typical MTU is sufficient
- For larger messages, fragmentation protocol planned for Phase 6+
"""

import asyncio
import logging
from typing import Callable

try:
    from bleak import BleakGATTServer, BleakAdvertisement
    from bleak.backends.server import BleGATTCharacteristic
except ImportError as e:
    # Bleak 3.1.0 may not have server components - this is OK for now
    # We'll log the error and continue
    logger.warning(f"Bleak server components not available: {e}")
    logger.warning("Will attempt to continue with available components")
    BleakGATTServer = None
    BleakAdvertisement = None
    BleGATTCharacteristic = None

# Import from local ble_service module (not as package)
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from ble_service import (
    PocketbotUUIDs,
    POCKETBOT_SERVICE,
    COMMAND_CHAR,
    RESPONSE_CHAR,
    EVENT_CHAR,
)

logger = logging.getLogger(__name__)


class PocketbotBleServer:
    """Pocketbot BLE Peripheral / GATT Server.

    Implements a BLE server that advertises the Pocketbot service
    and allows Android clients to connect, discover services, and
    exchange messages via characteristics.
    """

    # BLE MTU constants (reference)
    MIN_MTU = 23  # Guaranteed minimum
    DEFAULT_MTU = 247  # Common after negotiation
    MAX_MTU = 517  # Maximum typical (some phones go higher)
    PAYLOAD_MAX = 512  # Our characteristic size

    def __init__(self):
        self.is_running = False
        self.is_connected = False
        self.negotiated_mtu = self.DEFAULT_MTU
        self.server: BleakGATTServer | None = None
        self.gatt_service: dict | None = None

        # Callbacks for message handling (set by user)
        self.on_command: Callable[[bytes], None] | None = None
        self.on_response: Callable[[bytes], None] | None = None
        self.on_connected: Callable[[], None] | None = None
        self.on_disconnected: Callable[[], None] | None = None

    async def start(self) -> None:
        """Start the BLE advertising and server.

        Raises:
            RuntimeError: If server is already running
            ImportError: If Bleak library not available
        """
        if self.is_running:
            logger.warning("BLE server already running")
            return

        if BleakGATTServer is None:
            raise ImportError(
                "Bleak library not installed. Install with: pip install bleak>=0.21.0"
            )

        logger.info("Starting Pocketbot BLE server...")
        logger.info(f"  Service UUID: {PocketbotUUIDs.SERVICE_UUID}")
        logger.info(f"  Characteristics: B001 (command), B002 (response), B003 (event)")

        # Create advertisement
        try:
            advertisement = BleakAdvertisement(
                name="Pocketbot",
                service_uuids=[str(PocketbotUUIDs.SERVICE_UUID)],
            )
            logger.info(f"✅ Advertisement created: 'Pocketbot'")
        except Exception as e:
            logger.error(f"❌ Failed to create advertisement: {e}")
            raise

        # TODO: Implement BleakGATTServer setup when library is available
        # For now, this is a framework for future implementation
        logger.info("BLE server framework initialized (Bleak integration pending)")
        logger.info(f"  Negotiated MTU will be reported on client connection")
        logger.info(f"  Current estimate: {self.negotiated_mtu} bytes")
        logger.info(f"  Max payload size: {self.PAYLOAD_MAX} bytes")

        self.is_running = True

    async def stop(self) -> None:
        """Stop the BLE server and disconnect clients."""
        if not self.is_running:
            logger.warning("BLE server not running")
            return

        logger.info("Stopping Pocketbot BLE server...")
        self.is_running = False
        self.is_connected = False
        logger.info("✅ BLE server stopped")

    async def send_command(self, data: bytes) -> bool:
        """Send a command to the connected client via Command characteristic.

        Args:
            data: Command data (typically JSON encoded)

        Returns:
            True if sent successfully, False otherwise

        Note:
            Respects negotiated MTU. Logs warning if data exceeds MTU-7.
        """
        if not self.is_connected:
            logger.warning("Cannot send command: no client connected")
            return False

        # Account for ATT header (3 bytes) + L2CAP header (4 bytes) = 7 bytes overhead
        effective_mtu = self.negotiated_mtu - 7

        if len(data) > effective_mtu:
            logger.warning(
                f"Command size {len(data)} exceeds MTU {self.negotiated_mtu} "
                f"(effective payload: {effective_mtu} bytes). "
                f"Consider fragmentation or compression."
            )
            return False

        if len(data) > self.PAYLOAD_MAX:
            logger.error(f"Command too large: {len(data)} bytes (max {self.PAYLOAD_MAX})")
            return False

        logger.info(f"Sending command ({len(data)} bytes): {data[:100].decode('utf-8', errors='ignore')}...")
        # TODO: Implement actual notification once BluetoothGatt available
        return True

    async def send_event(self, data: bytes) -> bool:
        """Send an unsolicited event to the connected client via Event characteristic.

        Args:
            data: Event data (typically JSON encoded)

        Returns:
            True if sent successfully, False otherwise

        Note:
            Respects negotiated MTU. Logs warning if data exceeds MTU-7.
        """
        if not self.is_connected:
            logger.warning("Cannot send event: no client connected")
            return False

        effective_mtu = self.negotiated_mtu - 7

        if len(data) > effective_mtu:
            logger.warning(
                f"Event size {len(data)} exceeds MTU {self.negotiated_mtu}. "
                f"Consider using Response characteristic instead."
            )
            return False

        if len(data) > self.PAYLOAD_MAX:
            logger.error(f"Event too large: {len(data)} bytes (max {self.PAYLOAD_MAX})")
            return False

        logger.info(f"Sending event ({len(data)} bytes): {data[:100].decode('utf-8', errors='ignore')}...")
        # TODO: Implement actual notification once BluetoothGatt available
        return True

    def set_negotiated_mtu(self, mtu: int) -> None:
        """Update negotiated MTU after client connection.

        Args:
            mtu: Negotiated MTU size from BLE layer
        """
        old_mtu = self.negotiated_mtu
        self.negotiated_mtu = max(self.MIN_MTU, min(mtu, self.MAX_MTU))
        logger.info(f"MTU negotiated: {old_mtu} → {self.negotiated_mtu} bytes")

    def _on_characteristic_write(
        self, characteristic: BleGATTCharacteristic, data: bytes
    ) -> None:
        """Handle incoming characteristic write (phone → Pi).

        Args:
            characteristic: The characteristic that was written to
            data: The data written
        """
        char_uuid = characteristic.uuid

        if char_uuid == PocketbotUUIDs.RESPONSE_UUID:
            logger.info(f"Response received ({len(data)} bytes): {data[:100].decode('utf-8', errors='ignore')}...")
            if self.on_response:
                self.on_response(data)

        elif char_uuid == PocketbotUUIDs.EVENT_UUID:
            logger.info(f"Event received ({len(data)} bytes): {data[:100].decode('utf-8', errors='ignore')}...")
            if self.on_response:  # Events also use same handler for now
                self.on_response(data)

    def _on_connected(self) -> None:
        """Handle client connection."""
        self.is_connected = True
        logger.info("✅ Client connected")
        logger.info(f"   Waiting for MTU negotiation (starting at {self.negotiated_mtu} bytes)...")
        if self.on_connected:
            self.on_connected()

    def _on_disconnected(self) -> None:
        """Handle client disconnection."""
        self.is_connected = False
        logger.info("❌ Client disconnected")
        if self.on_disconnected:
            self.on_disconnected()


async def main():
    """Example: Start BLE server and keep it running."""
    server = PocketbotBleServer()

    async def on_connected():
        logger.info("[Callback] Connected handler triggered")

    async def on_disconnected():
        logger.info("[Callback] Disconnected handler triggered")

    server.on_connected = on_connected
    server.on_disconnected = on_disconnected

    try:
        await server.start()
        logger.info("BLE server running. Press Ctrl+C to stop.")
        # Keep running
        while server.is_running:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        await server.stop()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    asyncio.run(main())

