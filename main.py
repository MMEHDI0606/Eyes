import time
from mastodon import Mastodon
import pycountry

# --- CONFIGURATION ---
ACCESS_TOKEN = 'HxTwvVMKGdTJids01Y-C4EI27PJxGI9m1QXmubrPV9E'
API_BASE_URL = 'https://mastodon.social'
START_COUNTRY = "Saudi Arabia"  # Change this to resume from any country

# Keywords used to identify professional journalists
ROLES = ["journalist", "reporter", "correspondent", "newsroom", "editor"]

# Connect to Mastodon
mastodon = Mastodon(
    access_token=ACCESS_TOKEN,
    api_base_url=API_BASE_URL,
    ratelimit_method='wait'
)

def ultimate_discovery():
    # 1. Get all countries and sort them so the list is consistent
    all_countries = [c.name for c in pycountry.countries]
    all_countries.sort()

    # 2. Find the index of Saudi Arabia to resume
    try:
        start_index = all_countries.index(START_COUNTRY)
        countries_to_process = all_countries[start_index:]
        print(f"🔄 Resuming from {START_COUNTRY} (Index {start_index} of {len(all_countries)})")
    except ValueError:
        print(f"⚠️ {START_COUNTRY} not found in list. Starting from the beginning.")
        countries_to_process = all_countries

    for country in countries_to_process:
        print(f"\n📍 SEARCHING REGION: {country}")
        
        for role in ROLES:
            query = f"{role} {country}"
            print(f"  🔍 Query: '{query}'")
            
            try:
                # Using account_search as it's most reliable for finding people
                results = mastodon.account_search(q=query, limit=40)
                
                if not results:
                    continue

                for account in results:
                    handle = account['acct']
                    bio = account['note'].lower()
                    
                    # VALIDATION: Check for news keywords in bio
                    if any(k in bio for k in ["journalist", "reporter", "news", "press", "correspondent"]):
                        try:
                            # Check if already following (optional but saves API calls)
                            mastodon.account_follow(account['id'])
                            print(f"    ✅ FOLLOWED: @{handle}")
                            time.sleep(12) # Safety delay
                            
                        except Exception as follow_error:
                            print(f"    ⚠️ Could not follow @{handle}: {follow_error}")
                    
            except Exception as search_error:
                print(f"  ❌ Search failed for {query}: {search_error}")
                time.sleep(30) 

if __name__ == "__main__":
    ultimate_discovery()