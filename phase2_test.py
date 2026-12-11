import os, asyncio, subprocess
from dotenv import load_dotenv
load_dotenv("/home/bob/pocketbot-v4/.env")
import google.genai as genai
from google.genai import types

key = os.environ["GEMINI_API_KEY"]
model = os.environ["GEMINI_LIVE_MODEL"]

CHUNK = 3200
chunks_sent = 0
bytes_received = 0

async def main():
    global chunks_sent, bytes_received
    print("STARTING", flush=True)
    client = genai.Client(api_key=key, http_options={"api_version": "v1beta"})
    config = types.LiveConnectConfig(response_modalities=["AUDIO"])
    async with client.aio.live.connect(model=model, config=config) as session:
        print("CONNECTED", flush=True)
        proc = subprocess.Popen(["arecord","-D","plughw:0,0","-f","S16_LE","-r","16000","-c","1","-t","raw","-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        audio_buf = bytearray()
        async def capture_loop():
            global chunks_sent
            while True:
                data = await asyncio.get_event_loop().run_in_executor(None, proc.stdout.read, CHUNK)
                if not data:
                    print("CAPTURE EOF", flush=True)
                    break
                chunks_sent += 1
                if chunks_sent % 10 == 0:
                    print(f"sent {chunks_sent} chunks", flush=True)
                await session.send_realtime_input(audio=types.Blob(data=data, mime_type="audio/pcm;rate=16000"))
        async def receive_loop():
            global bytes_received
            async for msg in session.receive():
                sc = msg.server_content
                if sc:
                    if sc.model_turn:
                        for part in sc.model_turn.parts:
                            if part.inline_data and part.inline_data.data:
                                audio_buf.extend(part.inline_data.data)
                                bytes_received += len(part.inline_data.data)
                    if sc.input_transcription:
                        print("INPUT TX:", sc.input_transcription.text, flush=True)
                    if sc.output_transcription:
                        print("OUTPUT TX:", sc.output_transcription.text, flush=True)
                    if sc.turn_complete:
                        print(f"TURN COMPLETE, audio_bytes={len(audio_buf)} total_received={bytes_received}", flush=True)
                        if audio_buf:
                            p = subprocess.Popen(["aplay","-D","plughw:0,0","-f","S16_LE","-r","24000","-c","1","-t","raw","-"], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
                            p.stdin.write(bytes(audio_buf)); p.stdin.close(); p.wait()
                            audio_buf.clear()
        await asyncio.gather(capture_loop(), receive_loop())

asyncio.run(main())