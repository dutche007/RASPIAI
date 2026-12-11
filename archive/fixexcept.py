p = "phase5_test.py"
s = open(p).read()
old = '''                            print("LISTENING (10s timeout)", flush=True)

        async def timeout_loop():'''
new = '''                            print("LISTENING (10s timeout)", flush=True)
                except Exception:
                    pass

        async def timeout_loop():'''
assert old in s, "pattern not found"
s = s.replace(old, new)
open(p, "w").write(s)
print("done")
