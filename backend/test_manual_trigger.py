"""
Quick test to manually trigger inverted discovery
"""
from censorship_detector import censorship_detector

# Simulate posts about Gaza
print("Simulating Gaza-related posts...")

test_posts = [
    "Breaking: Major IDF operation in Gaza, casualties reported",
    "Gaza hospitals running out of supplies amid blockade",
    "Civilians trapped in Gaza refugee camps",
    "International community silent on Gaza situation",
    "Gaza humanitarian crisis worsens",
]

print("\n" + "=" * 70)
print("PROCESSING TEST POSTS")
print("=" * 70)

for post in test_posts:
    print(f"\nPost: {post}")
    entities = censorship_detector.process_post(post)
    print(f"Entities: {entities}\n")

print("\n" + "=" * 70)
print("NOW TESTING COMPREHENSIVE ANALYSIS")
print("=" * 70)

# Test comprehensive analysis on one post
test_content = "Breaking: Gaza hospital strike, 50+ casualties reported, international silence continues"
entities = censorship_detector.entity_extractor.extract_entities(test_content)

print(f"\nTest Content: {test_content}")
print(f"Extracted Entities: {entities}")

# Run comprehensive analysis
result = censorship_detector.comprehensive_analysis(test_content, entities)

print("\n" + "=" * 70)
print("ANALYSIS RESULT:")
print("=" * 70)
print(f"Suppression Metric: {result.get('suppression_metric')}/10")
print(f"Z-Score: {result.get('z_score')}σ")
print(f"Force Top: {result.get('force_top')}")
print(f"Inverted Discovery: {result.get('inverted_discovery')}")
print(f"Verdict: {result.get('verdict')}")
print(f"GDELT Count: {result.get('gdelt_count')}")
print(f"RSS Count: {result.get('rss_count')}")
print(f"Confidence: {result.get('confidence')}%")
print(f"Analysis: {result.get('analysis')}")

print("\n" + "=" * 70)
