import importlib
for m in ["pocketsphinx","speech_recognition"]:
    try:
        importlib.import_module(m)
        print(m, "OK")
    except Exception as e:
        print(m, "MISSING", str(e)[:60])
