"""Pocketbot BLE GATT Service and Characteristics Definition.

Defines the Custom Pocketbot service and characteristics used for
communication between Raspberry Pi (peripheral/server) and
Samsung S22 (central/client).

Service UUIDs match documentation/BLE_PROTOCOL.md
"""

import uuid
from enum import Enum


class PocketbotUUIDs:
    """Pocketbot BLE UUIDs per BLE_PROTOCOL.md"""

    # Pocketbot Custom GATT Service
    SERVICE_UUID = uuid.UUID("0000B000-0000-1000-8000-00805F9B34FB")

    # Characteristics
    COMMAND_UUID = uuid.UUID("0000B001-0000-1000-8000-00805F9B34FB")  # Pi → Phone (notify)
    RESPONSE_UUID = uuid.UUID("0000B002-0000-1000-8000-00805F9B34FB")  # Phone → Pi (write)
    EVENT_UUID = uuid.UUID("0000B003-0000-1000-8000-00805F9B34FB")  # Phone → Pi (notify)

    # Client Characteristic Configuration Descriptor
    CCCD_UUID = uuid.UUID("00002902-0000-1000-8000-00805F9B34FB")


class CharacteristicProperty(Enum):
    """BLE Characteristic Properties"""
    READ = "read"
    WRITE = "write"
    NOTIFY = "notify"
    INDICATE = "indicate"
    WRITE_WITHOUT_RESPONSE = "write-without-response"


class BleCharacteristic:
    """BLE Characteristic Definition"""

    def __init__(
        self,
        uuid: uuid.UUID,
        name: str,
        properties: list[CharacteristicProperty],
        description: str = "",
        max_length: int = 512,
    ):
        self.uuid = uuid
        self.name = name
        self.properties = properties
        self.description = description
        self.max_length = max_length

    def __repr__(self) -> str:
        props = ", ".join(p.value for p in self.properties)
        return f"{self.name} ({self.uuid}): [{props}]"


class BleService:
    """BLE GATT Service Definition"""

    def __init__(
        self,
        uuid: uuid.UUID,
        name: str,
        characteristics: list[BleCharacteristic] | None = None,
    ):
        self.uuid = uuid
        self.name = name
        self.characteristics = characteristics or []

    def add_characteristic(self, char: BleCharacteristic) -> None:
        """Add a characteristic to this service"""
        self.characteristics.append(char)

    def __repr__(self) -> str:
        char_count = len(self.characteristics)
        return f"{self.name} ({self.uuid}): {char_count} characteristic(s)"


# Define Pocketbot service
POCKETBOT_SERVICE = BleService(
    uuid=PocketbotUUIDs.SERVICE_UUID,
    name="Pocketbot Command Service",
)

# Command Characteristic: Pi sends commands to phone
COMMAND_CHAR = BleCharacteristic(
    uuid=PocketbotUUIDs.COMMAND_UUID,
    name="Command",
    properties=[CharacteristicProperty.NOTIFY, CharacteristicProperty.INDICATE],
    description="Pi sends commands to phone (requires CCCD for notifications)",
    max_length=512,
)
POCKETBOT_SERVICE.add_characteristic(COMMAND_CHAR)

# Response Characteristic: Phone sends responses to Pi
RESPONSE_CHAR = BleCharacteristic(
    uuid=PocketbotUUIDs.RESPONSE_UUID,
    name="Response",
    properties=[CharacteristicProperty.WRITE, CharacteristicProperty.WRITE_WITHOUT_RESPONSE],
    description="Phone sends responses to Pi commands",
    max_length=512,
)
POCKETBOT_SERVICE.add_characteristic(RESPONSE_CHAR)

# Event Characteristic: Phone sends unsolicited events to Pi
EVENT_CHAR = BleCharacteristic(
    uuid=PocketbotUUIDs.EVENT_UUID,
    name="Event",
    properties=[CharacteristicProperty.NOTIFY, CharacteristicProperty.INDICATE],
    description="Phone sends unsolicited events (battery, call, etc.)",
    max_length=512,
)
POCKETBOT_SERVICE.add_characteristic(EVENT_CHAR)
