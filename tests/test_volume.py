import struct
import unittest

from pocketbot.volume import adjust_volume, apply_gain, volume_request


class VolumeTests(unittest.TestCase):
    def test_adjustment_and_limits(self):
        self.assertEqual(adjust_volume(0.6, "up"), 0.8)
        self.assertEqual(adjust_volume(0.6, "down"), 0.4)
        self.assertEqual(adjust_volume(1.0, "up"), 1.0)
        self.assertEqual(adjust_volume(0.1, "down"), 0.1)
        with self.assertRaises(ValueError):
            adjust_volume(0.6, "sideways")

    def test_gain_changes_pcm_amplitude(self):
        audio = struct.pack("<4h", 10000, -10000, 32767, -32768)
        low = struct.unpack("<4h", apply_gain(audio, 0.4))
        high = struct.unpack("<4h", apply_gain(audio, 0.8))
        self.assertEqual(low, (4000, -4000, 13106, -13107))
        self.assertEqual(high, (8000, -8000, 26213, -26214))
        with self.assertRaises(ValueError):
            apply_gain(b"\x00", 0.8)

    def test_percentage_and_subsequent_adjustment(self):
        self.assertEqual(volume_request(0.6, volume_percent=10), 0.1)
        self.assertEqual(volume_request(0.6, volume_percent=100), 1.0)
        level = volume_request(0.6, volume_percent=55)
        self.assertEqual(level, 0.55)
        self.assertEqual(volume_request(level, direction="up"), 0.75)
        self.assertEqual(volume_request(level, direction="down"), 0.35)
        self.assertEqual(struct.unpack("<h", apply_gain(struct.pack("<h", 10000), level))[0], 5500)

    def test_invalid_volume_requests_are_rejected(self):
        for args in ({}, {"direction": "up", "volume_percent": 50},
                     {"volume_percent": 9}, {"volume_percent": 101},
                     {"volume_percent": True}, {"volume_percent": 50.5}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                volume_request(0.6, **args)


if __name__ == "__main__":
    unittest.main()
