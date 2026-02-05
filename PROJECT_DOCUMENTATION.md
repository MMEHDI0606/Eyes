# EYES: The AI-Powered Intelligence Terminal
**"Intelligence, Not Just Information."**

## Elevator Pitch
**Eyes** is a next-generation news intelligence interface that transforms the chaotic Mastodon "fediverse" into a clean, cinematic, and AI-curated intelligence stream. Unlike traditional RSS readers or social feeds, Eyes uses Google's latest **Gemini 3 Flash Preview** models to read, understand, categorize, and perform sentiment analysis on every single news item in real-time, giving you the clarity of an editor-in-chief in your pocket.

---

## 1. Executive Summary
**Eyes** separates signal from noise. It features a "Leader Oracle" predictive engine that simulates geopolitical outcomes and an "Intelligence Briefing" system that synthesizes hundreds of stories into a single executive summary.

---

## 2. Technology Stack

### **Frontend (The Terminal)**
- **Framework**: React Native (via Expo)
- **Visuals**: `expo-blur` (Glassmorphism), `react-native-reanimated` (Physics-based animations), `expo-linear-gradient`.
- **Navigation**: Custom "Floating Dock" tab bar.
- **Theme**: "Neon Obsidian" (High-contrast Dark Mode with Cyber Blue/Pink accents).
- **Typography**: `SpaceGrotesk` (Headlines) & `SpaceMono` (Data/Content).

### **Backend (The Brain)**
- **Runtime**: Python 3.10+
- **API Framework**: FastAPI (`uvicorn`)
- **AI Engine**: `google-genai` (Gemini 3 Flash Preview)
- **Data Source**: Mastodon API (`mastodon.py`) for decentralized journalist feeds.
- **Utilities**: `pydantic` (Data Validation).

---

## 3. Key Features

### **A. Cinematic Feed (The Loop)**
The main feed is not just a list; it is a visual experience.
- **Glass Cards**: Posts are presented in frosted glass containers with full-bleed background images if media is attached.
- **AI Categorization**: Every post is analyzed by Gemini to determine if it is *Tech, Politics, Sports, Science,* or *Business*. No more keyword regex.
- **Sentiment Engine**: A dedicated AI agent labels each story as **"BULLISH"** (Green), **"BEARISH"** (Red), or "Neutral".
- **Dynamic Glow**: Cards "breathe" with a neon glow if they are categorized as high-impact Tech/Cyber news.

### **B. The Oracle (Predictive Intelligence)**
Located in the *Intelligence* tab, the Oracle is a specialized AI agent designed for geopolitical simulation.
- **Function**: Users select a country (e.g., "Germany", "Japan").
- **Logic**: The AI analyzes current real-world trends and predicts the *immediate next move* of that nation's leader.
- **Output**: Returns a probabilistic forecast (e.g., "89% Probability of Chancellor Scholz announcing energy subsidies").

### **C. Daily Briefing**
- **Synthesis**: The backend fetches the last 50+ posts and condenses them into:
    1.  **Executive Summary**: A 3-sentence paragraph of the state of the world.
    2.  **Contradictions Map**: Identifies detailed conflicts (e.g., "Tech Sector: Layoffs vs Record R&D Spending").
    3.  **Key Topics**: Bullet points of what matters *right now*.

---

## 4. Architecture & Data Flow

```mermaid
graph TD
    User[📱 React Native App] -->|GET /feed| API[⚡ FastAPI Backend]
    API -->|Fetch Latest| Mastodon[🐘 Mastodon (Social Web)]
    Mastodon -->|Raw Data| API
    API -->|Text Content| Gemini[🧠 Google Gemini 3.0]
    Gemini -->|JSON: {Category, Sentiment}| API
    API -->|Enriched JSON| User
```

1.  **Ingestion**: Backend fetches latest posts from curated Mastodon instances (journalists, news bots).
2.  **Processing**: Content is cleaned (HTML stripped) and sent to Gemini.
3.  **Tagging**: Gemini returns a JSON object with categorization and sentiment.
4.  **Delivery**: Frontend receives the enriched object and renders the appropriate "Badge" and color theme.

---

## 5. Folder Structure

```
Eyes/
├── backend/
│   ├── main.py              # The Monolith: API, AI Logic, and Data Fetching
│   ├── venv/                # Python Virtual Environment
├── frontend/
│   ├── app/                 # Expo Router (File-based routing)
│   │   ├── (tabs)/          # Main Screens (index, intelligence, etc.)
│   │   └── _layout.tsx      # Root Layout & Providers
│   ├── components/          # UI Components
│   │   ├── GlassNewsCard.tsx # The hero component
│   │   ├── FloatingTabBar.tsx# Custom Navigation
│   │   └── KineticHeader.tsx # Scroll-reactive header
│   ├── constants/
│   │   ├── theme.ts         # Design Tokens (Colors, Fonts)
│   │   └── Config.ts        # API Endpoints
```

---

## 6. Setup & Installation

**Prerequisites**:
- Node.js & npm
- Python 3.10+
- Google Cloud API Key (Gemini)

**1. Start the Brain (Backend)**
```powershell
cd backend
# venv activation if needed
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**2. Start the Terminal (Frontend)**
```powershell
cd frontend
npx expo start --clear
# Press 'w' for Web or scan QR for Mobile
```
