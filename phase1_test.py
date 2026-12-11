import os, asyncio
from dotenv import load_dotenv
load_dotenv()
import config
import google.genai as genai
from google.genai import types

key = os.environ["GEMINI_API_KEY"]
model = os.environ["GEMINI_LIVE_MODEL"]

async def try_model(mid, api_version):
    print("TESTING", mid, "api_version=", api_version)
    try:
        client = genai.Client(api_key=key, http_options={"api_version": api_version})
        live_config = types.LiveConnectConfig(response_modalities=["AUDIO"])
        async with client.aio.live.connect(model=mid, config=live_config) as session:
            print("CONNECTED", mid, api_version)
            await session.send_client_content(turns=[types.Content(role="user", parts=[types.Part(text="Say hello in one short sentence.")])], turn_complete=True)
            async for msg in session.receive():
                print("MSG:", msg)
                if msg.server_content and msg.server_content.turn_complete:
                    break
            print("DONE", mid, api_version)
            return True
    except Exception as e:
        print("FAIL", mid, api_version, "->", type(e).__name__, str(e)[:200])
        return False

async def main():
    for av in ["v1beta", "v1alpha"]:
        await try_model(model, av)

asyncio.run(main())