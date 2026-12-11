p = "phase4_test.py"
s = open(p).read()
s = s.replace('voice_name="algiaeba"', 'voice_name="algieba"')
open(p, "w").write(s)
print("done")
