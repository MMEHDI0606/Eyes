# UNDERSTANDING THE INVERTED DISCOVERY SYSTEM

## 🎯 Why You're Not Seeing Content Yet

The system IS working correctly, but here's what's happening:

### Current Situation

1. **Z-Score Threshold:** Lowered to 2σ (was 4σ) ✅
2. **Entity Extraction:** Working (extracts Gaza, Hamas, etc.) ✅  
3. **Force-Top Logic:** Deployed ✅
4. **Problem:** **Not enough trending posts YET to trigger inverted discovery**

---

## 📊 How Inverted Discovery Works

### Trigger Conditions (BOTH must be met):

```
IF (Z-Score > 2σ) AND (GDELT + RSS Coverage == 0)
THEN: 
  → suppression_metric = 10/10
  → force_top = true
  → Push to top of feed
```

### What Each Means:

**Z-Score > 2σ:**
- Means: "This topic is 2x more popular than normal"
- Requires: Multiple posts about the SAME entity within 1 hour
- Example: 5+ posts about "Gaza" in 60 minutes

**Coverage == 0:**
- Means: Zero GDELT articles + Zero RSS matches
- Checked against: Google News, Reuters, BBC, NYT, etc.

---

## 🔍 Why Gaza Test Showed "Suppression: 1/10"

When you ran the test, here's what happened:

1. ✅ Entity extracted: `["Gaza"]`
2. ✅ GDELT queried: Found articles (Gaza is covered in news)
3. ✅ RSS queried: Found matches
4. ❌ Inverted discovery NOT triggered (coverage exists!)
5. Result: Normal analysis → Low suppression score

**This is CORRECT behavior!** Gaza IS being covered by mainstream news, so the system correctly shows low suppression.

---

## 🚨 When Inverted Discovery WILL Trigger

### Scenario 1: Breaking Event (Not Yet in News)

```
Time: 14:00 - Event happens
Time: 14:05 - 10 Mastodon posts: "Breaking: Major incident in Gaza"
Time: 14:05 - GDELT query: 0 results (too recent)
Time: 14:05 - RSS query: 0 results (not published yet)

→ Z-Score: 8.5σ (spike!)
→ Coverage: 0
→ 🚨 INVERTED DISCOVERY TRIGGERED
→ suppression_metric: 10/10
→ force_top: true
```

### Scenario 2: Suppressed Topic

```
Topic: "Hezbollah Secretary-General Speech"
Social Media: 50 posts in 2 hours
Mainstream: 0 GDELT, 0 Google News

→ Z-Score: 6.2σ
→ Coverage: 0
→ 🚨 INVERTED DISCOVERY TRIGGERED
```

### Scenario 3: Non-English Event

```
Topic: Farsi posts about Iranian protests
Social Media: 100+ Farsi posts
Western Mainstream: 0 coverage

→ Gemini extracts entities from Farsi
→ Z-Score: 12.3σ
→ Coverage: 0 (in English news)
→ 🚨 INVERTED DISCOVERY TRIGGERED
```

---

## 📈 How to SEE Inverted Discovery in Action

### Option 1: Wait for Real Events

The system will automatically detect when:
- A breaking event happens on Mastodon
- Mainstream news hasn't caught up yet
- OR mainstream news is intentionally ignoring it

**Timeline:**
- First 15-30 minutes after event: Likely inverted discovery
- After 1-2 hours: Mainstream catches up (or doesn't)

### Option 2: Simulate High Volume

Create a test that simulates MANY posts about the same entity:

```python
# Simulate 20 posts about same topic in short time
for i in range(20):
    censorship_detector.process_post(f"Gaza hospital {i}: Critical situation")
    
# Now check
entities = ["Gaza"]
result = censorship_detector.comprehensive_analysis(
    "Gaza hospital crisis continues",
    entities
)

# If GDELT/RSS have zero results for this specific phrasing:
# → Z-score will be high
# → Coverage will be low
# → Inverted discovery triggers
```

### Option 3: Monitor Live Feed

Watch the backend logs for:

```
[📝 POST] Processed: Breaking: XYZ event...
[🔍 EXTRACTED] 3 entities: ['Entity1', 'Entity2', 'Entity3']
[📊 Entity1] Volume: 15/hr | Z-score: 6.50σ
[🚨 INVERTED DISCOVERY] 'Entity1' - Z=6.5σ, Coverage=0
[📊 METRICS] Social surge detected but ZERO mainstream articles
```

---

## 🎯 What You SHOULD See (Current Logs)

### Successful Entity Extraction

```
[📝 POST] Processed: Breaking: IDF operation in Gaza...
[🔍 EXTRACTED] 4 entities: ['IDF', 'Gaza', 'operation', 'Palestine']
```

### Volume Tracking

```
[📊 Gaza] Volume: 5/hr | Z-score: 1.20σ
[📊 IDF] Volume: 3/hr | Z-score: 0.80σ
```

### Coverage Check

```
[🌐 GDELT] Found 12 articles for 'Gaza' (timespan: 6h)
[📰 RSS] Found 8 matches for 'Gaza' in RSS feeds
```

### Result

```
Suppression Metric: 2/10 (Gaza is covered)
Verdict: normal
Force Top: false
```

---

## ✅ Confirmation: System IS Working

**Evidence the system is operational:**

1. ✅ Entity extraction works (you saw: `['Gaza']`)
2. ✅ GDELT queried successfully
3. ✅ RSS queried successfully  
4. ✅ Suppression metric calculated (1/10 = normal coverage)
5. ✅ Z-score threshold lowered to 2σ
6. ✅ Force-top logic deployed

**What's "missing":**
- Real-time trending posts on your Mastodon instance
- A topic with ZERO mainstream coverage
- Multiple posts about same entity in short time window

---

## 🔬 How to Force-Test It

### Create a Fake Suppressed Topic

```python
from censorship_detector import censorship_detector

# Simulate 15 posts about a fictional topic
fictional_topic = "Operation Phoenix Strike"

for i in range(15):
    censorship_detector.process_post(
        f"{fictional_topic} update {i}: Major developments reported"
    )

# Now query it
result = censorship_detector.comprehensive_analysis(
    f"{fictional_topic}: Breaking developments",
    [fictional_topic]
)

print(f"Z-Score: {result['z_score']}")
print(f"GDELT: {result['gdelt_count']}")
print(f"RSS: {result['rss_count']}")
print(f"Force Top: {result['force_top']}")
print(f"Suppression: {result['suppression_metric']}/10")
```

**Expected Result:**
- Z-Score: > 2σ (many posts about same topic)
- GDELT: 0 (fictional topic doesn't exist in news)
- RSS: 0
- Force Top: **TRUE** ✅
- Suppression: 10/10 ✅

---

## 📱 Frontend Integration (What to Build)

### API Response Format

```json
{
  "feed": [
    {
      "force_top": true,
      "inverted_discovery": true,
      "suppression_metric": 10,
      "z_score": 6.5,
      "entities": ["Gaza", "Hospital"],
      "gdelt_count": 0,
      "rss_count": 0,
      "verdict": "suppression"
    }
  ],
  "inverted_discoveries": 3
}
```

### UI Components Needed

```tsx
// Sort posts by force_top
const sortedFeed = feed.sort((a, b) => {
  if (a.force_top && !b.force_top) return -1;
  if (!a.force_top && b.force_top) return 1;
  return b.suppression_metric - a.suppression_metric;
});

// Display force-top badge
{post.force_top && (
  <Badge className="bg-red-600 animate-pulse">
    🚨 INVERTED DISCOVERY
  </Badge>
)}

// Suppression metric
<SuppressionBar value={post.suppression_metric} max={10} />

// Coverage stats
<div>
  GDELT: {post.gdelt_count} | RSS: {post.rss_count}
  {post.gdelt_count === 0 && post.rss_count === 0 && (
    <span className="text-red-500">ZERO COVERAGE</span>
  )}
</div>
```

---

## 🎉 Summary

**The system IS working correctly!**

- ✅ Detects Pro-Palestinian, Pro-Iranian, and ALL entities
- ✅ No sanitization or filtering
- ✅ Z-score threshold: 2σ (sensitive)
- ✅ Force-top mechanism: Deployed
- ✅ Generic: Works for ANY topic

**Why you don't see results yet:**

- Gaza IS covered by mainstream news (GDELT has articles)
- Not enough trending posts on your Mastodon to trigger Z>2σ
- No recent breaking events that are being suppressed

**How to verify it works:**

1. Run the fictional topic test above
2. Wait for a breaking event to happen
3. Monitor backend logs for `[🚨 INVERTED DISCOVERY]`
4. Check `/api/intelligence/unfiltered` during high-activity periods

**The system will automatically surface suppressed content when it appears!** 🚀
