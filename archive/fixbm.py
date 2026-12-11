p = "phase5_test.py"
s = open(p).read()

# 1. Button monitor: short press sets end_requested, not stop_flag
old_bm = """                else:
                    if hold_start is not None and time.monotonic() - hold_start < 2.0:
                        print("Button pressed - ending conversation", flush=True)
                        end_requested["v"] = True
                        stop_flag["v"] = True
                    hold_start = None"""
new_bm = """                else:
                    if hold_start is not None and time.monotonic() - hold_start < 2.0:
                        print("Button pressed - ending conversation", flush=True)
                        end_requested["v"] = True
                    hold_start = None"""
assert old_bm in s
s = s.replace(old_bm, new_bm)

# 2. Hold time: 2.0 -> 5.0
s = s.replace("time.monotonic() - hold_start >= 2.0", "time.monotonic() - hold_start >= 5.0")

# 3. receive_loop: bye on turn_complete when end_requested, then set stop_flag
old_tc = """                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if end_requested["v"]:
                                try:
                                    await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                except Exception:
                                    pass
                                end_requested["v"] = False
                                stop_flag["v"] = True
                                continue"""
new_tc = """                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if end_requested["v"]:
                                try:
                                    await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                                except Exception:
                                    pass
                                end_requested["v"] = False
                                stop_flag["v"] = True
                                continue"""
# already correct, no change

open(p, "w").write(s)
print("done")
