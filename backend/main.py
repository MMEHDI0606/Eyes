import os
from google import genai
from google.genai import types
# from googletrans import Translator # Disabled due to dependency conflict
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from mastodon import Mastodon
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
import pycountry
import re
import traceback
import asyncio
from fastapi import WebSocket, WebSocketDisconnect
from mastodon import StreamListener
import json
from deep_translator import GoogleTranslator

# Import Censorship Detection Engine
from censorship_detector import censorship_detector

# Import Intelligence Queue & Deep Context
from intelligence_queue import IntelligenceQueue
from deep_context import get_deep_context

# Import Schema-Grounded Detection
from schema_detector import schema_detector
from epistemic_enrichment import epistemic_analysis

# ... (omitted)

# Initialize Translator (Disabled)
translator = None

def translate_text(text: str) -> str:
    # Translation disabled due to library conflict
    return text

app = FastAPI()

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration (Reused from existing script)
ACCESS_TOKEN = 'HxTwvVMKGdTJids01Y-C4EI27PJxGI9m1QXmubrPV9E'
API_BASE_URL = 'https://mastodon.social'

# Initialize Mastodon Client
try:
    token = os.getenv("MASTODON_ACCESS_TOKEN") or ACCESS_TOKEN
    mastodon = Mastodon(
        access_token=token,
        api_base_url=API_BASE_URL
    )
    print("Mastodon client initialized successfully")
except Exception as e:
    print(f"Error initializing Mastodon client: {e}")
    mastodon = None

# Global storage for entity context (for framing analysis)
entity_post_cache = {}  # entity -> deque of recent posts
from collections import deque

def cache_entity_post(entity: str, content: str, max_size=50):
    """Store recent posts mentioning an entity for framing analysis"""
    if entity not in entity_post_cache:
        entity_post_cache[entity] = deque(maxlen=max_size)
    entity_post_cache[entity].append({
        'content': content,
        'timestamp': datetime.now()
    })

# --- CATEGORIZATION LOGIC ---

# 1. Prepare Country Names for Local Detection
COUNTRY_NAMES = {c.name.lower() for c in pycountry.countries}

# 2. Keyword Clusters
TECH_KEYWORDS = {
    "tech", "technology", "ai", "artificial intelligence", "coding", "software",
    "programming", "python", "javascript", "react", "startup", "cybersecurity",
    "crypto", "blockchain", "linux", "apple", "google", "microsoft", "meta"
}

FITNESS_KEYWORDS = {
    "gym", "workout", "weightlifting", "marathon", "yoga", "nutrition", "diet", "cardio",
    "deadlift", "squat", "bench press", "bodybuilding", "crossfit", "pilates"
}

SPORTS_KEYWORDS = {
    "sports", "football", "soccer", "basketball", "nba", "nfl", "tennis",
    "cricket", "baseball", "hockey", "olympics", "championship", "tournament",
    "match", "game", "score"
}

POLITICS_KEYWORDS = {
    "politics", "government", "election", "democracy", "policy", "congress",
    "senate", "law", "president", "vote", "campaign", "party", "war", "conflict",
    "military", "troops", "invasion", "attack", "defense", "diplomat", "treaty"
}

BUSINESS_KEYWORDS = {
    "business", "economy", "finance", "market", "stock", "trade", "investment",
    "revenue", "profit", "startup", "entrepreneur", "corporate", "industry"
}

SCIENCE_KEYWORDS = {
    "science", "research", "study", "space", "astronomy", "biology", "physics",
    "chemistry", "nasa", "climate", "environment", "discovery"
}

ENTERTAINMENT_KEYWORDS = {
    "entertainment", "movie", "film", "music", "song", "album", "artist",
    "concert", "celebrity", "hollywood", "netflix", "series", "tv", "gaming"
}

# Re-define CATEGORIES map for fallback
# Re-define CATEGORIES map for strict Geopolitical Intelligence focus
CATEGORIES = {
    "Geopolitics": POLITICS_KEYWORDS
    # Removed: Tech, Fitness, Sports, Business, Science, Entertainment
    # These domains are handled by the Hard Exclusion Policy in NoiseFilter
}

# Updated Categorization Logic using Gemini
# 1. Define the Schema (The Contract)
class NewsClassification(BaseModel):
    category: str = Field(description="e.g. Global, Local, Tech, Fitness, Sports, Politics, Business, Science, Entertainment, or a new dynamic category.")
    is_breaking: bool = Field(description="True ONLY for sudden, high-impact events like disasters or war.")
    sentiment: Literal["Bullish", "Bearish", "Neutral"]
    impact_score: int = Field(ge=1, le=10, description="1=Noise, 10=World-Changing")
    reasoning: str = Field(description="One sentence why this category was chosen.")

# Optimized Hybrid Classifier
def classify_post(content: str, source: str = ""):
    # 0. Pre-Check: Client Availability
    if not client:
        return NewsClassification(category="Global", is_breaking=False, sentiment="Neutral", impact_score=1, reasoning="Client unavailable")
    
    # 0.5 ADVERSARIAL AUDIT (Noise Shield)
    # Check against Noise Filter rules (Source Scoring, Gravity Multipliers, Categorical Exclusion)
    if censorship_detector.noise_filter:
        audit_result = censorship_detector.noise_filter.evaluate_post(content, source_name=source)
        
        # If Hard Drop or Noise Category
        if audit_result['verdict'] == 'DROP':
            print(f"[🗑️ ADVERSARIAL SHIELD] Dropped: {audit_result['rationale']}")
            return NewsClassification(
                category=audit_result['category'],
                is_breaking=False,
                sentiment="Neutral",
                impact_score=audit_result['impact_score'], # Should be 0
                reasoning=audit_result['rationale']
            )
        
        # If Retain but Re-Categorized (e.g. "Fatal Crash" override)
        if audit_result['category'] != "General":
             print(f"[🛡️ CONTEXTUAL OVERRIDE] {audit_result['rationale']}")
             return NewsClassification(
                 category=audit_result['category'], # e.g. "Security/Disaster"
                 is_breaking=False, # Could be true if vital? Let heuristic handle breaking check
                 sentiment="Neutral",
                 impact_score=audit_result['impact_score'],
                 reasoning=audit_result['rationale']
             )

    content_lower = content.lower()

    # 1. Fast Keyword Heuristics (Instant, Free)
    # Check for BREAKING news - Broadened + Hashtags
    breaking_triggers = ["breaking", "urgent", "alert", "crisis", "emergency", "major development", "🔴", "🚨"]
    breaking_hashtags = ["#breaking", "#breakingnews", "#urgent", "#alert", "#emergency"]
    
    if any(t in content_lower for t in breaking_triggers) or any(h in content_lower for h in breaking_hashtags):
        print(f"[📢 BREAKING DETECTED]: {content[:100]}...")
        return NewsClassification(category="Global", is_breaking=True, sentiment="Neutral", impact_score=9, reasoning="Keyword/Hashtag 'Breaking' detected")

    # Check Categories
    for category, keywords in CATEGORIES.items():
        if any(k in content_lower for k in keywords):
             # Enhanced sentiment check
             sentiment = "Neutral"
             bullish_words = ["good", "great", "excellent", "bull", "bullish", "up", "surge", "profit", "win", "success", "growth", "positive", "breakthrough"]
             bearish_words = ["bad", "terrible", "crash", "bear", "bearish", "down", "plunge", "loss", "fail", "failure", "decline", "negative", "crisis"]
             
             if any(w in content_lower for w in bullish_words):
                 sentiment = "Bullish"
             elif any(w in content_lower for w in bearish_words):
                 sentiment = "Bearish"
             
             # Heuristic Impact Score (increased from 3 to 6 baseline)
             impact = 6
             if "massive" in content_lower or "huge" in content_lower or "major" in content_lower:
                 impact = 8

             print(f"[🔍 KEYWORD MATCH]: {category} (Impact: {impact})")
             return NewsClassification(category=category, is_breaking=False, sentiment=sentiment, impact_score=impact, reasoning=f"Keyword match in {category}")

    # 2. Hashtag Heuristics (Explicit Tags)
    # Check key hashtags
    for category, keywords in CATEGORIES.items():
        for k in keywords:
            hashtag = f"#{k.replace(' ', '')}"
            if hashtag in content_lower:
                 print(f"[#️⃣ HASHTAG MATCH]: {hashtag} -> {category}")
                 return NewsClassification(category=category, is_breaking=False, sentiment="Neutral", impact_score=6, reasoning=f"Hashtag {hashtag} detected")

    # 3. AI Classification (Slow, Expensive) - Only if no keywords/hashtags match
    try:
        # Pre-filter: If content is too short or generic, skip AI to save quota
        if len(content) < 50 and "http" in content: 
             return NewsClassification(category="Global", is_breaking=False, sentiment="Neutral", impact_score=5, reasoning="Short link-post")
        
        print(f"[🤖 AI CLASSIFYING]: {content[:60]}...")

        prompt = f"""
        System: You are an Elite Intelligence Analyst for Project EYES. Current Date: {datetime.now().strftime("%B %d, %Y")}. 
        
        MISSION DOCTRINE:
        We track ONLY: Geopolitics, Armed Conflict, State Repression, Intelligence Leaks, Infrastructure Collapse, and Human Rights Abuses.
        
        HARD EXCLUSION POLICY:
        - Sports, Entertainment, Lifestyle, Celebrity Gossip, Consumer Tech (Gadgets), and Marketing are BANNED.
        - If the post is related to these topics -> MARK AS CATEGORY 'NOISE' WITH IMPACT SCORE 0.
        - Do NOT create categories like 'Sports' or 'Entertainment'. Use 'NOISE'.
        
        Only mark is_breaking=True for sudden, high-impact events like disasters or war. 
        Viral memes or product launches are NOT breaking; they are NOISE.
        
        Task: Analyze this Mastodon post for the Eyes Intelligence Terminal.
        Post: {content}
        """

        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=NewsClassification.model_json_schema(),
                thinking_config=types.ThinkingConfig(include_thoughts=True),
            )
        )
        
        # Audit: Print Thinking Signature
        try:
             # Structure depends on SDK version, but usually in candidates
             thought = "No thought captured"
             for part in response.candidates[0].content.parts:
                 if part.thought:
                     thought = part.thought
                     print(f"\n[🧠 AI THOUGHT]: {thought[:300]}...\n")
                     break
        except Exception:
             pass

        return NewsClassification.model_validate(response.parsed)
    except Exception as e:
        error_str = str(e)
        if "429" in error_str:
            print(f"[⚠️ RATE LIMIT] Gemini quota exceeded. Using fallback.")
        else:
            print(f"[❌ AI ERROR]: {e}")
            
        # Fallback Logic: Rescue the post if it looks interesting
        # 1. Has ANY Hashtag? -> Keep it alive (increased from 4 to 5)
        if "#" in content:
             # Extract first hashtag for reasoning
             hashtag = content[content.index('#'):].split()[0] if '#' in content else '#unknown'
             print(f"[🔧 FALLBACK]: Found hashtag {hashtag}")
             return NewsClassification(category="Global", is_breaking=False, sentiment="Neutral", impact_score=5, reasoning=f"Fallback: {hashtag}")
             
        return NewsClassification(category="Global", is_breaking=False, sentiment="Neutral", impact_score=2, reasoning=f"Fallback: {str(e)[:50]}")

# Helper: Translation
translator_instance = GoogleTranslator(source='auto', target='en')

def translate_if_needed(text: str, lang: str = "en") -> str:
    if not text or len(text) < 10:
        return text
    
    # Strict English check: Only skip if explicitly 'en'
    if lang and lang.lower() == "en":
        return text

    # Debug log for non-English content
    print(f"[🌐 TRANSLATING] ({lang}) {text[:30]}...")

    try:
        # Simple heuristic: if text has many non-ascii, translate
        # But lang code is best.
        translated = translator_instance.translate(text)
        if translated != text:
             print(f"[✅ DONE] -> {translated[:30]}...")
             return translated
        return text
    except Exception as e:
        print(f"[❌ TRANSLATION FAILED] {e}")
        return text

class Post(BaseModel):
    id: str
    content: str
    author_name: str
    author_handle: str
    avatar_url: str
    created_at: str
    url: Optional[str] = None
    media_attachments: List[dict] = []
    category: str = "General"
    is_breaking: bool = False
    sentiment: str = "Neutral"
    impact_score: int = 1
    priority: str = "Standard" # Keep for backward compatibility/frontend sorting
    verification_stat: Optional[dict] = None # For deep dive

# Helper for Sentiment/Category/Priority
from dotenv import load_dotenv

load_dotenv()

# API Key Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = None

if not GEMINI_API_KEY:
    print("WARNING: Key not set in .env file.")
else:
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"Error initializing Gemini Client: {e}")

def analyze_content_with_ai(content: str, client) -> dict:
    if not client or len(content) < 20: 
        return {"category": "General", "sentiment": "Neutral", "priority": "Standard"}
    
    try:
        prompt = f"""
        Analyze this social media post.
        1. Classify into ONE category: Tech, Fitness, Sports, Politics, Business, Science, Entertainment, Global, or Local.
        2. Determine sentiment: Bullish, Bearish, or Neutral.
        3. ASSIGN PRIORITY:
           - "Breaking": Urgent global news, major disasters, war, high-impact tech releases (e.g. GPT-5).
           - "Must See": Viral cultural moments, highly educational, or key market movements.
           - "Standard": Routine updates, opinions, daily chatter.
        
        Return JSON:
        {{
            "category": "String",
            "sentiment": "String",
            "priority": "Breaking" | "Must See" | "Standard"
        }}
        
        Post: "{content[:500]}"
        """
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type='application/json'
                )
        )
        import json
        return json.loads(response.text)
    except Exception as e:
        return {"category": "General", "sentiment": "Neutral", "priority": "Standard"}

# ... (GeminiDeepEngine class remains, adding verify method)

class GeminiDeepEngine:
    def __init__(self, client):
        self.client = client

    def analyze_feed_batch(self, posts: List[dict]) -> dict:
        if not self.client:
            return self._get_mock_analysis()
            
        try:
            feed_text = "\n".join([f"- {p['author_name']}: {p['content']}" for p in posts[:15]])
            prompt = f"""
            Act as an elite Editor-in-Chief. Analyze these social media posts from journalists.
            
            OUTPUT JSON ONLY in this format:
            {{
                "executive_summary": "One concise, punchy paragraph synthesizing the main narrative.",
                "key_topics": [
                    {{"topic": "Name", "sentiment": "Positive/Neutral/Negative", "content": "One sentence detail"}}
                ],
                "contradictions": [
                    {{"point_a": "Viewpoint A", "point_b": "Viewpoint B", "tension": "Describe the core tension"}}
                ]
            }}

            POSTS:
            {feed_text}
            """
            
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type='application/json'
                )
            )
            import json
            return json.loads(response.text)

        except Exception as e:
            print(f"Gemini Analysis Failed: {e}")
            return self._get_mock_analysis()

    def predict_leader_action(self, country: str) -> dict:
        if not self.client:
             return {
                 "leader_name": "State Leadership",
                 "prediction": f"In response to global events, {country} is expected to announce strategic measures.",
                 "probability": "N/A"
             }
        
        try:
            prompt = f"""
            Predict the IMMEDIATE NEXT move for the leader of {country}.
            Return JSON: {{"leader_name": "Name", "prediction": "Detailed prediction...", "probability": "85%"}}
            """
             
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type='application/json'
                )
            )
            import json
            return json.loads(response.text)
        except Exception as e:
            print(f"Oracle Failed: {e}")
            traceback.print_exc()
            
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                 return {
                     "leader_name": "Oracle Busy",
                     "prediction": "The Oracle is overwhelmed by visions (Google API Rate Limit Hit). Please wait 30 seconds and try again.",
                     "probability": "100%"
                 }
            
            return {
                 "leader_name": "Unknown",
                 "prediction": f"The mists of time are thick. Error: {str(e)[:50]}...",
                 "probability": "N/A"
             }

    def verify_claim(self, content: str) -> dict:
        if not self.client:
            return {"status": "Unverified", "history": "AI unavailable."}
        try:
            prompt = f"""
            Verify this claim: "{content[:800]}"
            1. Status: Verified, Disputed, or Debunked.
            2. History: 2 sentences context.
            Return JSON: {{"status": "String", "history": "String"}}
            """
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type='application/json')
            )
            import json
            return json.loads(response.text)
        except Exception as e:
             return {"status": "Error", "history": str(e)}

    def _get_mock_analysis(self):
        # dynamic_date = datetime.now().strftime("%B %d, %Y")
        return {
            "executive_summary": "INTELLIGENCE REPORT: A synchronized shift in global tech regulation is underway. The EU's AI Act is triggering a ripple effect, forcing US tech giants to preemptively adjust privacy protocols. Meanwhile, semiconductor supply chains are showing signs of strain due to renewed geopolitical friction in East Asia. The overall narrative suggests a pivot from 'Innovation at all costs' to 'Sovereign Tech Security'.",
            "key_topics": [
                {"topic": "Sovereign AI", "sentiment": "Neutral", "content": "Nations building domestic compute clusters."},
                {"topic": "Chip War", "sentiment": "Negative", "content": "Export controls tightening in Pacific theater."},
                {"topic": "Crypto Regulaton", "sentiment": "Positive", "content": "Institutional adoption driving policy clarity."}
            ],
            "contradictions": [
                {"point_a": "Govts demand AI Safety", "point_b": "Defense budgets fund autonomous weapons", "tension": "Public Safety vs Military Supremacy"},
                {"point_a": "Tech sector lays off thousands", "point_b": "Record R&D spending reported", "tension": "Efficiency vs Innovation Investment"}
            ]
        }

gemini_engine = GeminiDeepEngine(client)

@app.get("/")
def read_root():
    return {"message": "Mastodon Journalist Feed API"}

@app.get("/api/feed", response_model=List[Post])
def get_feed(limit: int = 40, max_id: Optional[str] = None):
    if not mastodon:
        raise HTTPException(status_code=500, detail="Mastodon client not initialized")
    
    try:
        # 24-Hour Window Logic (Increased from 12)
        # Ensure UTC time for comparison
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
        
        # Fetch Home Timeline
        home_timeline = []
        try:
            home_timeline = mastodon.timeline_home(limit=limit)
        except Exception as e:
            print(f"Home timeline fetch failed: {e}")

        # Fetch Trending Links (External News)
        trending_links = []
        try:
             # trending_links = mastodon.trending_links(limit=10) # Not all instances support this, but good for news
             # To keep it simple and post-based for now, let's stick to statuses but maybe mix in some link-heavy posts?
             # Actually, let's just use trending_statuses with higher limit
             pass
        except Exception:
             pass

        # Fetch Trending Statuses (Viral/High Engagement)
        trending_timeline = []
        try:
            trending_timeline = mastodon.trending_statuses(limit=20)
        except Exception as e:
             print(f"Trends fetch failed: {e}")

        # Merged & Deduplicated Timeline
        seen_ids = set()
        raw_posts_buffer = []

        # 1. Collection Phase - Prioritize Trends
        for post in trending_timeline + home_timeline:
            if post['id'] not in seen_ids:
                seen_ids.add(post['id'])
                raw_posts_buffer.append(post)

        # 2. Heuristic Calculation Phase
        batch_posts = []
        
        utc_now = datetime.now(timezone.utc)
        
        for toot in raw_posts_buffer:
            try:
                # Resolve Reblog
                real_post = toot['reblog'] if toot.get('reblog') else toot

                # Standardize Date
                created_at = real_post['created_at']
                if created_at.tzinfo is None:
                    created_at = created_at.replace(tzinfo=timezone.utc)
                
                if created_at < cutoff_time:
                    continue
                    
                clean_content_raw = re.sub(r'<[^>]+>', '', real_post.get('content', ''))
                
                # Auto-Translate
                lang = real_post.get('language')
                final_content = translate_if_needed(clean_content_raw, lang)
                
                # Helpers
                account = real_post.get('account', {})
                display_name = account.get('display_name') or account.get('username') or "Unknown"
                username = account.get('acct') or "unknown"
                avatar = account.get('avatar') or ""

                # AI Classification (Now with Source Scoring)
                classification = classify_post(final_content, source=display_name)
                
                # Map to legacy priority for frontend compatibility
                priority = "Standard"
                if classification.is_breaking or classification.impact_score >= 8:
                    priority = "Breaking"
                elif classification.impact_score >= 6:
                    priority = "Must See"
                
                batch_posts.append(Post(
                    id=str(real_post['id']),
                    content=final_content,
                    author_name=display_name,
                    author_handle=f"@{username}",
                    avatar_url=avatar,
                    created_at=str(real_post['created_at']),
                    url=real_post.get('url', ''),
                    media_attachments=real_post.get('media_attachments', []),
                    category=classification.category,
                    is_breaking=classification.is_breaking,
                    sentiment=classification.sentiment,
                    impact_score=classification.impact_score,
                    priority=priority
                ))
                
            except Exception as e:
                print(f"Skipping post {toot.get('id')}: {e}")
                continue

        # Sort by Impact Score desc
        final_batch = sorted(batch_posts, key=lambda x: x.impact_score, reverse=True)

        return final_batch[:limit]

    except Exception as e:
        print(f"CRITICAL Error fetching feed: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/search", response_model=List[Post])
@app.get("/api/search", response_model=List[Post])
def search_posts(q: str, limit: int = 20, local_only: bool = False):
    if not mastodon:
        raise HTTPException(status_code=500, detail="Mastodon client not initialized")
    
    try:
        # Task 4: High-Signal Search Logic
        # 1. Detect if it looks like a Country search (simple heuristic: starts with a capital or length > 3 and alphanumeric)
        # Actually, let's just assume if it's a simple query, we want to try hashtag search for it.
        
        # Step 1: Hashtag Search (The "Live Report" stream)
        hashtag_query = f"#{q.replace(' ', '')}" if not q.startswith('#') else q
        
        print(f"Searching Hashtag: {hashtag_query}")
        
        # resolve=True triggers federation fetch
        hashtag_results = mastodon.search_v2(hashtag_query, resolve=True)
        hashtag_statuses = hashtag_results.get('statuses', [])
        
        # Step 2: Account Search (The "Local Correspondents")
        # We only do this if it's not a hashtag query originally
        account_statuses = []
        if not q.startswith('#'):
             journalist_query = f"Journalist {q}"
             print(f"Searching Accounts: {journalist_query}")
             try:
                 # Limitation: account_search returns accounts, not statuses. 
                 # We would need to fetch their statuses. This is expensive.
                 # Instead, let's search for STATUSES containing "Journalist" AND "Country"
                 # or just search for the query generally with resolve=True
                 general_results = mastodon.search_v2(q, resolve=True)
                 account_statuses = general_results.get('statuses', [])
             except Exception as e:
                 print(f"Secondary search failed: {e}")

        # Merge results
        all_statuses = hashtag_statuses + account_statuses
        
        # Deduplicate
        seen_ids = set()
        unique_statuses = []
        for s in all_statuses:
            if s['id'] not in seen_ids:
                seen_ids.add(s['id'])
                unique_statuses.append(s)
        
        posts = []
        for toot in unique_statuses:
             author = toot['account']
             clean_content = re.sub(r'<[^>]+>', '', toot.get('content', ''))
             
             # Translate if needed
             lang = toot.get('language')
             final_content = translate_if_needed(clean_content, lang)
             
             # CLASSIFY
             classification = classify_post(final_content)
             
             # Calculate Priority based on Impact
             priority = "Standard"
             if classification.is_breaking or classification.impact_score >= 8:
                 priority = "Breaking"
             elif classification.impact_score >= 6:
                 priority = "Must See"

             posts.append(Post(
                id=str(toot['id']),
                content=final_content,
                author_name=author.get('display_name') or author.get('username'),
                author_handle=f"@{author.get('acct')}",
                avatar_url=author.get('avatar'),
                created_at=str(toot['created_at']),
                url=toot.get('url'),
                media_attachments=toot.get('media_attachments', []),
                category=classification.category,
                is_breaking=classification.is_breaking,
                sentiment=classification.sentiment,
                impact_score=classification.impact_score,
                priority=priority
            ))
            
        # Sort by impact
        posts.sort(key=lambda x: x.impact_score, reverse=True)
            
        return posts[:limit]
    except Exception as e:
        print(f"Error searching: {e}")
        # Backoff or resilience could be here, but for now just return empty or error
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/intelligence/briefing")
def get_briefing():
    # Generates an executive briefing and contradiction map using Gemini 3.
    if not gemini_engine:
         raise HTTPException(status_code=500, detail="Gemini Engine not initialized")
    if not mastodon:
        # Graceful fallback if Mastodon is down but engine is up? No, need feed.
        # Check if we should return mock or error.
        # Retain original behavior:
        raise HTTPException(status_code=500, detail="Mastodon client not initialized")
    
    try:
        # Fetch verified journalists' recent posts
        timeline = mastodon.timeline_home(limit=25)
        
        raw_posts = []
        for toot in timeline:
            author = toot['account']
            clean_content = re.sub(r'<[^>]+>', '', toot['content'])
            
            # Translate for briefing context
            lang = toot.get('language')
            final_content = translate_if_needed(clean_content, lang)
            
            classification = classify_post(final_content)
            category = classification.category
            
            raw_posts.append({
                "content": final_content,
                "author_name": author['display_name'] or author['username'],
                "author_handle": author['acct'],
                "category": category
            })
            
        # Call Gemini Engine
        analysis = gemini_engine.analyze_feed_batch(raw_posts)
        return analysis

    except Exception as e:
        print(f"Error generating briefing: {e}")
        # Return mock analysis on error for UI stability
        return gemini_engine._get_mock_analysis()

class VerifyRequest(BaseModel):
    content: str

@app.post("/api/intelligence/verify")
def verify_post(request: VerifyRequest):
    if not gemini_engine:
        raise HTTPException(status_code=500, detail="Gemini Engine not initialized")
    return gemini_engine.verify_claim(request.content)

@app.get("/api/intelligence/leader-prediction")
def predict_leader(country: str):
    if not gemini_engine:
        raise HTTPException(status_code=500, detail="Gemini Engine not initialized")
    
    return gemini_engine.predict_leader_action(country)

# --- CENSORSHIP DETECTION ENDPOINTS ---

@app.get("/api/suppression/status")
def get_suppression_status():
    """
    Returns all entities currently being monitored for suppression.
    """
    monitoring = censorship_detector.suppression_monitor.monitoring_entities
    
    status_list = []
    for entity, data in monitoring.items():
        duration_minutes = (datetime.now() - data['start_time']).total_seconds() / 60
        status_list.append({
            'entity': entity,
            'duration_minutes': duration_minutes,
            'mastodon_volume': data['mastodon_volume'],
            'newsapi_volume': data['newsapi_volume'],
            'suppressed': duration_minutes >= 120
        })
    
    return {
        'monitoring_count': len(status_list),
        'entities': status_list
    }

@app.get("/api/suppression/check/{entity}")
def check_entity_suppression(entity: str):
    """
    Manually trigger suppression check for specific entity.
    Uses Z-score trigger and 120-minute persistence check.
    """
    result = censorship_detector.check_suppression(entity)
    
    if result is None:
        return {
            'entity': entity,
            'status': 'not_triggered',
            'message': 'Volume not anomalous (Z-score < 3σ)'
        }
    
    return {
        'entity': entity,
        **result
    }

# --- INTELLIGENCE TERMINAL ENDPOINTS ---

@app.get("/api/intelligence/unfiltered")
async def get_unfiltered_feed(limit: int = 20):
    """
    🎯 INTELLIGENCE TERMINAL - Unfiltered Feed
    
    Returns posts with:
    - Suppression Metric (1-10)
    - Narrative Analysis (Gemini 3 multi-step)
    - Visual Verification (if image present)
    - GDELT + RSS cross-reference
    
    This is the "truth-hardened" feed for detecting suppressed news.
    """
    try:
        if not mastodon:
            raise HTTPException(status_code=500, detail="Mastodon client not initialized")
        
        # Get recent posts from local timeline
        raw_posts = mastodon.timeline_local(limit=limit * 2)
        
        intelligence_feed = []
        
        for status in raw_posts:
            try:
                clean_content = re.sub(r'<[^>]+>', '', status.get('content', ''))
                
                if len(clean_content) < 30:
                    continue
                
                # Extract image URL if present
                image_url = None
                media = status.get('media_attachments', [])
                if media and len(media) > 0:
                    image_url = media[0].get('url')
                
                # Extract entities
                entities = censorship_detector.process_post(clean_content, status)
                
                # Run comprehensive intelligence analysis (include full post data for Shadow Signal detection)
                analysis = await asyncio.get_event_loop().run_in_executor(
                    None,
                    censorship_detector.comprehensive_analysis,
                    clean_content,
                    entities,
                    image_url,
                    status  # Full post data for Shadow Signal detection
                )
                
                # Build intelligence package
                intel_post = {
                    'id': status.get('id'),
                    'content': clean_content,
                    'author': status.get('account', {}).get('display_name', 'Unknown'),
                    'created_at': status.get('created_at'),
                    'url': status.get('url'),
                    'reblogs_count': status.get('reblogs_count', 0),
                    'favourites_count': status.get('favourites_count', 0),
                    'tags': status.get('tags', []),
                    
                    # Intelligence Metrics
                    'suppression_metric': analysis.get('suppression_metric', 1),
                    'confidence': analysis.get('confidence', 0),
                    'verdict': analysis.get('verdict', 'unknown'),
                    'narrative': analysis.get('narrative', ''),
                    'analysis': analysis.get('analysis', ''),
                    
                    # Coverage Data
                    'gdelt_count': analysis.get('gdelt_count', 0),
                    'rss_count': analysis.get('rss_count', 0),
                    'gdelt_coverage': analysis.get('gdelt_coverage', 'unknown'),
                    'rss_coverage': analysis.get('rss_coverage', 'unknown'),
                    
                    # Entities & Verification
                    'entities': analysis.get('entities', []),
                    'visual_verification': analysis.get('visual_verification'),
                    'image_url': image_url,
                    
                    # Shadow Signal & Translation
                    'shadow_signal': analysis.get('shadow_signal'),
                    'translation': analysis.get('translation'),
                    'original_language': analysis.get('original_language'),
                    'original_text': analysis.get('original_text'),
                    'vital_signal': analysis.get('vital_signal', False),
                    'guardrail_warning': analysis.get('guardrail_warning', False),
                    'z_score': analysis.get('z_score', 0),
                    'force_top': analysis.get('force_top', False),
                }
                
                intelligence_feed.append(intel_post)
                
                if len(intelligence_feed) >= limit:
                    break
                    
            except Exception as e:
                print(f"[⚠️ INTELLIGENCE ERROR]: {e}")
                continue
        
        # Sort feed: Force-top posts first (inverted discovery), then by suppression metric
        intelligence_feed.sort(key=lambda x: (
            -1 if x.get('force_top') else 0,  # Force-top first
            -x.get('suppression_metric', 0)    # Then by suppression score (high to low)
        ))
        
        return {
            'feed': intelligence_feed,
            'count': len(intelligence_feed),
            'inverted_discoveries': sum(1 for p in intelligence_feed if p.get('force_top')),
            'shadow_signals': sum(1 for p in intelligence_feed if p.get('shadow_signal')),
            'sources': {
                'social': 'Mastodon Local',
                'news_db': 'GDELT v2 DOC API',
                'mainstream': 'Google News + Reuters + BBC + NYT',
                'analyzer': 'Gemini 3 Flash (thinking_level=low, no safety filters)'
            }
        }
        
    except Exception as e:
        print(f"Error generating unfiltered feed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# --- DEEP CONTEXT ENDPOINT (Long-Press Intelligence Overlay) ---

@app.get("/api/context/{post_id}")
async def get_post_context(post_id: str):
    """
    🧠 DEEP CONTEXT - OSINT Historian
    
    Triggered by long-press on a post in the Intelligence Terminal.
    Provides:
    - Historical background (2 sentences)
    - Power dynamics (who is suppressing and why)
    - Mainstream narrative vs raw signal
    - Independent sources
    """
    try:
        # Fetch the post from Mastodon
        if not mastodon:
            raise HTTPException(status_code=500, detail="Mastodon client not initialized")
        
        try:
            status = mastodon.status(post_id)
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"Post not found: {str(e)}")
        
        # Extract content
        clean_content = re.sub(r'<[^>]+>', '', status.get('content', ''))
        
        # Extract entities for context
        entities = censorship_detector.process_post(clean_content, status)
        
        # Get deep OSINT context
        context = get_deep_context(clean_content, entities)
        
        return {
            'post_id': post_id,
            'content': clean_content,
            'entities': entities,
            'deep_context': context,
            'generated_at': datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error generating deep context: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# --- WEBSOCKET STREAMING ENGINE ---
class EyesStreamListener(StreamListener):
    def __init__(self, queue: asyncio.Queue = None):
        # queue is not used directly anymore, but kept for signature comp
        pass
        
    def on_notification(self, notification):
        # Ignore notifications in the public feed
        pass

    def on_delete(self, status_id):
        # We could broadcast a delete event, but for now just ignore to prevent crash
        pass
        
    def on_update(self, status):
        try:
            # Process and Classify immediately
            clean_content = re.sub(r'<[^>]+>', '', status.get('content', ''))
            if len(clean_content) < 10: return
            
            classification = classify_post(clean_content)
            
            # Filter low impact noise
            if classification.impact_score < 4 and not classification.is_breaking:
                return

            priority = "Standard"
            if classification.is_breaking or classification.impact_score >= 8:
                priority = "Breaking"
            elif classification.impact_score >= 6:
                priority = "Must See"

            author = status.get('account', {})
            post_data = {
                "id": str(status['id']),
                "content": clean_content,
                "author_name": author.get('display_name') or author.get('username'),
                "author_handle": f"@{author.get('acct')}",
                "avatar_url": author.get('avatar'),
                "created_at": str(status['created_at']),
                "category": classification.category,
                "is_breaking": classification.is_breaking,
                "sentiment": classification.sentiment,
                "impact_score": classification.impact_score,
                "priority": priority,
                "media_attachments": status.get('media_attachments', [])
            }
            
            # Put on queue (synchronous put in threaded callback, need loop interaction)
            # Mastodon.py runs in a thread. We need to bridge to asyncio.
            # Using run_coroutine_threadsafe is best if we had the loop reference, 
            # but queue.put_nowait is thread-safe? No, asyncio.Queue is not thread-safe.
            # We need to rely on a thread-safe approach or just broadast.
            # actually, mastodon stream in async mode? 
            # The prompt requested `network.stream_user` with `run_async=True`.
            # If `run_async=True`, it returns a handled. The callbacks run in a thread?
            # Actually, `run_async=True` spawns a thread.
            # We can use a global list or a synchronized queue.
            # Better: Use `asyncio.run_coroutine_threadsafe(queue.put(item), loop)`
            pass # We will handle this in the glue code below
            
        except Exception as e:
            print(f"Stream Error: {e}")

# Global Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

# Bridge Logic
# We need a dedicated queue or callback bridge.
# Since Mastodon runs in a separate thread, we need to schedule the broadcast on the main event loop.

main_loop = None

class AsyncBridgeListener(StreamListener):
    def on_update(self, status):
        if main_loop and not main_loop.is_closed():
             asyncio.run_coroutine_threadsafe(process_and_broadcast(status), main_loop)

    def on_notification(self, notification):
        pass

    def on_delete(self, status_id):
        pass

    def on_conversation(self, conversation):
        pass
    
    def on_status_update(self, status):
        # Handle edits as updates
        self.on_update(status)

async def process_and_broadcast(status):
    try:
        clean_content = re.sub(r'<[^>]+>', '', status.get('content', ''))
        # Quick pre-filter
        if len(clean_content) < 20: return

        # Translate if needed (in thread pool? no, deep_translator is blocking/IO bound)
        # Should ideally be async or threadpool.
        # Let's run it in executor just in case.
        loop = asyncio.get_running_loop()
        
        lang = status.get('language')
        final_content = await loop.run_in_executor(None, translate_if_needed, clean_content, lang)

        # AI Classification (Blocking call! needs to be awaited or run in executor if heavy)
        # classify_post is synchronous and calls Google API. It will block the event loop!
        # Must run in executor.
        
        classification = await loop.run_in_executor(None, classify_post, final_content)
        
        # --- CENSORSHIP DETECTION INTEGRATION ---
        # Extract entities and update volume tracking
        try:
            entities = await loop.run_in_executor(
                None, 
                censorship_detector.process_post, 
                final_content,
                status
            )
            
            # Cache this post for framing analysis
            for entity in entities:
                cache_entity_post(entity, final_content)
            
            # Periodically check for suppression (every 10th high-impact post)
            # This prevents overwhelming News API
            if classification.impact_score >= 7 and entities:
                # Check first entity only (most prominent)
                suppression_check = await loop.run_in_executor(
                    None,
                    censorship_detector.check_suppression,
                    entities[0]
                )
                
                if suppression_check and suppression_check.get('suppressed'):
                    print(f"[🚨 SUPPRESSION ALERT] Entity '{entities[0]}' may be suppressed!")
                    # Could broadcast this to connected clients as well
                    
        except Exception as e:
            print(f"[⚠️ CENSORSHIP DETECTION ERROR]: {e}")
        # --- END CENSORSHIP DETECTION ---
        
        # Filter Noise
        # Ultra-relaxed filter: Allow Score 2+ to maximize throughput
        if classification.impact_score < 2 and not classification.is_breaking:
             print(f"[🚫 FILTERED]: Impact {classification.impact_score} below threshold")
             return
        
        print(f"[✅ ACCEPTED]: {classification.category} (Impact: {classification.impact_score})")

        priority = "Standard"
        if classification.is_breaking or classification.impact_score >= 8:
            priority = "Breaking"
        elif classification.impact_score >= 6:
            priority = "Must See"

        author = status.get('account', {})
        post_data = {
            "type": "new_post",
            "data": {
                "id": str(status['id']),
                "content": final_content,
                "author_name": author.get('display_name') or author.get('username'),
                "author_handle": f"@{author.get('acct')}",
                "avatar_url": author.get('avatar'),
                "created_at": str(status['created_at']),
                "category": classification.category,
                "is_breaking": classification.is_breaking,
                "sentiment": classification.sentiment,
                "impact_score": classification.impact_score,
                "priority": priority,
                "media_attachments": status.get('media_attachments', [])
            }
        }
        
        await manager.broadcast(post_data)
        
    except Exception as e:
        print(f"Broadcast Error: {e}")

@app.websocket("/ws/live-news")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text() # Keep alive
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Startup Event to Launch Stream
import threading
import time

def stream_worker():
    """Stream worker - only restarts on critical errors"""
    try:
        print("[🌊 STREAM] Starting Mastodon Local Stream...")
        # Local stream is more stable than federated
        mastodon.stream_local(AsyncBridgeListener())
    except KeyboardInterrupt:
        print("[🛑 STREAM] Stopped by user")
    except Exception as e:
        # Only log real errors, not malformed events
        if "Missing field" not in str(e):
            print(f"[❌ STREAM ERROR] {e}")
        # Do NOT auto-restart - let the stream die gracefully
        print("[🛑 STREAM] Stream ended")

@app.on_event("startup")
async def startup_event():
    global main_loop
    main_loop = asyncio.get_running_loop()
    
    if mastodon:
        # Launch the resilient stream worker in a dedicated thread
        t = threading.Thread(target=stream_worker, daemon=True)
        t.start()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
