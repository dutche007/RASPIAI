p = "phase5_test.py"
s = open(p).read()

# 1. Add input_buf accumulator
s = s.replace(
    "            while not stop_flag[\"v\"]:\n                async for msg in session.receive():",
    "            input_buf = \"\"\n            while not stop_flag[\"v\"]:\n                async for msg in session.receive():")

# 2. Accumulate input text
s = s.replace(
    '                            print("INPUT:", txt, flush=True)\n                            low = txt.lower()',
    '                            print("INPUT:", txt, flush=True)\n                            input_buf += " " + txt\n                            low = txt.lower()')

# 3. Remove inline remember/forget (replace the if/elif block)
old_block = '''                                if low.startswith("remember "):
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
new_block = '''                                pass  # remember/forget handled at turn_complete'''
assert old_block in s, "block not found"
s = s.replace(old_block, new_block)

# 4. Add goodbye_pending flag
s = s.replace(
    '        end_requested = {"v": False}',
    '        end_requested = {"v": False}\n        goodbye_pending = {"v": False}')

# 5. Replace turn_complete handling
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

# 6. Update timeout_loop to handle end_requested
old_tl = '''                if end_requested["v"]:
                    print("Sending goodbye...", flush=True)
                    try:
                        await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                    except Exception:
                        pass
                    end_requested["v"] = False
                    continue'''
# This pattern doesn't exist in current code, skip
open(p, "w").write(s)
print("done")
