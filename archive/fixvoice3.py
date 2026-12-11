p = "phase4_test.py"
s = open(p).read()
s = s.replace('voice_name="Kore"', 'voice_name="Puck"')
open(p, "w").write(s)
print("done")
