import os
from mastodon import Mastodon
from googletrans import Translator
import asyncio
from dotenv import load_dotenv

load_dotenv()

def test_mastodon():
    print("Testing Mastodon...")
    token = os.getenv("MASTODON_ACCESS_TOKEN")
    if not token:
        print("ERROR: MASTODON_ACCESS_TOKEN not found in env")
        return
    
    try:
        client = Mastodon(
            access_token=token,
            api_base_url="https://mastodon.social"
        )
        me = client.me()
        print(f"SUCCESS: Connected as {me['username']}")
        
        timeline = client.timeline_home(limit=5)
        print(f"SUCCESS: Fetched {len(timeline)} posts")
        return client, timeline
    except Exception as e:
        print(f"ERROR: Mastodon failed: {e}")
        return None, None

def test_translator():
    print("\nTesting Translator...")
    try:
        translator = Translator()
        res = translator.translate("Hola mundo", dest='en')
        print(f"SUCCESS: 'Hola mundo' -> '{res.text}'")
    except Exception as e:
        print(f"ERROR: Translator failed: {e}")

if __name__ == "__main__":
    client, timeline = test_mastodon()
    test_translator()
