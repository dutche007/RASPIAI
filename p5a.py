import os, asyncio, subprocess, time, struct
from dotenv import load_dotenv
load_dotenv("/home/bob/pocketbot-v4/.env")
import google.genai as genai
from google.genai import types
from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306
from PIL import Image, ImageDraw, ImageFont
from gpiozero import Button
from pocketbot.memory import MemoryStore
from pocketbot.persona import build_system_instruction

key = os.environ["GEMINI_API_KEY"]
model = os.environ["GEMINI_LIVE_MODEL"]
CHUNK = 1280
FOLLOWUP = 10.0
GAIN = 0.6
MEMORY_FILE = "/home/bob/pocketbot-v4/data/memory.json"

def rms(data):
    vals = struct.unpack("<%dh" % (len(data)//2), data)
    return (sum(v*v for v in vals)/len(vals))**0.5

def gain_reduce(data, factor=GAIN):
    vals = struct.unpack("<%dh" % (len(data)//2), data)
    return struct.pack("<%dh" % len(vals), *[int(v*factor) for v in vals])

def start_capture():
    return subprocess.Popen(["arecord","-D","plughw:0,0","-f","S16_LE","-r","16000","-c","1","-t","raw","-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

serial = i2c(port=1, address=0x3C)
oled = ssd1306(serial, width=128, height=64)
font = ImageFont.load_default()

def show_state(state):
    img = Image.new("1", (128, 64))
    draw = ImageDraw.Draw(img)
    draw.text((0, 0), "Pocketbot v4", font=font, fill=255)
    draw.text((0, 16), state, font=font, fill=255)
    oled.display(img)

button = Button(17, pull_up=True)
memory = MemoryStore(MEMORY_FILE)

async def run_conversation():
    print("CONVERSATION START", flush=True)
    show_state("CONNECTING")
    system_text = build_system_instruction("conversation", memory, include_memory=True)
    system_instruction = types.Content(parts=[types.Part(text=system_text)])
    client = genai.Client(api_key=key, http_options={"api_version": "v1beta"})
    voice_cfg = types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")))
    vad = types.AutomaticActivityDetection(start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH, silence_duration_ms=1200)
    rti = types.RealtimeInputConfig(automatic_activity_detection=vad)
    config = types.LiveConnectConfig(response_modalities=["AUDIO"], speech_config=voice_cfg, realtime_input_config=rti, system_instruction=system_instruction, input_audio_transcription=types.AudioTranscriptionConfig(), output_audio_transcription=types.AudioTranscriptionConfig())
    async with client.aio.live.connect(model=model, config=config) as session:
        print("CONNECTED", flush=True)
        show_state("WELCOME")
        await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Greet the user warmly in one short sentence.")])], turn_complete=True)
        proc = {"p": start_capture()}
        last_activity = {"t": time.monotonic()}
        stop_flag = {"v": False}
        player = {"p": None}
        speaking = {"v": False}
        end_requested = {"v": False}

        async def capture_loop():
            while not stop_flag["v"]:
                p = proc["p"]
                if p is None or p.poll() is not None:
                    await asyncio.sleep(0.1)
                    continue
                data = await asyncio.get_event_loop().run_in_executor(None, p.stdout.read, CHUNK)
                if not data:
                    await asyncio.sleep(0.1)
                    continue
                if speaking["v"]:
                    continue
                r = rms(data)
                if r > 50:
                    last_activity["t"] = time.monotonic()
                await session.send_realtime_input(audio=types.Blob(data=data, mime_type="audio/pcm;rate=16000"))

        async def receive_loop():
            while not stop_flag["v"]:
                async for msg in session.receive():
                    if stop_flag["v"]:
                        break
                    sc = msg.server_content
                    if sc:
                        if sc.model_turn:
                            for part in sc.model_turn.parts:
                                if part.inline_data and part.inline_data.data:
                                    speaking["v"] = True
                                    if proc["p"] is not None:
                                        proc["p"].terminate()
                                        proc["p"].wait()
                                        proc["p"] = None
                                    if player["p"] is None:
                                        player["p"] = subprocess.Popen(["aplay","-D","plughw:0,0","-f","S16_LE","-r","24000","-c","1","-t","raw","-"], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
                                    player["p"].stdin.write(gain_reduce(part.inline_data.data))
                                    player["p"].stdin.flush()
                        if sc.input_transcription and sc.input_transcription.text:
                            txt = sc.input_transcription.text.strip()
                            print("INPUT:", txt, flush=True)
                            low = txt.lower()
                            if low.startswith("remember "):
                                fact = txt[9:]
                                try:
                                    f = memory.remember(fact, confirmed=True)
                                    memory.set_model_sharing(f.id, allowed=True, confirmed=True)
                                    print("SAVED FACT:", fact, flush=True)
                                except Exception as e:
                                    print("MEMORY ERROR:", e, flush=True)
                            elif low.startswith("forget "):
                                fact = txt[7:]
                                facts = memory.list_facts()
                                for f in facts:
                                    if f.text.lower() == fact.lower():
                                        memory.forget(f.id, confirmed=True)
                                        print("FORGOT:", fact, flush=True)
                                        break
                            last_activity["t"] = time.monotonic()
                        if sc.output_transcription and sc.output_transcription.text:
                            print("OUTPUT:", sc.output_transcription.text, flush=True)
                        generation_done = getattr(sc, "generation_complete", False)
                        if generation_done or sc.turn_complete:
                            if player["p"] is not None:
                                player["p"].stdin.close()
                                await asyncio.get_event_loop().run_in_executor(None, player["p"].wait)
                                player["p"] = None
                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if end_requested["v"]:
                                await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                end_requested["v"] = False
                                continue
                            proc["p"] = start_capture()
                            for _ in range(5):
                                try:
                                    proc["p"].stdout.read(CHUNK)
                                except Exception:
                                    pass
                            speaking["v"] = False
                            last_activity["t"] = time.monotonic()
                            show_state("LISTENING")
                            print("LISTENING (10s timeout)", flush=True)