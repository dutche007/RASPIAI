p = "phase5_test.py"
s = open(p).read()

# 1. Add input accumulator in receive_loop
s = s.replace(
    "            while not stop_flag[\"v\"]:\n                async for msg in session.receive():",
    "            input_buf = \"\"\n            while not stop_flag[\"v\"]:\n                async for msg in session.receive():")

# 2. Accumulate input text
s = s.replace(
    '                            print("INPUT:", txt, flush=True)\n                            low = txt.lower()',
    '                            print("INPUT:", txt, flush=True)\n                            input_buf += " " + txt\n                            low = txt.lower()')

# 3. Move remember/forget check to turn_complete, using accumulated input
# Remove the inline remember/forget from input transcription handler
old_inline = '''                            if low.startswith("remember "):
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
                                        break'''
new_inline = '''                            pass  # remember/forget handled at turn_complete'''
assert old_inline in s
s = s.replace(old_inline, new_inline)

# 4. At turn_complete, check accumulated input for remember/forget, and handle goodbye
old_tc = '''                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if end_requested["v"]:
                                try:
                                    await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                except Exception:
                                    pass
                                end_requested["v"] = False
                                stop_flag["v"] = True
                                continue'''
new_tc = '''                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            # Check accumulated input for remember/forget
                            full_input = input_buf.strip().lower()
                            input_buf = ""
                            if full_input.startswith("remember "):
                                fact = full_input[9:].strip()
                                try:
                                    f = memory.remember(fact, confirmed=True)
                                    memory.set_model_sharing(f.id, allowed=True, confirmed=True)
                                    print("SAVED FACT:", fact, flush=True)
                                except Exception as e:
                                    print("MEMORY ERROR:", e, flush=True)
                            elif full_input.startswith("forget "):
                                fact = full_input[7:].strip()
                                facts = memory.list_facts()
                                for f in facts:
                                    if f.text.lower() == fact.lower():
                                        memory.forget(f.id, confirmed=True)
                                        print("FORGOT:", fact, flush=True)
                                        break
                            if goodbye_pending["v"]:
                                goodbye_pending["v"] = False
                                stop_flag["v"] = True
                                continue
                            if end_requested["v"]:
                                end_requested["v"] = False
                                goodbye_pending["v"] = True
                                try:
                                    await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                except Exception:
                                    pass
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
                            print("LISTENING (10s timeout)", flush=True)'''
assert old_tc in s
s = s.replace(old_tc, new_tc)

# 5. Add goodbye_pending flag init
s = s.replace(
    '        end_requested = {"v": False}',
    '        end_requested = {"v": False}\n        goodbye_pending = {"v": False}')

# 6. In timeout_loop, when button pressed, don't send goodbye (receive_loop handles it)
# Just set end_requested
open(p, "w").write(s)
print("done")
