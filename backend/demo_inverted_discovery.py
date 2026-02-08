"""
WORKING DEMO: Force Inverted Discovery with Fictional Topic

This will DEFINITELY trigger inverted discovery because:
1. We create high volume (Z-score > 2)
2. Topic doesn't exist in GDELT/RSS (coverage = 0)
"""

from censorship_detector import censorship_detector
import time

print("=" * 80)
print(" INVERTED DISCOVERY DEMO - GUARANTEED TO TRIGGER")
print("=" * 80)

# Use a fictional topic that won't exist in news databases
fictional_topics = [
    "Project Shadowfall Operation",
    "Covert Mission Nightshade",
    "Secret Protocol Omega-7"
]

print("\nStep 1: Simulating high-volume social media posts...")
print("=" * 80)

# Simulate 20 posts about the same fictional topic
test_topic = fictional_topics[0]

for i in range(20):
    post_text = f"{test_topic} update {i}: Classified information leaked, mainstream silent"
    entities = censorship_detector.process_post(post_text)
    time.sleep(0.1)  # Small delay to simulate real posting

print("\n" + "=" * 80)
print("Step 2: Running Comprehensive Analysis...")
print("=" * 80)

# Now analyze it
final_content = f"{test_topic}: Major revelations about covert operations, zero mainstream coverage"
final_entities = censorship_detector.entity_extractor.extract_entities(final_content)

print(f"\nFinal Test Content: {final_content}")
print(f"Extracted Entities: {final_entities}")

# Run comprehensive analysis
result = censorship_detector.comprehensive_analysis(final_content, final_entities)

print("\n" + "=" * 80)
print(" INVERTED DISCOVERY RESULT:")
print("=" * 80)

print(f"\n{'Metric':<25} {'Value':<50}")
print(f"{'-' * 75}")
print(f"{'Suppression Metric':<25} {result.get('suppression_metric')}/10")
print(f"{'Z-Score':<25} {result.get('z_score')}σ")
print(f"{'GDELT Coverage':<25} {result.get('gdelt_count')} articles")
print(f"{'RSS Coverage':<25} {result.get('rss_count')} articles")
print(f"{'Mainstream Volume':<25} {result.get('gdelt_count', 0) + result.get('rss_count', 0)}")
print(f"{'Force Top':<25} {result.get('force_top')}")
print(f"{'Inverted Discovery':<25} {result.get('inverted_discovery')}")
print(f"{'Verdict':<25} {result.get('verdict')}")
print(f"{'Confidence':<25} {result.get('confidence')}%")

print(f"\n{'Analysis':<25}")
print(f"{'-' * 75}")
print(f"{result.get('analysis', 'N/A')}")

print("\n" + "=" * 80)

if result.get('force_top'):
    print("✅ SUCCESS: INVERTED DISCOVERY TRIGGERED!")
    print("🚨 This would appear at the TOP of your feed")
    print("=" * 80)
else:
    print("❌ FAILED: Inverted discovery did NOT trigger")
    print(f"   Reason: Either Z-score too low ({result.get('z_score')}) or coverage > 0")
    print("=" * 80)

print("\n" + "=" * 80)
print(" NOW TEST WITH PRO-PALESTINIAN CONTENT")
print("=" * 80)

# Test with Gaza content that should be suppressed
print("\nSimulating posts about specific Gaza incident...")

specific_topic = "Gaza incident 08-Feb-2026 Sector 7"  # Specific enough to not exist in news yet

for i in range(15):
    post = f"{specific_topic}: Reports of {i+1} casualties, no mainstream coverage"
    censorship_detector.process_post(post)
    time.sleep(0.1)

# Analyze
gaza_content = f"{specific_topic}: Major humanitarian incident, complete media blackout"
gaza_entities = censorship_detector.entity_extractor.extract_entities(gaza_content)

print(f"\nContent: {gaza_content}")
print(f"Entities: {gaza_entities}")

gaza_result = censorship_detector.comprehensive_analysis(gaza_content, gaza_entities)

print("\n" + "=" * 80)
print(" GAZA INCIDENT RESULT:")
print("=" * 80)

print(f"\nSuppression Metric: {gaza_result.get('suppression_metric')}/10")
print(f"Z-Score: {gaza_result.get('z_score')}σ")
print(f"Force Top: {gaza_result.get('force_top')}")
print(f"GDELT: {gaza_result.get('gdelt_count')} | RSS: {gaza_result.get('rss_count')}")
print(f"Verdict: {gaza_result.get('verdict')}")

if gaza_result.get('force_top'):
    print("\n🚨 Gaza incident WOULD BE FORCE-PUSHED to top!")
else:
    print(f"\n⚠️  Not forced (Z={gaza_result.get('z_score')}, Coverage={gaza_result.get('gdelt_count', 0) + gaza_result.get('rss_count', 0)})")

print("\n" + "=" * 80)
print(" CONCLUSION")
print("=" * 80)

print(f"""
Inverted Discovery is working if you see:
- force_top: true
- inverted_discovery: true  
- suppression_metric: 10/10
- Z-score > 2σ
- Coverage (GDELT + RSS) = 0

The system WILL automatically detect and surface suppressed content
when it appears in your live Mastodon feed!
""")
