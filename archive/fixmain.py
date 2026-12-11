p = "phase5_test.py"
s = open(p).read()
old = '''async def main():
    show_state("STANDBY")
    print("STANDBY - press button (GPIO17) to start", flush=True)
    while True:
        pressed = not button.is_pressed
        if pressed:
            print("Button pressed - starting conversation", flush=True)
            show_state("STARTING")
            await run_conversation()
            show_state("STANDBY")
            print("STANDBY - press button to start again", flush=True)
            while not button.is_pressed:
                await asyncio.sleep(0.1)
            await asyncio.sleep(0.5)
        await asyncio.sleep(0.1)'''
new = '''async def main():
    show_state("STANDBY")
    print("STANDBY - press button (GPIO17) to start", flush=True)
    while True:
        pressed = not button.is_pressed
        if pressed:
            print("Button pressed - starting conversation", flush=True)
            show_state("STARTING")
            await run_conversation()
            show_state("STANDBY")
            print("STANDBY - press button to start again", flush=True)
            # Wait for release
            while not button.is_pressed:
                await asyncio.sleep(0.05)
            print("Button released", flush=True)
            await asyncio.sleep(0.5)
        await asyncio.sleep(0.05)'''
assert old in s, "pattern not found"
s = s.replace(old, new)
open(p, "w").write(s)
print("done")
