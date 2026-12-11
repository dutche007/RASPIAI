"""Software volume control for 16-bit PCM playback."""

import struct
from typing import Optional


def adjust_volume(level: float, direction: str) -> float:
    if direction not in ("up", "down"):
        raise ValueError("Volume direction must be 'up' or 'down'.")
    change = 0.2 if direction == "up" else -0.2
    return max(0.1, min(1.0, round(level + change, 2)))


def volume_request(level: float, direction: Optional[str] = None, volume_percent: Optional[int] = None) -> float:
    if (direction is None) == (volume_percent is None):
        raise ValueError("Provide either a direction or a volume percentage.")
    if direction is not None:
        return adjust_volume(level, direction)
    if isinstance(volume_percent, bool) or not isinstance(volume_percent, int) or not 10 <= volume_percent <= 100:
        raise ValueError("Volume percentage must be a whole number between 10 and 100.")
    return volume_percent / 100


def apply_gain(data: bytes, level: float) -> bytes:
    if not 0.0 <= level <= 1.0:
        raise ValueError("Software gain must be between 0 and 1.")
    if len(data) % 2:
        raise ValueError("16-bit PCM audio must have an even number of bytes.")
    values = struct.unpack("<%dh" % (len(data) // 2), data)
    return struct.pack("<%dh" % len(values), *(int(value * level) for value in values))
