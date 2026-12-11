import sys; sys.path.insert(0, "/home/bob/pocketbot-v4")
from dotenv import load_dotenv
load_dotenv("/home/bob/pocketbot-v4/.env")
from tools import internet
import json
print(json.dumps(internet.weather("Ipswich"), indent=2))
print(json.dumps(internet.web_search("news today"), indent=2))
