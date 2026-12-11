import ast
import importlib.util
import sys
import threading
import time
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]


def load_face_module(device):
    modules = {
        name: types.ModuleType(name)
        for name in (
            "luma", "luma.core", "luma.core.interface",
            "luma.core.interface.serial", "luma.oled", "luma.oled.device",
        )
    }
    modules["luma.core.interface.serial"].i2c = MagicMock(return_value="serial")
    modules["luma.oled.device"].ssd1306 = MagicMock(return_value=device)
    spec = importlib.util.spec_from_file_location("test_face_module", ROOT / "tools" / "face.py")
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module


def wait_for(predicate):
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


class FaceIntegrationTests(unittest.TestCase):
    def test_idle_wink_and_roll_are_temporary_visual_gestures(self):
        device = types.SimpleNamespace(display=MagicMock())
        module = load_face_module(device)
        face = module.Face()
        face.stop()
        base = time.monotonic()
        for action, duration in (("wink", module.WINK_DURATION), ("roll", module.EYE_ROLL_DURATION)):
            with self.subTest(action=action):
                face._set_state("idle")
                face.next_look = base + 100
                face.next_blink = time.time() + 100
                face.next_bored_action = base
                face.idle_since = base
                before = dict(face.target)
                mood = face.mood
                with patch.object(module.random, "choices", return_value=[action]):
                    face._update_idle_behaviour(base)
                self.assertEqual(face.idle_action, action)
                with patch.object(module.time, "monotonic", return_value=base + duration / 4):
                    face._idle_life()
                if action == "wink":
                    self.assertIsNotNone(face.wink_side)
                    self.assertGreater(face.wink_amount, 0)
                else:
                    self.assertGreater(face.gesture_ox, 0)
                    self.assertLess(face.gesture_oy, 0)
                self.assertEqual(face.target, before)
                self.assertEqual(face.mood, mood)
                with patch.object(module.time, "monotonic", return_value=base + duration):
                    face._idle_life()
                self.assertIsNone(face.idle_action)
                self.assertEqual((face.wink_amount, face.gesture_ox, face.gesture_oy), (0, 0, 0))

    def test_state_transition_clears_gesture_and_followup_glances(self):
        module = load_face_module(types.SimpleNamespace(display=MagicMock()))
        face = module.Face()
        face.stop()
        face.idle_action = "wink"
        face.wink_side = 1
        face.wink_amount = 1
        face.gesture_ox = 5
        face._set_state("follow_up")
        self.assertIsNone(face.idle_action)
        self.assertIsNone(face.wink_side)
        self.assertEqual((face.wink_amount, face.gesture_ox), (0, 0))
        face.next_blink = time.time() + 100
        face.next_look = time.monotonic() - 1
        with patch.object(module.random, "randint", side_effect=[2, -1]):
            face._idle_life()
        self.assertEqual((face.target["ox"], face.target["oy"]), (2, -1))
        self.assertEqual(face.target["h"], module.EXPR["neutral"]["h"])

    def test_face_updates_during_blocked_display_without_blocking_caller(self):
        entered = threading.Event()
        release = threading.Event()
        frames = []

        def display(image):
            frames.append(image.copy())
            entered.set()
            release.wait(2)

        module = load_face_module(types.SimpleNamespace(display=display))
        face = module.Face()
        try:
            self.assertTrue(entered.wait(2))
            submitted = threading.Event()

            def update():
                face.set_state("speaking")
                face.set_audio_level(1.0)
                submitted.set()

            sender = threading.Thread(target=update)
            sender.start()
            self.assertTrue(submitted.wait(0.5), "state update blocked on OLED I/O")
            sender.join()
            release.set()
            self.assertTrue(wait_for(lambda: face.state == "speaking" and face.level > 0))
            self.assertTrue(wait_for(lambda: len(frames) >= 2))
            self.assertNotEqual(frames[0].tobytes(), frames[1].tobytes())
            face.set_state("thinking")
            self.assertTrue(wait_for(lambda: face.state == "thinking"))
            self.assertFalse(face.speaking)
            self.assertEqual(face.level, 0)
        finally:
            release.set()
            face.stop()

    def test_application_state_mapping_and_audio_levels(self):
        tree = ast.parse((ROOT / "phase5_test.py").read_text(encoding="utf-8"))
        names = {"show_state", "show_audio_level", "rms"}
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                     and node.name in names]
        namespace = {"face": MagicMock(), "face_error": False}
        import struct
        namespace["struct"] = struct
        exec(compile(ast.fix_missing_locations(ast.Module(body=functions, type_ignores=[])),
                     "phase5_test.py", "exec"), namespace)
        for state, expected in (
            ("STANDBY", "idle"), ("LISTENING", "listening"),
            ("THINKING", "thinking"), ("TOOL_EXECUTION", "thinking"),
            ("RESPONDING", "speaking"), ("WAITING_FOR_FOLLOWUP", "follow_up"),
            ("ERROR", "error"),
        ):
            namespace["show_state"](state)
            namespace["face"].set_state.assert_called_with(expected)
        namespace["show_state"]("STANDBY")
        namespace["face"].set_state.assert_called_with("error")
        namespace["show_state"]("STARTING")
        namespace["show_state"]("STANDBY")
        namespace["face"].set_state.assert_called_with("idle")
        namespace["show_audio_level"](struct.pack("<2h", 2500, -2500))
        namespace["face"].set_audio_level.assert_called_once_with(0.5)


if __name__ == "__main__":
    unittest.main()
