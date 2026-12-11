p = "phase5_test.py"
s = open(p).read()

# Find receive_loop function and replace it
import re
start = s.index("        async def receive_loop():")
end = s.index("        async def timeout_loop():")
old_func = s[start:end]

new_func = '''        async def receive_loop():
            while not stop_flag["v"]:
                try:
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
                                    try:
                                        await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                    except Exception:
                                        pass
                                    end_requested["v"] = False
                                    stop_flag["v"] = True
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
                except Exception as e:
                    print("RECV ERROR:", e, flush=True)

'''

s = s.replace(old_func, new_func)
open(p, "w").write(s)
print("done")
