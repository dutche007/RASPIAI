p = "phase5_test.py"
s = open(p).read()
old = """            # Wait for release
            while not button.is_pressed:
                await asyncio.sleep(0.05)
            print("Button released", flush=True)
            await asyncio.sleep(0.5)"""
new = """            # Wait for button release
            await asyncio.sleep(2.0)"""
assert old in s, "pattern not found"
s = s.replace(old, new)
open(p, "w").write(s)
print("done")
