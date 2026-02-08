import requests
import json

print("=" * 60)
print("TESTING INTELLIGENCE TERMINAL - UNFILTERED FEED")
print("=" * 60)

try:
    response = requests.get("http://localhost:8000/api/intelligence/unfiltered?limit=5")
    
    if response.status_code == 200:
        data = response.json()
        
        print(f"\n✅ Status: {response.status_code}")
        print(f"Feed Count: {data.get('count', 0)}")
        print(f"Inverted Discoveries: {data.get('inverted_discoveries', 0)}")
        print(f"\nSources:")
        for key, val in data.get('sources', {}).items():
            print(f"  - {key}: {val}")
        
        print("\n" + "=" * 60)
        print("FEED ITEMS:")
        print("=" * 60)
        
        for i, post in enumerate(data.get('feed', []), 1):
            print(f"\n[{i}] POST:")
            print(f"  Content: {post.get('content', '')[:100]}...")
            print(f"  Entities: {post.get('entities', [])}")
            print(f"  Suppression Metric: {post.get('suppression_metric', 0)}/10")
            print(f"  Z-Score: {post.get('z_score', 0)}")
            print(f"  Force Top: {post.get('force_top', False)}")
            print(f"  Inverted Discovery: {post.get('inverted_discovery', False)}")
            print(f"  Verdict: {post.get('verdict', 'unknown')}")
            print(f"  GDELT: {post.get('gdelt_count', 0)} | RSS: {post.get('rss_count', 0)}")
            print(f"  Analysis: {post.get('analysis', '')[:150]}...")
            
            if post.get('force_top'):
                print("\n  🚨 INVERTED DISCOVERY - FORCED TO TOP!")
        
        print("\n" + "=" * 60)
        
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        
except Exception as e:
    print(f"❌ Exception: {e}")
    import traceback
    traceback.print_exc()
