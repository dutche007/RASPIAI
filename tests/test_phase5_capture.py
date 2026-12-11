import ast
import asyncio
import contextlib
import io
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from pocketbot.volume import adjust_volume, volume_request


def server_content(*, text=None, complete=False):
    return SimpleNamespace(
        model_turn=None,
        input_transcription=SimpleNamespace(text=text) if text else None,
        output_transcription=None,
        generation_complete=False,
        turn_complete=complete,
    )


class CaptureTests(unittest.IsolatedAsyncioTestCase):
    async def run_scenario(self, *, cancel=False, volume_args=None):
        source = (Path(__file__).resolve().parents[1] / "phase5_test.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        function = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef)
                        and node.name == "run_conversation")
        module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))

        ready = asyncio.Event()

        class Session:
            send_client_content = AsyncMock()
            send_realtime_input = AsyncMock()
            send_tool_response = AsyncMock()

            async def receive(self):
                def message(content=None, tool_call=None):
                    return SimpleNamespace(server_content=content, tool_call=tool_call)

                yield message(server_content(complete=True))
                text = "Volume up." if volume_args is None else "Set volume to a percentage."
                yield message(server_content(text=text))
                call = SimpleNamespace(name="set_volume", args=volume_args or {"direction": "up"}, id="1")
                yield message(tool_call=SimpleNamespace(function_calls=[call]))
                yield message(server_content(complete=True))
                ready.set()
                if cancel:
                    await asyncio.Event().wait()
                await asyncio.sleep(0.05)
                raise RuntimeError("test session finished")

        session = Session()

        class Connection:
            async def __aenter__(self):
                return session

            async def __aexit__(self, *args):
                return False

        genai = MagicMock()
        genai.Client.return_value.aio.live.connect.return_value = Connection()
        memory = MagicMock()
        memory.auto_remember.return_value = []

        recorders = []

        def make_recorder():
            recorder = SimpleNamespace(
                stdout=SimpleNamespace(read=lambda size: b"\0" * size),
                poll=lambda: None,
                terminate=MagicMock(),
                wait=MagicMock(),
            )
            recorders.append(recorder)
            return recorder

        start_capture = MagicMock(side_effect=make_recorder)
        namespace = {
            "asyncio": asyncio,
            "time": time,
            "types": MagicMock(),
            "genai": genai,
            "memory": memory,
            "build_system_instruction": lambda *args: "",
            "show_state": lambda state: None,
            "key": "test",
            "model": "test",
            "start_capture": start_capture,
            "button": SimpleNamespace(is_pressed=True),
            "CHUNK": 1280,
            "FOLLOWUP": 10.0,
            "gain": {"v": 0.6},
            "adjust_volume": adjust_volume,
            "volume_request": volume_request,
            "rms": lambda data: 0,
        }
        exec(compile(module, "phase5_test.py", "exec"), namespace)
        with contextlib.redirect_stdout(io.StringIO()):
            task = asyncio.create_task(namespace["run_conversation"]())
            await asyncio.wait_for(ready.wait(), timeout=2)
            if cancel:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            else:
                await asyncio.wait_for(task, timeout=2)
        return start_capture, namespace, session, recorders

    async def test_tool_turn_reuses_active_microphone(self):
        start_capture, namespace, session, _ = await self.run_scenario()
        self.assertEqual(start_capture.call_count, 1)
        self.assertEqual(namespace["gain"]["v"], 0.8)
        session.send_tool_response.assert_awaited_once()

    async def test_cancellation_stops_microphone(self):
        _, _, _, recorders = await self.run_scenario(cancel=True)
        self.assertEqual(len(recorders), 1)
        recorders[0].terminate.assert_called_once()
        recorders[0].wait.assert_called_once()

    async def test_percentage_tool_updates_gain_without_restarting_microphone(self):
        start_capture, namespace, session, _ = await self.run_scenario(
            volume_args={"volume_percent": 55}
        )
        self.assertEqual(start_capture.call_count, 1)
        self.assertEqual(namespace["gain"]["v"], 0.55)
        response = namespace["types"].FunctionResponse.call_args.kwargs["response"]
        self.assertEqual(response, {"volume_percent": 55})

    async def test_invalid_percentage_reports_error_without_changing_gain(self):
        _, namespace, session, _ = await self.run_scenario(volume_args={"volume_percent": 101})
        self.assertEqual(namespace["gain"]["v"], 0.6)
        response = namespace["types"].FunctionResponse.call_args.kwargs["response"]
        self.assertIn("between 10 and 100", response["error"])


if __name__ == "__main__":
    unittest.main()
