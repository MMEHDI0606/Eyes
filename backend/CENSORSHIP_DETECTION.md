# Censorship Detection Engine - "Truth-Hardening" System

## Overview

This module implements a sophisticated censorship detection system that monitors social media (Mastodon) for stories that may be suppressed in mainstream media. It uses statistical analysis, entity extraction, and AI-powered framing analysis to identify potential information suppression.

## Architecture

### Core Components

1. **Entity Extraction** (`EntityExtractor`)
   - Uses spacy NLP to extract named entities (people, organizations, locations, events)
   - Falls back to Gemini 3 AI if spacy fails
   - Filters out generic terms and duplicates

2. **Volume Tracking** (`VolumeTracker`)
   - Monitors mention frequency of entities over 24-hour rolling window
   - Calculates running mean and standard deviation for Z-score analysis
   - Triggers API checks only when volume exceeds 3σ (cost optimization)

3. **Suppression Monitor** (`SuppressionMonitor`)
   - Implements 120-minute persistence checking
   - Only flags suppression if pattern persists for 2+ hours continuously
   - Tracks: `(Mastodon Volume > 10) AND (News API Volume == 0)`

4. **Framing Analyzer** (`FramingAnalyzer`)
   - Uses Gemini 3 to compare Mastodon vs News API coverage
   - Distinguishes between:
     - **Suppression**: Story completely ignored
     - **Framing**: Same story, different language (e.g., "protest" vs "traffic incident")
   - Returns `suppression_score` and `framing_delta` metrics

## How It Works

### 1. Real-Time Entity Extraction

Every incoming Mastodon post is processed:

```python
# Extract entities from post
entities = censorship_detector.process_post(content)
# Example: ["Imran Khan", "Pakistan", "PTI"]

# Volume tracking happens automatically
# Each mention increments the entity's volume counter
```

### 2. Z-Score Triggering (Cost Optimization)

News API is only called when volume is statistically anomalous:

```python
z_score = (current_volume - daily_mean) / daily_std

if z_score > 3.0:  # More than 3 standard deviations
    query_news_api(entity)
```

**Why this matters:**
- News API has rate limits (free tier: 100 requests/day)
- Most topics are noise - this filters for actual trending stories
- Only spikes trigger verification

### 3. Persistence Check (120 Minutes)

A topic must maintain the suppression pattern for 2 hours:

```
Timeline:
┌────────────────────────────────────────────────────────────┐
│ T=0:    High Mastodon volume detected, Zero news articles │
│ T=30:   Still monitoring... pattern holding               │
│ T=60:   Still monitoring... pattern holding               │
│ T=120:  ⚠️ SUPPRESSION CONFIRMED                          │
│         Trigger framing analysis                           │
└────────────────────────────────────────────────────────────┘
```

**This prevents false positives:**
- Breaking stories take time to reach mainstream media
- Not every viral topic is newsworthy
- Only sustained patterns indicate potential suppression

### 4. Framing Analysis

When suppression is confirmed, Gemini 3 compares coverage:

**Prompt to AI:**
```
Mastodon Stream: "Police crackdown on peaceful protesters in downtown"
News API Results: "Traffic disruptions due to unauthorized gathering"

Are these the same event?
- suppression_score: Low (they're covering it)
- framing_delta: High (very different framing)
```

**Possible outcomes:**
1. **No Coverage** → `suppression_score: High`, `framing_delta: N/A`
2. **Different Framing** → `suppression_score: Low`, `framing_delta: High`
3. **Same Coverage** → `suppression_score: Low`, `framing_delta: Low`

## API Endpoints

### GET `/api/suppression/status`

Returns all entities currently being monitored:

**Response:**
```json
{
  "monitoring_count": 2,
  "entities": [
    {
      "entity": "Imran Khan",
      "duration_minutes": 145,
      "mastodon_volume": 87,
      "newsapi_volume": 0,
      "suppressed": true
    },
    {
      "entity": "OpenAI",
      "duration_minutes": 45,
      "mastodon_volume": 234,
      "newsapi_volume": 12,
      "suppressed": false
    }
  ]
}
```

### GET `/api/suppression/check/{entity}`

Manually trigger check for specific entity:

**Example:** `/api/suppression/check/Ukraine`

**Response (if triggered):**
```json
{
  "entity": "Ukraine",
  "status": "suppressed",
  "duration_minutes": 167,
  "suppressed": true,
  "mastodon_volume": 156,
  "newsapi_volume": 0,
  "framing_analysis": {
    "same_event": false,
    "suppression_score": "High",
    "framing_delta": "N/A",
    "analysis": "Mainstream media has zero coverage of this trending topic on social media."
  }
}
```

**Response (if not triggered):**
```json
{
  "entity": "Ukraine",
  "status": "not_triggered",
  "message": "Volume not anomalous (Z-score < 3σ)"
}
```

## Setup Instructions

### 1. Install Dependencies

```bash
pip install spacy newsapi-python scipy
python -m spacy download en_core_web_sm
```

### 2. Configure API Keys

Add to `backend/.env`:

```env
GEMINI_API_KEY=your_gemini_key
NEWS_API_KEY=your_newsapi_key
```

Get News API key: https://newsapi.org/ (free tier: 100 requests/day)

### 3. Integration in Stream

The system is automatically integrated into the real-time Mastodon stream. For every post:

1. Entities are extracted
2. Volume is tracked
3. If volume spikes (>3σ), News API is queried
4. If suppression pattern persists for 120 minutes, alert is raised

## Tunable Parameters

In `censorship_detector.py`:

```python
# Volume threshold for "high" Mastodon activity
is_mastodon_high = mastodon_volume > 10  # Default: 10 mentions/hour

# Persistence threshold
suppression_threshold_minutes = 120  # Default: 2 hours

# Z-score trigger
threshold_sigma = 3.0  # Default: 3 standard deviations

# Rolling window for statistics
window_hours = 24  # Default: 24-hour window
```

## Example Use Cases

### Case 1: Political Censorship

**Scenario:**
- Social media buzzing about politician arrest
- Mainstream news silent for 3+ hours

**Detection:**
```
[📊 Z-SCORE TRIGGER] 'Imran Khan' volume is >3σ. Checking News API...
[📰 NEWS API] Found 0 articles for 'Imran Khan'
[🔍 CENSORSHIP] Started monitoring 'Imran Khan' - High Mastodon, Zero News

... 2 hours later ...

[🚨 SUPPRESSED] 'Imran Khan' persisted for 120 minutes!
[🔬 FRAMING]: Mainstream media has zero coverage of this trending topic.
```

### Case 2: Framing Differences

**Scenario:**
- Mastodon: "Massive layoffs at tech company"
- News: "Strategic restructuring for efficiency"

**Detection:**
```
suppression_score: Low (they're covering it)
framing_delta: High ("layoffs" vs "restructuring")
analysis: "Same event but News API uses corporate-friendly language."
```

### Case 3: False Positive Avoidance

**Scenario:**
- Viral meme trending on Mastodon
- Not newsworthy for mainstream media

**Detection:**
```
[📊 Z-SCORE TRIGGER] 'Doge Meme' volume is >3σ
[📰 NEWS API] Found 0 articles
[🔍 CENSORSHIP] Started monitoring...

... 30 minutes later, volume drops ...

[✅ CLEARED] 'Doge Meme' no longer shows suppression pattern
(Monitoring stopped - was just viral content, not news)
```

## Limitations & Future Improvements

### Current Limitations

1. **News API Coverage**: Only English-language news
2. **Entity Extraction**: May miss context-specific slang or code words
3. **False Positives**: Viral non-news content may trigger monitoring
4. **Rate Limits**: News API free tier = 100 requests/day

### Planned Improvements

1. **Multi-source verification**: Add RSS feeds, YouTube trends
2. **Semantic similarity**: Use embeddings to match stories with different wording
3. **Historical suppression database**: Track patterns over time
4. **Geo-targeting**: Different news sources for different regions
5. **Front-end dashboard**: Real-time suppression monitoring UI

## Ethical Considerations

This tool is designed for transparency and accountability research. Use responsibly:

- ✅ Identify potential media blind spots
- ✅ Research framing differences
- ✅ Academic analysis of information flows
- ❌ Do not use for misinformation campaigns
- ❌ Do not harass journalists or outlets
- ❌ Always verify findings with multiple sources

## Technical Notes

### Thread Safety

- `VolumeTracker` uses `defaultdict` and `deque` (thread-safe for appends)
- Entity extraction runs in executor pool (thread-safe)
- News API calls are synchronous but run in executor

### Performance

- Entity extraction: ~50-100ms per post (spacy)
- Z-score calculation: <1ms (numpy)
- News API query: 200-500ms per entity
- Overall impact: Minimal (<5% CPU increase)

### Memory Usage

- Entity cache: Max 50 posts per entity
- Volume tracker: Max 1000 timestamps per entity
- Expected: <100MB for 1000 active entities

## References

- News API Documentation: https://newsapi.org/docs
- spacy NER: https://spacy.io/usage/linguistic-features#named-entities
- Z-Score (Statistical Anomaly Detection): https://en.wikipedia.org/wiki/Standard_score
