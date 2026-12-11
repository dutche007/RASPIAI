p = "phase5_test.py"
s = open(p).read()
old = '''        async def timeout_loop():
            while not stop_flag["v"]:
                await asyncio.sleep(1)
                if speaking["v"]:
                    last_activity["t"] = time.monotonic()
                    continue
                if time.monotonic() - last_activity["t"] >= FOLLOWUP:
                    print("10s inactivity -> STANDBY", flush=True)
                    show_state("STANDBY")
                    stop_flag["v"] = True
                    break'''
new = '''        async def timeout_loop():
            while not stop_flag["v"]:
                await asyncio.sleep(1)
                if speaking["v"]:
                    last_activity["t"] = time.monotonic()
                    continue
                if end_requested["v"]:
                    print("Sending goodbye...", flush=True)
                    try:
                        await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                    except Exception:
                        pass
                    end_requested["v"] = False
                    continue
                if time.monotonic() - last_activity["t"] >= FOLLOWUP:
                    print("10s inactivity -> STANDBY", flush=True)
                    show_state("STANDBY")
                    stop_flag["v"] = True
                    break'''
assert old in s
s = s.replace(old, new)
open(p, "w").write(s)
print("done")
