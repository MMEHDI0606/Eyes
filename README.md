# 👁️ Project EYES - The Sovereign Intelligence Terminal

**EYES** is a state-of-the-art **Adversarial Intelligence System** designed to pierce through algorithmic noise, detect censorship, and surface high-value geopolitical signals that are subdued or ignored by improved mainstream media.

Unlike traditional news aggregators, EYES operates on a **"Negative Filtering"** philosophy: it assumes the information space is polluted by default and aggressively purges noise to reveal the hidden signal.

## 核心 Core Philosophy: "The Ruthless OSINT Auditor"

1.  **Noise is the Enemy**: 99% of social media is "slop" (marketing, routine sports, lifestyle, tech hype). EYES identifies and incinerates this content immediately.
2.  **Silence is a Signal**: If a high-velocity event on the ground is NOT being reported by the mainstream media, it is a **Suppression Anomaly**.
3.  **Vitality Overrules**: Certain keywords ("War", "Crash", "Censored") are so critical they bypass all filters, ensuring no life-safety signal is ever lost.

---

## 🧠 System Architecture

The backend is powered by a **FastAPI** server running a complex multi-stage intelligence pipeline:

### 1. The Ingestion Layer (Status Stream)
- Connects to the **Mastodon Federation** (a decentralized, censorship-resistant network).
- Streams live statuses from thousands of independent journalists, researchers, and on-the-ground observers.

### 2. The Adversarial Noise Filter (`noise_filter.py`)
Before any analysis occurs, content must survive the **Ruthless Auditor**:
- **Gravity Killers**: Immediate drop for high-volume distractors like `#football`, `#gaming`, `Taylor Swift`, `iPhone v16`.
- **Categorical Purge**: Uses `categotical_negative_filter.json` to banish entire domains of irrelevance:
    - `Marketing`: "Sale", "Discount", "Buy now"
    - `Routine Sports`: "Check out this goal", "Match result"
    - `Commodity Tech`: "New update v2.0", "iOS 17"
    - `Routine Environment`: "Mild rain", "Traffic update"
- **Intelligence Schema Injection**: Dynamically loads **150+ high-value entities** from `intelligence_schema.json` (e.g., "Sudan", "Gaza", "Epstein", "Darfur").
- **The "So What?" Test**: Content with high engagement (Z-Score > 3) is *still* dropped if it lacks semantic intelligence value.
- **Contextual Override**: If a post is flagged as "Noise" (e.g., mentions "Crash") but contains a **Vital Keyword** (e.g., "Fatal", "Military"), it is forcefully **RETAINED** and re-tagged as `Security/Disaster`.

### 3. The Censorship Detector (`censorship_detector.py`)
The heart of the system. It compares **Social Velocity** against **Institutional Acknowledgement**.
- **Volume Tracker**: Real-time sliding window of entity mentions.
- **Z-Score Anomaly Detection**: Calculates statistical deviation. If an entity like "Protest in X" surges >3σ (Standard Deviations) above baseline...
- **The Discriminator**: ...it triggers a cross-check against **GDELT** (Global Database of Events, Language, and Tone) and **Google News RSS**.
- **Suppression Logic**:
    - **IF** Social Velocity > 3σ (High Viral Load)
    - **AND** Mainstream Volume == 0 (Institutional Silence)
    - **THEN** Verdict = `SUPPRESSION_DETECTED` (Inverted Discovery).
    - **Confidence Score**: Calculated based on silence duration, velocity intensity, and source credibility.

### 4. The Intelligence Engine (`main.py` + AI)
- **Gemini 1.5 Pro (Google DeepMind)** is used as the reasoning core.
- **Narrative Analysis**: Reads the "framing" of a story. Is it being dismissed? Is it "active measures"?
- **Shadow Signal Detection**: Identifies "Shadowbanned" content—posts with high reblog counts but zero algorithmic visibility (low impressions/velocity relative to engagement).
- **Impact Scoring**: Assigns a 1-10 priority score:
    - **1-3**: Noise/Low (Filtered)
    - **4-6**: Standard News
    - **7-9**: High Priority / Vital
    - **10**: **World-Changing / Breaking / Suppressed**

---

## 🛡️ Key Technologies

- **Backend**: Python, FastAPI, Uvicorn, AsyncIO.
- **AI/ML**: Google Gemini 1.5 Pro (Reasoning), Scikit-Learn (Anomaly Detection), Regex (Pattern Matching).
- **Data Sources**: Mastodon API (Social), GDELT Project (Global Events), Google News RSS (Mainstream Baseline).
- **Frontend**: React Native (Expo), TypeScript, Reanimated v3.
- **Design System**: "Sovereign UI" – a custom, dark-mode, glassmorphic design language inspired by military intelligence dashboards.

## 📂 Project Structure

```
/
├── backend/
│   ├── main.py                     # API Gateway & Intelligence Orchestrator
│   ├── censorship_detector.py      # Anomaly Detection & Suppression Logic
│   ├── noise_filter.py             # Adversarial Filtering Engine
│   ├── intelligence_schema.json    # The "Mind" (Entities, Domains, Triggers)
│   ├── categotical_negative_filter.json # The "Shield" (Noise Categories)
│   └── test_filters.py             # Ad-hoc Unit Testing Suite
├── frontend/
│   ├── app/(tabs)/intelligence.tsx # The Main Terminal UI
│   ├── components/                 # Sovereign UI Components (Orbs, Tickers)
│   └── constants/theme.ts          # Design System Tokens
└── PROJECT_STORY.md                # Evolution Log
```

## 🚀 Operational Workflow

1.  **Start the Brain**: `python backend/main.py`
    *   Initializes Neural connections.
    *   Locks onto Mastodon Federation.
    *   Loads Intelligence Schema.
    *   Spins up Background Monitors.
2.  **Launch the Interface**: `cd frontend && npx expo start`
    *   Connects to Localhost:8000.
    *   Renders the Sovereign Terminal.
3.  **Observe**:
    *   **Live Stream**: Filtered, high-signal intel.
    *   **Suppression Orb**: Pulsing indicator of current global censorship levels.
    *   **Shadow Signals**: "Hidden" stories surfaced by the algorithm.

## 🚨 Status Indicators

*   **GREEN (Standard)**: Routine monitoring. No anomalies.
*   **AMBER (Anomaly)**: Z-Score spike detected. Verifying against GDELT.
*   **RED (Suppression)**: Confirmed high-velocity event with ZERO mainstream coverage.
*   **PURPLE (Shadow)**: High-engagement content artificially limited by platform algorithms.

---
*Built for the signal. Against the noise.*
