import os, json, urllib.request
from dotenv import load_dotenv
load_dotenv('/home/bob/pocketbot-v4/.env')
key=os.environ['GEMINI_API_KEY']
url='https://generativelanguage.googleapis.com/v1beta/models?key='+key
with urllib.request.urlopen(url) as r: data=json.load(r)
for m in data.get('models',[]):
    methods=m.get('supportedGenerationMethods',[])
    if 'bidiGenerateContent' in methods or 'generateContent' in methods:
        print(m.get('name'), '|', methods)
