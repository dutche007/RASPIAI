import json
d = json.load(open("/home/bob/pocketbot-v4/data/memory.json"))
print(list(d.keys()))
for k,v in d.items():
    print(k, type(v), len(v) if hasattr(v,"__len__") else v)
