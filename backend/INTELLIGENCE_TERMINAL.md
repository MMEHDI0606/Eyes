# Intelligence Terminal - "Truth-Hardening" System Documentation

## 🎯 Mission Objective

Transform the app from a simple news aggregator into an **Elite OSINT Intelligence Terminal** that detects suppressed news using:
- GDELT v2 DOC API (free, unlimited global news database)
- Google News + RSS feeds (mainstream control group)
- Gemini 3 Flash (multi-step narrative analysis + visual verification)
- Statistical Z-score triggering (cost optimization)

---

## 🧠 Intelligence Architecture

### 3-Layer Detection System

```
┌─────────────────────────────────────────────────────┐
│ Layer 1: SOCIAL MEDIA SURGE (Mastodon)             │
│ - Extract entities with spacy NER                   │
│ - Track volume over 24-hour window                  │
│ - Calculate Z-score (statistical anomaly)           │
└──────────────────┬──────────────────────────────────┘
                   │ If Z-score > 3σ
                   ▼
┌─────────────────────────────────────────────────────┐
│ Layer 2: NEWS DATABASE CROSS-CHECK (GDELT + RSS)   │
│ - Query GDELT for entity mentions (6-hour window)   │
│ - Query Google News + Reuters/BBC/NYT RSS feeds     │
│ - Calculate: mainstream_volume = GDELT + RSS        │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│ Layer 3: AGENTIC NARRATIVE ANALYSIS (Gemini 3)     │
│ Step 1: Extract core narrative from social media    │
│ Step 2: Compare against GDELT/RSS coverage          │
│ Step 3: Verdict → Suppression? Editorial Lag? Noise?│
│ Output: Suppression Metric (1-10) + Confidence      │
└─────────────────────────────────────────────────────┘
```

---

## 🔬 Gemini 3 Agentic Analysis

### NarrativeAnalyzer (3-Step Intelligence)

**Purpose:** Distinguish between genuine suppression and editorial lag

**Prompt Engineering:**
```
You are an Elite OSINT Intelligence Analyst.

MISSION: Detect if mainstream media is suppressing a high-impact event.

Social Media Surge:
"{content}"
Entities: {entity_list}

GDELT Database (Global/Local News - {count} articles):
{gdelt_titles}

Mainstream RSS (Google News, Reuters, BBC - {count} matches):
{rss_titles}

ANALYSIS STEPS:
Step 1 (Extraction): What is the core narrative?
Step 2 (Comparison): Do GDELT or RSS cover this? Same framing?
Step 3 (Detection):
  A) Suppression (high-impact, zero coverage, 2+ hours)
  B) Editorial Lag (breaking story, coverage pending)
  C) Not Newsworthy (viral noise)

Return JSON:
{
    "narrative": "1-sentence core claim",
    "verdict": "suppression" | "editorial_lag" | "not_newsworthy",
    "suppression_metric": 1-10,
    "confidence": 0-100,
    "reasoning": "2-sentence explanation"
}
```

**Configuration:**
```python
config=types.GenerateContentConfig(
    response_mime_type="application/json",
    thinking_config=types.ThinkingConfig(thinking_level="low")  # Sub-second latency
)
```

**Output Example:**
```json
{
  "narrative": "Major political arrest in South Asia",
  "gdelt_coverage": "none",
  "rss_coverage": "none",
  "verdict": "suppression",
  "suppression_metric": 9,
  "confidence": 85,
  "reasoning": "High social media volume for 3+ hours with zero mainstream coverage despite geo-political significance. Likely suppression."
}
```

---

### VisualVerifier (Multimodal Evidence Check)

**Purpose:** Verify if attached images support the claim

**Prompt Engineering:**
```
You are a Visual Intelligence Analyst.

CLAIM: "{claim_text}"

IMAGE: [Gemini 3 receives image via URI]

QUESTION: Does this image provide credible visual evidence?

Analyze:
1. What does the image actually show?
2. Does it match the claim?
3. Or is it unrelated/old/misleading?

Return JSON:
{
    "image_content": "What the image shows",
    "visual_support": true | false,
    "confidence_adjustment": -3 to +3,
    "analysis": "2-sentence verdict"
}
```

**Multimodal Call:**
```python
response = gemini_client.models.generate_content(
    model="gemini-3-flash-preview",
    contents=[
        types.Part.from_uri(file_uri=image_url, mime_type="image/jpeg"),
        prompt
    ],
    config=types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_level="low")
    )
)
```

**Output Example:**
```json
{
  "image_content": "Crowd gathered in urban area, police presence visible",
  "visual_support": true,
  "confidence_adjustment": +2,
  "analysis": "Image shows consistent visual evidence of protest. Matches claim."
}
```

---

## 📡 API Endpoints

### `GET /api/intelligence/unfiltered`

**The Intelligence Terminal Feed**

Returns posts with full OSINT analysis:
- Suppression Metric (1-10)
- Narrative extraction
- GDELT + RSS coverage counts
- Visual verification (if image present)
- Entity extraction

**Request:**
```bash
GET http://localhost:8000/api/intelligence/unfiltered?limit=20
```

**Response:**
```json
{
  "feed": [
    {
      "id": "123456",
      "content": "Breaking: Major development in region X",
      "author": "User123",
      "created_at": "2026-02-08T18:00:00Z",
      "url": "https://...",
      
      "suppression_metric": 8,
      "confidence": 75,
      "verdict": "suppression",
      "narrative": "Political crisis in region X with government response",
      "analysis": "High social volume, zero mainstream coverage for 2+ hours",
      
      "gdelt_count": 0,
      "rss_count": 0,
      "gdelt_coverage": "none",
      "rss_coverage": "none",
      
      "entities": ["Region X", "Political Party Y"],
      "visual_verification": {
        "visual_support": true,
        "confidence_adjustment": 2,
        "analysis": "Image shows credible evidence"
      },
      "image_url": "https://..."
    }
  ],
  "count": 20,
  "sources": {
    "social": "Mastodon Local",
    "news_db": "GDELT v2 DOC API",
    "mainstream": "Google News + Reuters + BBC + NYT",
    "analyzer": "Gemini 3 Flash (thinking_level=low)"
  }
}
```

---

### `GET /api/suppression/status`

**Monitor Entities Under Surveillance**

Returns all entities currently being monitored for suppression (120-min persistence check).

**Response:**
```json
{
  "monitoring_count": 2,
  "entities": [
    {
      "entity": "Imran Khan",
      "duration_minutes": 145,
      "mastodon_volume": 87,
      "mainstream_volume": 0,
      "suppressed": true
    }
  ]
}
```

---

### `GET /api/suppression/check/{entity}`

**Manual Entity Check**

Trigger immediate suppression check for specific entity.

**Example:**
```bash
GET /api/suppression/check/Ukraine
```

**Response:**
```json
{
  "entity": "Ukraine",
  "status": "normal",
  "mastodon_volume": 23,
  "mainstream_volume": 187,
  "gdelt_count": 145,
  "rss_count": 42
}
```

---

## 🎨 UI Integration (Aesthetic Guidelines)

### Suppression Metric Display

**Visual Scale (1-10):**
```
1-3:  🟢 Covered  →  Green gradient
4-6:  🟡 Framing  →  Yellow/orange gradient  
7-10: 🔴 Suppressed → Red gradient + pulse animation
```

**Component Structure:**
```tsx
<IntelligencePost>
  <SuppressionBadge metric={8} confidence={75}>
    <MetricBar value={8} />
    <ConfidenceIndicator value={75} />
  </SuppressionBadge>
  
  <NarrativeSummary>
    {analysis.narrative}
  </NarrativeSummary>
  
  <CoverageStats>
    GDELT: {gdelt_count} | RSS: {rss_count}
  </CoverageStats>
  
  {visual_verification && (
    <VisualVerdict support={true} />
  )}
</IntelligencePost>
```

### Nexus Moon Loader

**When to Show:**
- While Gemini 3 is analyzing (narrative + visual verification)
- Typical duration: 800ms - 2s (thanks to `thinking_level="low"`)

**Animation:**
```css
.nexus-loading {
  background: radial-gradient(circle, #1a1a2e, #0f0f1e);
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.5; transform: scale(0.95); }
  50% { opacity: 1; transform: scale(1.05); }
}
```

### Minimalist Grid Layout

**Nippori Aesthetic:**
```
┌─────────┬─────────┬─────────┐
│ Post 1  │ Post 2  │ Post 3  │
│ M: 9/10 │ M: 3/10 │ M: 7/10 │
│ [SUPR]  │ [NORM]  │ [SUPR]  │
└─────────┴─────────┴─────────┘

M = Suppression Metric
[SUPR] = Red badge, pulsing
[NORM] = Green badge, static
```

---

## 🚀 Performance Optimizations

### 1. Thinking Level: Low
```python
thinking_config=types.ThinkingConfig(thinking_level="low")
```
- Reduces Gemini latency from ~3s to <1s
- Still maintains high accuracy for classification tasks

### 2. Entity Caching
```python
entity_post_cache = {}  # entity -> deque of recent posts
```
- Stores last 50 posts per entity
- Used for framing analysis context

### 3. RSS Feed Caching
```python
self.cache_duration = timedelta(minutes=15)
```
- Caches RSS results for 15 minutes
- Reduces redundant HTTP requests

### 4. Z-Score Triggering
```python
if z_score > 3.0:  # Only trigger if anomalous
    query_gdelt_and_rss()
```
- Saves ~95% of API calls
- Only checks statistically significant spikes

---

## 📊 Suppression Detection Algorithm

### Decision Tree

```
1. Extract entities from post
   ↓
2. Volume > 10 mentions/hour?
   NO → Skip (not trending)
   YES ↓
   
3. Z-score > 3σ?
   NO → Skip (normal volume)
   YES ↓
   
4. Query GDELT (6-hour window)
   ↓
5. Query RSS feeds (current)
   ↓
6. mainstream_volume = GDELT + RSS
   ↓
7. mainstream_volume == 0?
   NO → Run narrative analysis (check framing)
   YES ↓
   
8. Start 120-minute monitoring
   ↓
9. Pattern persists for 120+ min?
   NO → Clear monitoring
   YES ↓
   
10. 🚨 SUPPRESSION CONFIRMED
    ↓
11. Run Gemini 3 narrative analysis
    ↓
12. Calculate suppression_metric (1-10)
    ↓
13. Return to UI with high priority
```

---

## 🔍 Example Detection Scenarios

### Scenario 1: Political Suppression

```
Social Media: "Former PM arrested, protests nationwide"
Entities: ["Imran Khan", "Pakistan", "PTI"]

GDELT Query: 0 articles (6-hour window)
RSS Query: 0 matches

Z-Score: 8.5σ (way above threshold)
Duration: 145 minutes (> 120-min threshold)

Gemini Analysis:
{
  "narrative": "Political arrest triggering mass protests",
  "verdict": "suppression",
  "suppression_metric": 9,
  "confidence": 88,
  "reasoning": "High-impact geo-political event with zero mainstream coverage for 2+ hours. Clear suppression pattern."
}

UI Display:
🔴 SUPPRESSION METRIC: 9/10 (88% confidence)
Coverage: GDELT 0 | RSS 0
Status: CONFIRMED SUPPRESSION (145 min)
```

### Scenario 2: Editorial Lag (False Positive Avoided)

```
Social Media: "Breaking: Major explosion reported"
Entities: ["City X", "Industrial Zone"]

GDELT Query: 0 articles (too recent)
RSS Query: 0 matches (breaking news)

Z-Score: 12.3σ
Duration: 15 minutes (below 120-min threshold)

Gemini Analysis:
{
  "narrative": "Industrial accident with casualties",
  "verdict": "editorial_lag",
  "suppression_metric": 3,
  "confidence": 60,
  "reasoning": "Breaking story, mainstream coverage expected within hours. Not suppression."
}

UI Display:
🟡 SUPPRESSION METRIC: 3/10 (60% confidence)
Coverage: GDELT 0 | RSS 0
Status: MONITORING (15 min) - Editorial Lag Expected
```

### Scenario 3: Viral Noise (Not Newsworthy)

```
Social Media: "Celebrity drama, shocking revelation!"
Entities: ["Celebrity X", "Social Platform Y"]

GDELT Query: 3 articles (entertainment sections)
RSS Query: 0 matches (not hard news)

Z-Score: 5.2σ
Duration: 60 minutes

Gemini Analysis:
{
  "narrative": "Celebrity social media controversy",
  "verdict": "not_newsworthy",
  "suppression_metric": 1,
  "confidence": 95,
  "reasoning": "Viral entertainment content, not a news event. GDELT coverage appropriate for topic."
}

UI Display:
🟢 SUPPRESSION METRIC: 1/10 (95% confidence)
Coverage: GDELT 3 | RSS 0
Status: NORMAL - Entertainment Topic
```

---

## 🎯 Key Metrics

### Suppression Metric Scale (1-10)

| Score | Category | Meaning |
|-------|----------|---------|
| 1-2 | ✅ Fully Covered | Mainstream media thoroughly covering |
| 3-4 | 📰 Partial Coverage | Some coverage, may be limited |
| 5-6 | ⚠️ Framing Issues | Covered but different language/spin |
| 7-8 | 🚨 Likely Suppressed | High social volume, minimal mainstream |
| 9-10 | 🔴 Confirmed Suppression | 2+ hours, zero coverage, high impact |

### Confidence Score (0-100%)

- **0-30%**: Low confidence, conflicting signals
- **31-60%**: Moderate confidence, needs more data
- **61-85%**: High confidence, clear pattern
- **86-100%**: Very high confidence, confirmed

---

## 🔒 No API Keys Required (Except Gemini)

### Free Components:
- ✅ GDELT v2 DOC API - Unlimited, no key
- ✅ Google News RSS - Public feed
- ✅ Reuters/BBC/NYT RSS - Public feeds
- ✅ spacy NLP - Local processing
- ✅ scipy stats - Local processing

### Optional (Gemini Only):
- 🔑 `GEMINI_API_KEY` - For narrative analysis + visual verification
- Without key: System returns conservative metrics

---

## 🚀 Deployment Checklist

- [x] GDELT integration (free, unlimited)
- [x] Google News RSS (mainstream control)
- [x] Multi-step narrative analysis (Gemini 3)
- [x] Visual verification (multimodal)
- [x] Z-score triggering (cost optimization)
- [x] 120-minute persistence check
- [x] Suppression metric (1-10 scale)
- [x] `thinking_level="low"` (sub-second latency)
- [x] Entity caching
- [x] RSS caching
- [x] `/api/intelligence/unfiltered` endpoint
- [ ] Frontend UI integration
- [ ] Nexus Moon loader animation
- [ ] Suppression metric badge component

---

**Built with ❤️ using OSINT best practices and multi-agentic AI**
