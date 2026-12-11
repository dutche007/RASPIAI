p = "/home/bob/pocketbot-v4/tools/internet.py"
lines = open(p).read().splitlines()
while lines and lines[-1].strip() in ("PYEOF", "echo done", ""):
    lines.pop()
open(p, "w").write("\n".join(lines) + "\n")
print("ok")
