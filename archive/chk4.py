import importlib
for m in ["luma.oled","luma.core","PIL"]:
    try:
        importlib.import_module(m)
        print(m, "OK")
    except Exception as e:
        print(m, "MISSING", str(e)[:60])
