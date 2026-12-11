p = "phase5_test.py"
s = open(p).read()
# Add ending flag init
s = s.replace(
    '        end_requested = {"v": False}',
    '        end_requested = {"v": False}\n        ending = {"v": False}')
# In timeout_loop, set ending flag when sending goodbye
s = s.replace(
    '''                    print("Sending goodbye...", flush=True)
                    try:
                        await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                    except Exception:
                        pass
                    end_requested["v"] = False
                    continue''',
    '''                    print("Sending goodbye...", flush=True)
                    ending["v"] = True
                    try:
                        await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say goodbye briefly.")])], turn_complete=True)
                    except Exception:
                        pass
                    end_requested["v"] = False
                    continue''')
# In receive_loop turn_complete, check ending flag
s = s.replace(
    '''                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if end_requested["v"]:''',
    '''                        if sc.turn_complete:
                            print("TURN COMPLETE", flush=True)
                            if ending["v"]:
                                ending["v"] = False
                                stop_flag["v"] = True
                                continue
                            if end_requested["v"]:''')
open(p, "w").write(s)
print("done")
