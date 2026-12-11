import os, json, urllib.request
from dotenv import load_dotenv
load_dotenv('/home/bob/pocketbot-v4/.env')
key = os.environ['GEMINI_API_KEY']
for ver in ['v1beta','v1alpha']:
    url = 'https://generativelanguage.googleapis.com/'+ver+'/models?pageSize=1000&key='+key
    try:
        with urllib.request.urlopen(url) as r:
            data = json.load(r)
        found = [m.get('name') for m in data.get('models',[]) if 'bidiGenerateContent' in m.get('supportedGenerationMethods',[])]
        print(ver, '->', len(found), 'live models')
        for f in found:
            print(' ', f)
    except Exception as e:
        print(ver, 'ERROR', e)
