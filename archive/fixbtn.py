p = "phase5_test.py"
s = open(p).read()
s = s.replace("            await asyncio.sleep(1)\n        await asyncio.sleep(0.1)", "            # Wait for button release\n            while not button.is_pressed is False:\n                await asyncio.sleep(0.1)\n            await asyncio.sleep(0.5)\n        await asyncio.sleep(0.1)")
open(p, "w").write(s)
print("done")
