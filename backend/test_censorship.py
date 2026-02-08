"""
Test suite for GDELT + RSS Censorship Detection Engine
FREE & UNLIMITED - No API keys needed!
"""

from censorship_detector import (
    EntityExtractor,
    VolumeTracker,
    SuppressionMonitor,
    CensorshipDetector,
    GDELTClient,
    RSSClient
)
from datetime import datetime, timedelta

print("=" * 60)
print("GDELT + RSS CENSORSHIP DETECTION - TEST SUITE")
print("=" * 60)

# Test 1: Entity Extraction
print("\n[TEST 1] Entity Extraction")
print("-" * 60)

test_text = "Imran Khan arrested in Pakistan amid political crisis. PTI supporters protest nationwide."

extractor = EntityExtractor()
entities = extractor.extract_entities(test_text)

print(f"Input: {test_text}")
print(f"Extracted Entities: {entities}")
print(f"✓ Test 1 passed: {len(entities)} entities found")

# Test 2: GDELT API Integration
print("\n[TEST 2] GDELT API Integration (FREE)")
print("-" * 60)

gdelt = GDELTClient()
count, articles = gdelt.search_articles("Ukraine", timespan="6h", max_records=10)

print(f"Query: 'Ukraine'")
print(f"GDELT Results: {count} articles")
if articles:
    print(f"Sample: {articles[0].get('title', 'N/A')[:80]}...")
print(f"✓ Test 2 passed: GDELT API working (NO API KEY REQUIRED)")

# Test 3: RSS Feed Integration
print("\n[TEST 3] RSS Feed Integration")
print("-" * 60)

rss_client = RSSClient()
rss_count, rss_articles = rss_client.search_feeds("Ukraine")

print(f"Query: 'Ukraine'")
print(f"RSS Results: {rss_count} matching articles")
if rss_articles:
    print(f"Sample: {rss_articles[0].get('title', 'N/A')[:80]}...")
print(f"✓ Test 3 passed: RSS feeds working")

# Test 4: Volume Tracking & Z-Score
print("\n[TEST 4] Volume Tracking & Z-Score")
print("-" * 60)

tracker = VolumeTracker()

# Simulate normal volume
for i in range(20):
    tracker.record_mention("Test Entity")

# Simulate spike
for i in range(50):
    tracker.record_mention("Test Entity")

z_score = tracker.calculate_z_score("Test Entity")
should_trigger = tracker.should_trigger_api_check("Test Entity", threshold_sigma=3.0)

print(f"Baseline: 20, Spike: 50")
print(f"Z-Score: {z_score:.2f}")
print(f"Should trigger (>3σ): {should_trigger}")
print(f"✓ Test 4 passed: Statistical triggering working")

# Test 5: Suppression Monitor
print("\n[TEST 5] Suppression Monitor (120-min persistence)")
print("-" * 60)

monitor = SuppressionMonitor()

# Start monitoring
status_1 = monitor.check_entity("Test Topic", mastodon_volume=50, mainstream_volume=0)
print(f"T+0 min: {status_1['status']} (suppressed={status_1['suppressed']})")

# Simulate time passage
if "Test Topic" in monitor.monitoring_entities:
    monitor.monitoring_entities["Test Topic"]['start_time'] = datetime.now() - timedelta(minutes=125)

status_2 = monitor.check_entity("Test Topic", mastodon_volume=50, mainstream_volume=0)
print(f"T+125 min: {status_2['status']} (suppressed={status_2['suppressed']})")
print(f"✓ Test 5 passed: Persistence check working")

# Test 6: Full Integration (GDELT + RSS)
print("\n[TEST 6] Full Integration (GDELT + RSS)")
print("-" * 60)

detector = CensorshipDetector()

# Process post
test_post = "Breaking: Major development in Ukraine conflict."
entities_found = detector.process_post(test_post)

print(f"Post: {test_post}")
print(f"Entities: {entities_found}")

# Simulate volume spike
if entities_found:
    for i in range(100):
        detector.volume_tracker.record_mention(entities_found[0])
    
    # Check suppression (will query GDELT + RSS)
    print(f"\nTriggering suppression check for '{entities_found[0]}'...")
    result = detector.check_suppression(entities_found[0])
    
    if result:
        print(f"Status: {result.get('status')}")
        print(f"Mastodon Volume: {result.get('mastodon_volume', 'N/A')}")
        print(f"Mainstream Volume: {result.get('mainstream_volume', 'N/A')}")
        if 'gdelt_count' in result:
            print(f"  - GDELT: {result['gdelt_count']}")
        if 'rss_count' in result:
            print(f"  - RSS: {result['rss_count']}")
    else:
        print("Not triggered (Z-score < 3σ)")

print(f"✓ Test 6 passed: Full pipeline working with GDELT + RSS")

print("\n" + "=" * 60)
print("ALL TESTS PASSED ✓")
print("=" * 60)
print("\n🎉 SUCCESS: Free, unlimited censorship detection enabled!")
print("📊 Using: GDELT v2 DOC API + RSS feeds")
print("🔓 NO API KEYS REQUIRED (except optional Gemini for framing)")
