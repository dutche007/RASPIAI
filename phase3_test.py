import os, asyncio, subprocess, time, struct
from dotenv import load_dotenv
load_dotenv("/home/bob/pocketbot-v4/.env")
import google.genai as genai
from google.genai import types

key = os.environ["GEMINI_API_KEY"]
model = os.environ["GEMINI_LIVE_MODEL"]

CHUNK = 1280
FOLLOWUP = 10.0

def rms(data):
    vals = struct.unpack("<%dh" % (len(data)//2), data)
    return (sum(v*v for v in vals)/len(vals))**0.5

def start_capture():
    return subprocess.Popen(["arecord","-D","plughw:0,0","-f","S16_LE","-r","16000","-c","1","-t","raw","-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

async def main():
    print("STARTING", flush=True)
    client = genai.Client(api_key=key, http_options={"api_version": "v1beta"})
    voice_cfg = types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")))
    vad = types.AutomaticActivityDetection(start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH, silence_duration_ms=1200)
    rti = types.RealtimeInputConfig(automatic_activity_detection=vad)
    config = types.LiveConnectConfig(response_modalities=["AUDIO"], speech_config=voice_cfg, realtime_input_config=rti, input_audio_transcription=types.AudioTranscriptionConfig(), output_audio_transcription=types.AudioTranscriptionConfig())
    async with client.aio.live.connect(model=model, config=config) as session:
        print("CONNECTED (voice=Charon, high VAD)", flush=True)
        proc = {"p": start_capture()}
        last_activity = {"t": time.monotonic()}
        stop_flag = {"v": False}
        chunks_sent = {"n": 0}
        player = {"p": None}
        speaking = {"v": False}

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
                chunks_sent["n"] += 1
                if chunks_sent["n"] % 10 == 0:
                    print(f"sent {chunks_sent['n']} chunks rms={r:.0f}", flush=True)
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
                                    player["p"].stdin.write(part.inline_data.data)
                                    player["p"].stdin.flush()
                        if sc.input_transcription and sc.input_transcription.text:
                            print("INPUT:", sc.input_transcription.text, flush=True)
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
                            proc["p"] = start_capture()
                            for _ in range(5):
                                try:
                                    proc["p"].stdout.read(CHUNK)
                                except Exception:
                                    pass
                            speaking["v"] = False
                            last_activity["t"] = time.monotonic()
                            print("LISTENING (10s timeout)", flush=True)

        async def timeout_loop():
            while not stop_flag["v"]:
                await asyncio.sleep(1)
                if speaking["v"]:
                    last_activity["t"] = time.monotonic()
                    continue
                if time.monotonic() - last_activity["t"] >= FOLLOWUP:
                    print("10s inactivity -> STANDBY", flush=True)
                    stop_flag["v"] = True
                    break

        await asyncio.gather(capture_loop(), receive_loop(), timeout_loop())
        if proc["p"] is not None:
            proc["p"].terminate()
        print("ENDED", flush=True)

asyncio.run(main())