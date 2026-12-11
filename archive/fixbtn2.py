p = "phase5_test.py"
s = open(p).read()
s = s.replace("            while not button.is_pressed is False:", "            while not button.is_pressed:")
open(p, "w").write(s)
print("done")
