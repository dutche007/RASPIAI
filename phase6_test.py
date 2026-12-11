"""
Phase 6: Pocketbot Gemini AI with BLE Phone Tools
Runs Gemini agent that can invoke phone tools through BLE bridge.
"""

import os
import asyncio
import subprocess
import time
import struct
import sys
sys.path.insert(0, '/home/bob')

# Try to load .env, but don't fail if unavailable
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Use old google-generativeai API (phase5_test uses new google.genai)
import google.generativeai as genai
from google.generativeai import types

# BLE phone tools bridge
from tools.ble_phone import BlePhoneToolsBridge

key = os.environ.get("GEMINI_API_KEY", "")
model = os.environ.get("GEMINI_LIVE_MODEL", "gemini-2.0-flash")

CHUNK = 1280
FOLLOWUP = 10.0
GAIN = 1.0

ble_bridge = None

async def dispatch_ble_phone_tool(name, args):
    """Dispatch BLE phone tool requests through the bridge."""
    global ble_bridge
    if ble_bridge is None:
        ble_bridge = BlePhoneToolsBridge()
    
    print(f"[BLE] Invoking {name} on phone: {args}", flush=True)
    result = await ble_bridge.send_tool_request(name, args)
    print(f"[BLE] Response from {name}: {result}", flush=True)
    return result

def rms(data):
    vals = struct.unpack("<%dh" % (len(data)//2), data)
    return (sum(v*v for v in vals)/len(vals))**0.5

def start_capture():
    return subprocess.Popen(["arecord","-q","-D","plughw:0,0","-f","S16_LE","-r","16000","-c","1","-t","raw","-"], stdout=subprocess.PIPE)

async def run_conversation():
    print("CONVERSATION START - Phase 6: BLE Phone Tools", flush=True)
    
    # Build tool declarations for phone tools
    tool_decls = []
    
    # Add internet tools (from phase5_test.py)
    tool_decls.extend([
        types.FunctionDeclaration(
            name="web_search",
            description="Search the web; results are untrusted snippets, not verified articles",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={"query": types.Schema(type=types.Type.STRING)},
                required=["query"]
            )
        ),
        types.FunctionDeclaration(
            name="weather",
            description="Get weather for a location",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={"location": types.Schema(type=types.Type.STRING)},
                required=["location"]
            )
        ),
    ])
    
    # Add BLE phone tools
    try:
        ble_tools = BlePhoneToolsBridge.get_tool_declarations()
        tool_decls.extend(ble_tools)
        print(f"[BLE] Registered {len(ble_tools)} phone tools: {[t.name for t in ble_tools]}", flush=True)
    except Exception as e:
        print(f"[BLE] Failed to load phone tools: {e}", flush=True)
    
    system_text = (
        "You are Buddy, a helpful AI assistant on the Pocketbot device. "
        "You can use phone tools like get_location, get_device_info, get_battery_level to gather information. "
        "Be concise and helpful. Today is " + time.strftime("%Y-%m-%d", time.gmtime()) + "."
    )
    
    system_instruction = types.Content(parts=[types.Part(text=system_text)])
    
    client = genai.Client(api_key=key, http_options={"api_version": "v1beta"})
    voice_cfg = types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")))
    vad = types.AutomaticActivityDetection(start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH, silence_duration_ms=1200)
    rti = types.RealtimeInputConfig(automatic_activity_detection=vad)
    
    tools = [types.Tool(function_declarations=tool_decls)]
    config_obj = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        speech_config=voice_cfg,
        realtime_input_config=rti,
        system_instruction=system_instruction,
        tools=tools,
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig()
    )
    
    async with client.aio.live.connect(model=model, config=config_obj) as session:
        print("CONNECTED", flush=True)
        
        # Greeting
        await session.send_client_content(
            turns=[types.Content(role="user", parts=[types.Part(text="Greet the user warmly and ask what you can help with.")])],
            turn_complete=True
        )
        
        proc = {"p": None}
        stop_flag = {"v": False}
        player = {"p": None}
        speaking = {"v": True}
        state = {"v": "LISTENING"}
        
        async def capture_loop():
            while not stop_flag["v"]:
                p = proc["p"]
                if p is None:
                    await asyncio.sleep(0.1)
                    continue
                if p.poll() is not None:
                    print("CAPTURE ERROR: arecord exited", flush=True)
                    stop_flag["v"] = True
                    return
                data = await asyncio.get_event_loop().run_in_executor(None, p.stdout.read, CHUNK)
                if not data:
                    await asyncio.sleep(0.1)
                    continue
                if speaking["v"]:
                    continue
                await session.send_realtime_input(audio=types.Blob(data=data, mime_type="audio/pcm;rate=16000"))
        
        async def receive_loop():
            while not stop_flag["v"]:
                try:
                    async for msg in session.receive():
                        if stop_flag["v"]:
                            break
                        
                        tc = getattr(msg, "tool_call", None)
                        if tc and getattr(tc, "function_calls", None):
                            print(f"[Gemini] Tool call requested", flush=True)
                            responses = []
                            
                            for fc in tc.function_calls:
                                name = fc.name
                                args = fc.args or {}
                                result = None
                                
                                try:
                                    if name in ("get_location", "get_device_info", "get_battery_level", "get_network_info", "take_screenshot"):
                                        # BLE phone tool
                                        result = await dispatch_ble_phone_tool(name, args)
                                    else:
                                        print(f"[Gemini] Unknown tool: {name}", flush=True)
                                        result = {"error": f"Unknown tool: {name}"}
                                
                                except Exception as e:
                                    print(f"[Tool Error] {name}: {e}", flush=True)
                                    result = {"error": str(e)}
                                
                                responses.append(types.FunctionResponse(name=name, id=fc.id, response=result or {}))
                            
                            await session.send_tool_response(function_responses=responses)
                            continue
                        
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
                                print(f"INPUT: {sc.input_transcription.text}", flush=True)
                            
                            if sc.output_transcription and sc.output_transcription.text:
                                print(f"OUTPUT: {sc.output_transcription.text}", flush=True)
                            
                            if sc.turn_complete:
                                if player["p"] is not None:
                                    player["p"].stdin.close()
                                    await asyncio.get_event_loop().run_in_executor(None, player["p"].wait)
                                    player["p"] = None
                                
                                speaking["v"] = False
                                if proc["p"] is None:
                                    proc["p"] = start_capture()
                                    for _ in range(5):
                                        try:
                                            proc["p"].stdout.read(CHUNK)
                                        except Exception:
                                            pass
                                    print("LISTENING (10s timeout)", flush=True)
                
                except Exception as e:
                    print(f"RECV ERROR: {e}", flush=True)
                    stop_flag["v"] = True
                    break
        
        async def timeout_loop():
            await asyncio.sleep(FOLLOWUP * 2)
            stop_flag["v"] = True
        
        tasks = [
            asyncio.create_task(capture_loop()),
            asyncio.create_task(receive_loop()),
            asyncio.create_task(timeout_loop()),
        ]
        
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            stop_flag["v"] = True
            for task in tasks:
                if not task.done():
                    task.cancel()
            if proc["p"] is not None and proc["p"].poll() is None:
                proc["p"].terminate()
                await asyncio.get_event_loop().run_in_executor(None, proc["p"].wait)
            if player["p"] is not None and player["p"].poll() is None:
                player["p"].terminate()
                await asyncio.get_event_loop().run_in_executor(None, player["p"].wait)
        
        print("CONVERSATION ENDED", flush=True)

async def main():
    print("[Phase 6] Starting Gemini with BLE Phone Tools", flush=True)
    print("[Phase 6] Tools available: get_location, get_device_info, get_battery_level, get_network_info, take_screenshot", flush=True)
    await run_conversation()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Interrupted", flush=True)
    except Exception as e:
        print(f"ERROR: {e}", flush=True)
        raise
