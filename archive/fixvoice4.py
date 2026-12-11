p = "phase5_test.py"
s = open(p).read()
s = s.replace('voice_name="Puck"', 'voice_name="Charon"')
open(p, "w").write(s)
print("done")
