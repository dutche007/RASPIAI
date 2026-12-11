import importlib
for m in ["gpiozero","luma.oled","lgpio","smbus2","PIL"]:
    try:
        importlib.import_module(m)
        print(m, "OK")
    except Exception as e:
        print(m, "MISSING", str(e)[:60])
