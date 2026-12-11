p = "phase5_test.py"
s = open(p).read()
s = s.replace("                except Exception:\n                    pass", "                except Exception as e:\n                    print(\"RECV ERROR:\", e, flush=True)")
open(p, "w").write(s)
print("done")
