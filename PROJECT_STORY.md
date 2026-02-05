# Project Story: EYES

## 💡 Inspiration
We are living in an era of **Information Overload**. The "Fediverse" (Mastodon, Bluesky) offers freedom, but it also offers chaos. I wanted to build something that felt less like a social media feed and more like an **Intelligence Terminal** from a sci-fi future—clean, curated, and silent until it has something important to say.

My goal was to answer one question: *"What if my news reader had an editor-in-chief built into it?"*

## 🛠️ How I Built It
I approached this project as a fusion of **Systems Design** and **AI Orchestration**.

1.  **The Spine (Backend)**: I chose **FastAPI** for its speed and async capabilities. It acts as the central nervous system, fetching raw data from Mastodon and passing it to the AI.
2.  **The Brain (Gemini)**: This is where the magic happens. I integrated **Google's Gemini 3.0 Flash** not just as a chatbot, but as a **classifier**.
    *   Instead of "Is this post positive?", I ask: *"Is this Bullish or Bearish?"*
    *   Instead of "What category is this?", I ask: *"Is this High-Impact Tech or just Noise?"*
3.  **The Face (Frontend)**: I used **React Native (Expo)** with `react-native-reanimated` to create a "glassmorphic" interface. I didn't want standard flat cards; I wanted "living" UI elements that glow when the content is hot.

## 😤 Challenges Faced
Building "Eyes" was a battle against entropy and limits.

*   **The Rate Limit Wall (429 Errors)**:
    *   *The Problem*: Giving every single post to an AI Model is expensive and hitting the API rate limits immediately.
    *   *The Solution*: I had to implement graceful degradation. If the Oracle is "overwhelemed" (Rate Limited), the system falls back to a "General" state rather than crashing. I learned to treat AI availability as a volatile resource.
*   **The Dependency Hell**:
    *   I initially tried to use `googletrans` for translation, but it conflicted with the server's HTTP/2 stack, causing constant 500 errors.
    *   *The Fix*: I ruthlessly cut the feature. "Perfection is achieved not when there is nothing more to add, but when there is nothing left to take away."
*   **The "Ghost" Variable**:
    *   During a major refactor from "Keyword Search" to "AI Search", I left a single variable (`model`) undefined in a fallback function. It took a full debugging session to realize that my "safety net" code was actually the thing crashing the app!

## 🧠 What I Learned
1.  **Small Models are fast**: For real-time classification, `Flash` models are superior to `Pro` models. Latency is a feature.
2.  **AI as Middleware**: The most powerful use of LLMs isn't "chatting" with them; it's using them as invisible functions ($f(text) \rightarrow json$) inside your code.
3.  **Aesthetics Matter**: A "Cyber" theme isn't just decoration; it changes how users perceive the data. Dark mode + Neon indicates "Urgency" and "Future".

---
*Built with React Native, Python, and Gemini 3.0.*
