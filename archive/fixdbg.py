p = "phase5_test.py"
s = open(p).read()
s = s.replace('voice_name="Puck"', 'voice_name="Charon"')
# Add debug to main loop
s = s.replace(
    "        pressed = not button.is_pressed\n        if pressed:\n            print(\"Button pressed - starting conversation\", flush=True)",
    "        pressed = not button.is_pressed\n        if pressed:\n            print(\"DBG: button pressed detected\", flush=True)\n            print(\"Button pressed - starting conversation\", flush=True)")
open(p, "w").write(s)
print("done")
