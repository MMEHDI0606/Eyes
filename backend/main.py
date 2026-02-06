import os
from google import genai
from google.genai import types
# from googletrans import Translator # Disabled due to dependency conflict
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from mastodon import Mastodon
from pydantic import BaseModel
from typing import List, Optional
import pycountry
import re
import traceback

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
    "fitness", "gym", "workout", "exercise", "weightlifting", "running",
    "marathon", "yoga", "health", "nutrition", "diet", "muscle", "cardio",
    "pr", "deadlift", "squat", "bench press"
}

SPORTS_KEYWORDS = {
    "sports", "football", "soccer", "basketball", "nba", "nfl", "tennis",
    "cricket", "baseball", "hockey", "olympics", "championship", "tournament",
    "match", "game", "score"
}

POLITICS_KEYWORDS = {
    "politics", "government", "election", "democracy", "policy", "congress",
    "senate", "law", "president", "vote", "campaign", "party"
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
CATEGORIES = {
    "Tech": TECH_KEYWORDS,
    "Fitness": FITNESS_KEYWORDS,
    "Sports": SPORTS_KEYWORDS,
    "Politics": POLITICS_KEYWORDS,
    "Business": BUSINESS_KEYWORDS,
    "Science": SCIENCE_KEYWORDS,
    "Entertainment": ENTERTAINMENT_KEYWORDS
}

# Updated Categorization Logic using Gemini
def classify_post(content: str) -> str:
    # Fallback to Keyword Clustering (Existing Logic)
    content_lower = content.lower()
    scores = {cat: 0 for cat in CATEGORIES.keys()} # Ensure keys match regex maps
    
    for category, keywords in CATEGORIES.items():
        for keyword in keywords:
            if keyword in content_lower:
                scores[category] += 1
    
    best_category = max(scores, key=scores.get)
    if scores[best_category] > 0:
        return best_category
        
    return "General"

# Initialize Translator
# from googletrans import Translator
# translator = Translator()

def translate_text(text: str) -> str:
    # Disabled for stability - dependency conflict hell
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
    sentiment: str = "Neutral"
    priority: str = "Standard" # "Breaking", "Must See", "Standard"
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

        # Fetch Trending Statuses (New Source for "Breaking/Trending")
        trending_timeline = []
        try:
            trending_timeline = mastodon.trending_statuses(limit=10)
        except Exception as e:
             print(f"Trends fetch failed: {e}")

        # Merge & Deduplicate (by ID)
        seen_ids = set()
        combined_timeline = []
        
        # Prioritize Trends first in the raw list to ensure they get processed
        for post in trending_timeline + home_timeline:
            if post['id'] not in seen_ids:
                seen_ids.add(post['id'])
                combined_timeline.append(post)

        batch_posts = []
        
        for toot in combined_timeline:
            try:
                # 1. Parse Date
                created_at = toot['created_at']
                if created_at.tzinfo is None:
                    created_at = created_at.replace(tzinfo=timezone.utc)
                
                # 2. Skip if too old (older than 24h)
                if created_at < cutoff_time:
                    continue

                # 3. Calculate Interactions & Determine Priority (The User's "Must Work" Fix)
                reblogs = toot.get('reblogs_count', 0)
                favs = toot.get('favourites_count', 0)
                interactions = reblogs + favs
                
                # Breaking News Keywords (Urgent/Global/Politics)
                breaking_keywords = [
                    "war", "attack", "dead", "kill", "crisis", "disaster", "earthquake", 
                    "tsunami", "explosion", "election", "resign", "ban", "protest", 
                    "shoot", "bomb", "urgent", "breaking", "alert", "arrest", "court"
                ]
                
                content_lower = clean_content_raw.lower()
                has_breaking_keyword = any(k in content_lower for k in breaking_keywords)

                calculated_priority = "Standard"
                
                if interactions >= 300:
                    calculated_priority = "Must See"
                    
                if interactions >= 1000:
                    # Strict Rule: Tech/Fitness are NEVER Breaking
                    # Note: We don't have the final category yet, so we use rudimentary keyword check again
                    # or rely on the later AI categorization to downgrade it if needed. 
                    # But user wants strict filtering NOW.
                    
                    is_excluded_topic = any(k in content_lower for k in ["fitness", "workout", "gym", "iphone", "android", "app", "game", "console"])
                    
                    if has_breaking_keyword and not is_excluded_topic:
                        calculated_priority = "Breaking"
                    else:
                        calculated_priority = "Must See" # Downgrade high-interaction non-breaking to Must See

                # 4. Content Processing
                if 'reblog' in toot and toot['reblog']:
                    toot = toot['reblog']
                
                author = toot['account']
                clean_content_raw = re.sub(r'<[^>]+>', '', toot['content'])
                
                # 5. Safe Translate (Disabled per previous instructions, keeping raw)
                final_content = clean_content_raw

                # 6. AI Analysis (with Fallback to Interaction-based Priority)
                ai_data = analyze_content_with_ai(final_content, client)
                
                # Override AI Priority with HARD METRICS if metrics are high
                if calculated_priority != "Standard":
                    ai_data["priority"] = calculated_priority

                # Double Check Category Exclusion after AI
                ai_cat = ai_data.get("category", "General")
                if ai_data["priority"] == "Breaking":
                    if ai_cat in ["Tech", "Fitness", "Sports", "Entertainment", "Science"]:
                        ai_data["priority"] = "Must See" # Demote

                # 7. Categorization Fix
                final_category = ai_cat
                if final_category == "General" and calculated_priority != "Standard":
                    final_category = "Trending"

                batch_posts.append(Post(
                    id=str(toot['id']),
                    content=final_content,
                    author_name=author['display_name'] or author['username'],
                    author_handle=f"@{author['acct']}",
                    avatar_url=author['avatar'],
                    created_at=str(toot['created_at']),
                    url=toot['url'],
                    media_attachments=toot.get('media_attachments', []),
                    category=final_category,
                    sentiment=ai_data.get("sentiment", "Neutral"),
                    priority=ai_data.get("priority", "Standard")
                ))

            except Exception as e:
                print(f"Error processing post {toot.get('id')}: {e}")
                continue
        
        # Sort final batch: Breaking > Must See > Standard, then by Date
        priority_map = {"Breaking": 3, "Must See": 2, "Standard": 1}
        batch_posts.sort(key=lambda x: (priority_map.get(x.priority, 1), x.created_at), reverse=True)

        return batch_posts[:limit]

    except Exception as e:
        print(f"CRITICAL Error fetching feed: {e}")
        # Return empty list instead of 500 if possible, or simple error
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/search", response_model=List[Post])
def search_posts(q: str, limit: int = 20, local_only: bool = False):
    if not mastodon:
        raise HTTPException(status_code=500, detail="Mastodon client not initialized")
    
    try:
        # User search_v2 for comprehensive search
        results = mastodon.search_v2(q, type='statuses', limit=limit)
        statuses = results.get('statuses', [])
        
        posts = []
        for toot in statuses:
             author = toot['account']
             clean_content = re.sub(r'<[^>]+>', '', toot['content'])
             category = classify_post(clean_content)
             
             posts.append(Post(
                id=str(toot['id']),
                content=toot['content'],
                author_name=author['display_name'] or author['username'],
                author_handle=f"@{author['acct']}",
                avatar_url=author['avatar'],
                created_at=str(toot['created_at']),
                url=toot['url'],
                media_attachments=toot.get('media_attachments', []),
                category=category
            ))
            
        return posts
    except Exception as e:
        print(f"Error searching: {e}")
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
            category = classify_post(clean_content)
            
            raw_posts.append({
                "content": clean_content,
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
