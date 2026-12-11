p = "phase4_test.py"
s = open(p).read()
s = s.replace('voice_name="Charon"', 'voice_name="Kore"')
open(p, "w").write(s)
print("done")
