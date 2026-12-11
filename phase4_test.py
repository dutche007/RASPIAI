"""Pocketbot v4 Phase 4 voice/button test.

Hardware behavior: inverted GPIO17 button, short press starts/ends a
conversation, five-second hold requests shutdown. Hardware behavior has not
been tested from this development workspace.
"""

import asyncio
import math
import os
import struct
import subprocess
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from gpiozero import Button
from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306
from PIL import Image, ImageDraw, ImageFont


PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(Path("/home/bob/pocketbot-v4/.env"))

API_KEY = os.environ["GEMINI_API_KEY"]
MODEL = os.environ.get(
    "GEMINI_LIVE_MODEL", "gemini-2.5-flash-native-audio-preview-12-2025"
)
FOLLOWUP_SECONDS = 10.0
INPUT_CHUNK_BYTES = 1280  # 40 ms, mono PCM16 at 16 kHz
OUTPUT_RATE = 24000
SHUTDOWN_HOLD_SECONDS = 5.0
CONTROL_SPEECH_TIMEOUT_SECONDS = 3.0

button = Button(17, pull_up=True)  # Existing inverted-polarity wiring
display = ssd1306(i2c(port=1, address=0x3C), width=128, height=64)
font = ImageFont.load_default()


def show_state(state: str) -> None:
    image = Image.new("1", (128, 64))
    draw = ImageDraw.Draw(image)
    draw.text((0, 0), "Pocketbot v4", font=font, fill=255)
    draw.text((0, 16), state, font=font, fill=255)
    display.display(image)


def rms(data: bytes) -> float:
    samples = struct.unpack("<%dh" % (len(data) // 2), data)
    if not samples:
        return 0.0
    return math.sqrt(sum(sample * sample for sample in samples) / len(samples))


def start_capture() -> subprocess.Popen:
    return subprocess.Popen(
        ["arecord", "-D", "plughw:0,0", "-f", "S16_LE", "-r", "16000",
         "-c", "1", "-t", "raw", "-"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )


def stop_process(process) -> None:
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def play_pcm(audio: bytes) -> None:
    if not audio:
        return
    subprocess.run(
        ["aplay", "-D", "plughw:0,0", "-f", "S16_LE", "-r",
         str(OUTPUT_RATE), "-c", "1", "-t", "raw", "-"],
        input=audio,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )


def live_config() -> types.LiveConnectConfig:
    return types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")
            )
        ),
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH,
                silence_duration_ms=1200,
            )
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
    )


async def speak_once(instruction: str, timeout: float) -> None:
    """Ask Live for one short spoken message; timeout never blocks shutdown."""
    async def request_and_play() -> None:
        client = genai.Client(api_key=API_KEY, http_options={"api_version": "v1beta"})
        audio = bytearray()
        async with client.aio.live.connect(model=MODEL, config=live_config()) as session:
            await session.send_client_content(
                turns=[types.Content(role="user", parts=[types.Part(text=instruction)])],
                turn_complete=True,
            )
            # SDK receive() ends after each completed turn; this is a one-turn request.
            async for message in session.receive():
                content = message.server_content
                if content and content.model_turn:
                    for part in content.model_turn.parts:
                        if part.inline_data and part.inline_data.data:
                            audio.extend(part.inline_data.data)
                if content and content.turn_complete:
                    break
        await asyncio.get_running_loop().run_in_executor(None, play_pcm, bytes(audio))

    try:
        await asyncio.wait_for(request_and_play(), timeout=timeout)
    except Exception as exc:
        print(f"Spoken notice unavailable ({type(exc).__name__}); continuing", flush=True)


async def run_conversation() -> None:
    print("CONVERSATION START", flush=True)
    show_state("WELCOME")
    await speak_once("Greet the user warmly in one short sentence.", timeout=12.0)

    client = genai.Client(api_key=API_KEY, http_options={"api_version": "v1beta"})
    async with client.aio.live.connect(model=MODEL, config=live_config()) as session:
        stop = asyncio.Event()
        speaking = asyncio.Event()
        last_activity = time.monotonic()
        capture = {"process": start_capture()}
        response_audio = bytearray()

        async def capture_loop() -> None:
            nonlocal last_activity
            loop = asyncio.get_running_loop()
            while not stop.is_set():
                process = capture["process"]
                if process is None or process.poll() is not None:
                    await asyncio.sleep(0.05)
                    continue
                data = await loop.run_in_executor(
                    None, process.stdout.read, INPUT_CHUNK_BYTES
                )
                if not data or speaking.is_set():
                    continue
                # Count only after the SDK send succeeds.
                await session.send_realtime_input(
                    audio=types.Blob(data=data, mime_type="audio/pcm;rate=16000")
                )
                if rms(data) > 50:
                    last_activity = time.monotonic()

        async def receive_loop() -> None:
            nonlocal last_activity
            loop = asyncio.get_running_loop()
            while not stop.is_set():
                async for message in session.receive():
                    if stop.is_set():
                        return
                    content = message.server_content
                    if not content:
                        continue
                    if content.input_transcription and content.input_transcription.text:
                        print("INPUT:", content.input_transcription.text, flush=True)
                        last_activity = time.monotonic()
                    if content.output_transcription and content.output_transcription.text:
                        print("OUTPUT:", content.output_transcription.text, flush=True)
                    if content.model_turn:
                        for part in content.model_turn.parts:
                            if part.inline_data and part.inline_data.data:
                                speaking.set()
                                if capture["process"] is not None:
                                    stop_process(capture["process"])
                                    capture["process"] = None
                                response_audio.extend(part.inline_data.data)
                    if content.turn_complete:
                        print("TURN COMPLETE", flush=True)
                        if response_audio:
                            await loop.run_in_executor(
                                None, play_pcm, bytes(response_audio)
                            )
                            response_audio.clear()
                        if not stop.is_set():
                            capture["process"] = start_capture()
                            # Drain stale startup audio before reopening the mic.
                            for _ in range(5):
                                await loop.run_in_executor(
                                    None, capture["process"].stdout.read,
                                    INPUT_CHUNK_BYTES,
                                )
                            speaking.clear()
                            last_activity = time.monotonic()
                            show_state("LISTENING")
                            print("LISTENING (10s timeout)", flush=True)
                # Start a fresh SDK iterator for the next Live API turn.

        async def timeout_loop() -> None:
            while not stop.is_set():
                await asyncio.sleep(0.5)
                if time.monotonic() - last_activity >= FOLLOWUP_SECONDS:
                    print("10s inactivity -> STANDBY", flush=True)
                    show_state("STANDBY")
                    stop.set()

        tasks = [
            asyncio.create_task(capture_loop()),
            asyncio.create_task(receive_loop()),
            asyncio.create_task(timeout_loop()),
        ]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            stop.set()
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            stop_process(capture["process"])
    print("CONVERSATION ENDED", flush=True)


async def shutdown_pi() -> None:
    show_state("SHUTTING DOWN")
    await speak_once("Say: Shutting down now.", timeout=CONTROL_SPEECH_TIMEOUT_SECONDS)
    # No sudoers changes are made here. This command must be permitted on the Pi.
    result = subprocess.run(["sudo", "shutdown", "-h", "now"], check=False)
    if result.returncode != 0:
        print("Shutdown command failed; check sudo permissions on the Pi", flush=True)
        show_state("SHUTDOWN FAILED")


async def button_events(queue: asyncio.Queue) -> None:
    press_started = None
    long_hold_sent = False
    while True:
        pressed = not button.is_pressed  # Preserve existing inverted polarity.
        if pressed and press_started is None:
            press_started = time.monotonic()
            long_hold_sent = False
        if pressed and not long_hold_sent and press_started is not None:
            if time.monotonic() - press_started >= SHUTDOWN_HOLD_SECONDS:
                long_hold_sent = True
                await queue.put("shutdown")
        if not pressed and press_started is not None:
            if not long_hold_sent:
                await queue.put("short")
            press_started = None
            long_hold_sent = False
        await asyncio.sleep(0.05)


async def main() -> None:
    show_state("STANDBY")
    print("STANDBY - short press starts; hold 5s to shut down", flush=True)
    events = asyncio.Queue()
    watcher = asyncio.create_task(button_events(events))
    conversation = None
    try:
        while True:
            if conversation is None:
                event = await events.get()
                if event == "short":
                    print("Button pressed - starting conversation", flush=True)
                    show_state("STARTING")
                    conversation = asyncio.create_task(run_conversation())
                elif event == "shutdown":
                    await shutdown_pi()
                    return
                continue

            event_task = asyncio.create_task(events.get())
            done, _ = await asyncio.wait(
                [conversation, event_task], return_when=asyncio.FIRST_COMPLETED
            )
            if conversation in done:
                event_task.cancel()
                await asyncio.gather(event_task, return_exceptions=True)
                await conversation
                conversation = None
                show_state("STANDBY")
                continue

            event = event_task.result()
            if event == "short":
                # Stop the current Live session, then speak a short goodbye.
                conversation.cancel()
                await asyncio.gather(conversation, return_exceptions=True)
                conversation = None
                show_state("GOODBYE")
                await speak_once("Say a brief, friendly goodbye.", timeout=8.0)
                show_state("STANDBY")
                print("STANDBY - short press starts; hold 5s to shut down", flush=True)
            elif event == "shutdown":
                conversation.cancel()
                await asyncio.gather(conversation, return_exceptions=True)
                conversation = None
                await shutdown_pi()
                return
    finally:
        if conversation is not None:
            conversation.cancel()
            await asyncio.gather(conversation, return_exceptions=True)
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(main())
