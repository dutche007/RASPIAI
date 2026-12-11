p = "phase5_test.py"
s = open(p).read()

# Replace the timeout_loop button handling to set stop_flag immediately
old_timeout = '''                if time.monotonic() - last_activity["t"] >= FOLLOWUP:
                    print("10s inactivity -> STANDBY", flush=True)
                    show_state("STANDBY")
                    stop_flag["v"] = True
                    break'''
new_timeout = '''                if time.monotonic() - last_activity["t"] >= FOLLOWUP:
                    print("10s inactivity -> STANDBY", flush=True)
                    show_state("STANDBY")
                    stop_flag["v"] = True
                    break'''
# No change needed here

# Replace button_monitor to set stop_flag directly on press
old_bm = '''                else:
                    if hold_start is not None and time.monotonic() - hold_start < 2.0:
                        print("Button pressed - ending conversation", flush=True)
                        end_requested["v"] = True
                    hold_start = None'''
new_bm = '''                else:
                    if hold_start is not None and time.monotonic() - hold_start < 2.0:
                        print("Button pressed - ending conversation", flush=True)
                        end_requested["v"] = True
                        stop_flag["v"] = True
                    hold_start = None'''
assert old_bm in s
s = s.replace(old_bm, new_bm)

# Add a bye send before stopping in receive_loop: check end_requested at top of loop
old_recv = '''        async def receive_loop():
            while not stop_flag["v"]:
                async for msg in session.receive():'''
new_recv = '''        async def receive_loop():
            while not stop_flag["v"]:
                try:
                    async for msg in session.receive():
                        if stop_flag["v"]:
                            break'''
assert old_recv in s
s = s.replace(old_recv, new_recv)

# Close the try/async for properly - need to add except
old_end = '''                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if end_requested["v"]:
                                await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                end_requested["v"] = False
                                continue'''
new_end = '''                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if end_requested["v"]:
                                try:
                                    await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                except Exception:
                                    pass
                                end_requested["v"] = False
                                stop_flag["v"] = True
                                continue'''
assert old_end in s
s = s.replace(old_end, new_end)

open(p, "w").write(s)
print("done")
