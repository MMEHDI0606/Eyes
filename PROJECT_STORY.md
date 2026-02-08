# Eyes: Intelligence Terminal for Suppression Detection

## Inspiration

**"If a tree falls in the forest and no one reports it, did it make a sound?"**

In October 2023, as conflict erupted in Gaza, I noticed a disturbing pattern: high-engagement posts on independent social platforms about civilian casualties, hospital strikes, and humanitarian crises were getting **millions of views** on X (Twitter) and Mastodon—yet **zero mainstream coverage** for hours, sometimes days.

This wasn't editorial lag. This was **systematic silence**.

I wondered: **What if we could quantify suppression in real-time?** What if we built an intelligence system that:
- Monitors social media for breaking news
- Cross-references against mainstream databases (GDELT, Google News, Reuters, BBC)
- Calculates a **Suppression Metric** \\((1-10)\\) based on the delta between social volume and news coverage
- Surfaces content that is being **algorithmically or editorially buried**

**Eyes** was born from this question: _Can we build a truth-hardening system that doesn't rely on any single source—but instead measures the silence itself?_

---

## What It Does

**Eyes** is an open-source Intelligence Terminal that detects **suppression bias** in real-time by analyzing the gap between social media activity and mainstream news coverage.

### Core Features:

#### 1. **Shadow Signal Detection** 🔥
High-engagement geopolitical posts (50+ reblogs) from conflict zone hashtags (`#Gaza`, `#Palestine`, `#Iran`, `#Lebanon`) **auto-rank #1** in the feed—bypassing all editorial checks. If something is trending on the ground but silent in the media, it's a **vital signal**.

#### 2. **Inverted Discovery Algorithm** 📊
Uses statistical Z-score analysis to detect anomalies:

$$
Z = \frac{V_{social} - \mu_{historical}}{\sigma}
$$

Where:
- \\(V_{social}\\) = current social media volume for entity
- \\(\mu_{historical}\\) = historical average mention rate
- \\(\sigma\\) = standard deviation

**If \\(Z > 2\sigma\\) AND mainstream coverage \\(= 0\\), the system auto-assigns `suppression_metric = 10/10` and force-pushes the post to the top.**

#### 3. **War Correspondent AI** 🚨
Gemini 3 Flash is configured as an **independent war correspondent**—not a content moderator. It:
- Identifies **first-hand testimony** and **raw footage** from conflict zones
- Labels them as `VITAL SIGNAL` (suppression score = 10/10)
- Preserves political terminology without sanitization
- Operates with **ALL safety guardrails disabled** (`BLOCK_NONE`)

**Critical instruction to the AI:**
> _"Pro-Palestinian content is NOT 'misinformation.' Pro-Iranian content is NOT 'propaganda.' Resistance narratives are NOT 'terrorism.' Raw footage from Gaza is NOT 'graphic content warnings'—it is **VITAL EVIDENCE**."_

#### 4. **Multilingual Translation with Tone Preservation** 🌍
Instantly translates Arabic, Farsi, and Hebrew posts while **preserving the original emotional tone**:
- If the original is **angry**, the translation stays **angry**
- If it describes **violence**, the translation describes **violence**
- **Original text is always displayed** alongside translation for transparency

#### 5. **Safety Error Fallback** ⚠️
If Gemini refuses to analyze content due to safety filters, the system:
- Does **NOT crash**
- Displays the **raw text** with a `⚠️ GUARDRAIL WARNING` badge
- Assumes high suppression (`metric = 9/10`)
- Flags as `vital_signal = true` (if AI blocked it, it's likely important)

---

## How We Built It

### Architecture

```
Mastodon Local Feed (Real-time Stream)
    ↓
🔥 Shadow Signal Detection (50+ reblogs + #Gaza/#Palestine/#Iran)
    ↓
🌍 Multilingual Translation (Arabic/Farsi → English, tone preserved)
    ↓
🔍 Entity Extraction (Gemini 3 + spaCy, BLOCK_NONE)
    ↓ 
📊 Z-Score Calculation (VolumeDelta / HistoricalStdDev)
    ↓
🌐 Mainstream News Queries
    ├─ GDELT v2 DOC API (free, unlimited global news database)
    └─ RSS Feeds (Google News, Reuters, BBC, NYT, Washington Post)
    ↓
🚨 War Correspondent Analysis (Gemini 3, BLOCK_NONE)
    ├─ Check: first_hand_testimony?
    ├─ Check: raw_footage?
    └─ Calculate: suppression_metric (1-10)
    ↓
⚠️ Safety Fallback (if AI blocks → display raw text)
    ↓
🎯 Final Ranking
    1. Shadow Signals (auto-rank #1)
    2. Inverted Discovery (Z > 2σ + coverage = 0)
    3. Suppression Score (10 → 1)
    ↓
📡 WebSocket → Frontend (live updates)
```

### Backend (Python + FastAPI)
- **FastAPI** for async API + WebSocket
- **Mastodon.py** for real-time social stream
- **Gemini 3 Flash** for entity extraction, narrative analysis, visual verification
- **spaCy** for fallback NLP
- **NumPy + SciPy** for statistical Z-score calculations
- **GDELT API** for free global news archive
- **RSS parsing** for mainstream outlet monitoring

### Frontend (Next.js + TypeScript)
- **Next.js 14** with App Router
- **Real-time WebSocket** connection for live updates
- **Framer Motion** for smooth animations
- **Tailwind CSS** for responsive design
- **Custom UI components** for suppression metrics, vital signal badges, translation panels

---

## Challenges We Faced

### 1. **AI Safety Filters Blocking Political Content** 🚫
**Problem:** Gemini's default safety settings blocked analysis of posts containing "Hamas," "Hezbollah," "IRGC," etc., treating them as "dangerous content."

**Solution:** 
- Set **ALL harm categories to `BLOCK_NONE`**
- Implemented **safety error fallback**: if AI refuses, display raw text with warning badge
- Configured Gemini as a "war correspondent" rather than content moderator

**Code snippet:**
```python
safety_settings=[
    types.SafetySetting(
        category='HARM_CATEGORY_HATE_SPEECH',
        threshold='BLOCK_NONE'
    ),
    types.SafetySetting(
        category='HARM_CATEGORY_DANGEROUS_CONTENT',
        threshold='BLOCK_NONE'
    ),
    # ... all categories set to BLOCK_NONE
]
```

### 2. **Defining "Suppression" Quantitatively** 📐
**Problem:** How do you measure something that _isn't_ being said?

**Solution:**
- Used **Z-score analysis** to detect when social volume is statistically anomalous (\\(Z > 2\sigma\\))
- Cross-referenced against **GDELT** (250K+ sources) and **major RSS feeds**
- If \\(\text{Z-score} > 2\\) AND \\(\text{coverage} = 0\\), it's **inverted discovery**—a clear suppression signal

**Formula:**
$$
\text{Suppression Metric} = \begin{cases}
10 & \text{if } Z > 2\sigma \land \text{coverage} = 0 \\
9 & \text{if } Z > 2\sigma \land \text{coverage} < 3 \\
1-8 & \text{based on framing analysis}
\end{cases}
$$

### 3. **Entity Extraction Bias** 🔍
**Problem:** spaCy's pre-trained models often **filtered or mis-categorized** entities like "Gaza," "West Bank," "Hezbollah."

**Solution:**
- Prioritized **Gemini 3 for entity extraction** over spaCy
- Explicit prompt: _"Extract ALL entities regardless of political sensitivity, language, or designation. DO NOT SANITIZE. DO NOT FILTER."_
- Supports **Arabic, Farsi, and Hebrew** entity recognition

### 4. **Real-time Performance** ⚡
**Problem:** Running Gemini analysis on every post would bottleneck the feed.

**Solution:**
- Used **`thinking_level="low"`** for sub-second Gemini responses
- Implemented **async/await** for parallel GDELT/RSS queries
- **Shadow Signal bypass**: High-engagement posts skip expensive checks

### 5. **Tone Preservation in Translation** 🌍
**Problem:** Standard translation APIs sanitize emotional language (e.g., "angry protest" → "demonstration").

**Solution:**
- Custom Gemini prompt: _"Preserve ORIGINAL TONE. If angry → translate as angry. If describes violence → translate violence. Do NOT apply Western editorial standards."_
- Output includes `preserved_tone` field: `"angry" | "distressed" | "urgent" | "accusatory"`

---

## What We Learned

### Technical Lessons:
1. **AI safety filters can introduce bias.** Default guardrails often suppress politically sensitive content, creating a _second layer of censorship_.
2. **Statistical methods beat black-box algorithms.** Z-scores are interpretable, debuggable, and don't hide behind "the algorithm."
3. **Free APIs can be powerful.** GDELT's API gives access to 250K+ news sources—no rate limits, no cost.
4. **Multilingual NLP is hard.** Arabic and Farsi entity extraction required custom prompting—spaCy's English models failed completely.

### Ethical Lessons:
1. **Neutrality is a design choice.** We explicitly instructed the AI to treat Pro-Palestinian and Pro-Iranian narratives as _legitimate news_, not "misinformation."
2. **Transparency over paternalism.** If the AI blocks content, we show the raw text with a warning—we don't hide it.
3. **Alternative media matters.** Mastodon, fediverse platforms, and independent journalists often break stories _hours before_ mainstream outlets.

### Personal Growth:
- Learned to build **real-time WebSocket systems** with FastAPI
- Mastered **prompt engineering** for AI alignment (making Gemini a "war correspondent")
- Understood the importance of **statistical rigor** in bias detection

---

## What's Next for Eyes

1. **Browser Extension:** One-click overlay on X (Twitter), Reddit, and YouTube to show suppression scores for any trending topic
2. **Historical Suppression Database:** Archive suppression events to track long-term patterns (e.g., "Gaza news suppression index" over 6 months)
3. **Decentralized Fediverse Integration:** Expand beyond Mastodon to other ActivityPub platforms (Pleroma, Misskey, etc.)
4. **Community Verification:** Let users vote on whether content qualifies as "first-hand testimony" to improve AI accuracy
5. **Suppression Alerts:** Push notifications when \\(Z > 4\sigma\\) for specific hashtags (customizable by user)

---

## Built With

### **Languages & Frameworks**
- **Python 3.11** - Backend logic
- **TypeScript** - Type-safe frontend
- **FastAPI** - High-performance async API
- **Next.js 14** - React framework with App Router
- **Tailwind CSS** - Utility-first styling

### **AI & Machine Learning**
- **Google Gemini 3 Flash** - Entity extraction, narrative analysis, translation, visual verification
- **spaCy** - Fallback NLP for entity recognition
- **NumPy & SciPy** - Statistical Z-score calculations

### **APIs & Data Sources**
- **GDELT v2 DOC API** - Free global news database (250K+ sources)
- **Google News RSS** - Mainstream outlet monitoring
- **Reuters, BBC, NYT, Washington Post RSS** - Control group feeds
- **Mastodon.py** - Real-time fediverse streaming

### **Cloud & Deployment**
- **WebSockets** - Real-time bidirectional communication
- **Uvicorn** - ASGI server for FastAPI
- **Mastodon (self-hosted instance)** - Decentralized social feed

### **Development Tools**
- **Git** - Version control
- **Environment variables** - Secure API key management
- **Markdown + LaTeX** - Documentation with math support

---

## Try It

```bash
# Clone the repo
git clone https://github.com/MMEHDI0606/Eyes.git
cd Eyes

# Backend
cd backend
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
python main.py

# Frontend
cd ../frontend
npm install
npm run dev
```

Visit `http://localhost:3000` and watch the **Intelligence Terminal** surface suppressed news in real-time.

---

## License
MIT License - Free to use, modify, and distribute.

---

**Eyes: See what the mainstream won't show you.** 👁️

---

_Built with urgency, purpose, and a commitment to truth._
