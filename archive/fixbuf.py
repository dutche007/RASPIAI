p = "phase5_test.py"
s = open(p).read()
s = s.replace(
    "            while not stop_flag[\"v\"]:\n                try:\n                    async for msg in session.receive():",
    "            input_buf = \"\"\n            while not stop_flag[\"v\"]:\n                try:\n                    async for msg in session.receive():")
open(p, "w").write(s)
print("done")
