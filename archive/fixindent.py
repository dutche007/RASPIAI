p = "phase4_test.py"
s = open(p).read()
s = s.replace("        config = types.LiveConnectConfig", "    config = types.LiveConnectConfig")
open(p, "w").write(s)
print("done")
