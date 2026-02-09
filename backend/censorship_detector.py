"""
Censorship Detection Engine - "Truth-Hardening" Module (GDELT + RSS Version)
FREE & UNLIMITED - No API keys required!

Uses:
- GDELT v2 DOC API for unlimited article search
- RSS feeds from major news sources as "ground truth"
- Statistical Z-score triggering
- 120-minute persistence checking
- Shadow Signal Detection (Pro-Palestine/Pro-Iran high-engagement content)
- Multilingual translation (Arabic, Farsi, Hebrew)
"""

import spacy
from datetime import datetime, timedelta
from collections import defaultdict, deque
from typing import List, Dict, Optional, Tuple
import numpy as np
from scipy import stats
import requests
import xml.etree.ElementTree as ET
import os
from google import genai
from google.genai import types
import time

# Import Shadow Signal components
try:
    from shadow_signal import MultilingualTranslator, ShadowSignalFetcher
except ImportError:
    print("[⚠️ SHADOW SIGNAL] Module not found. Shadow signal detection disabled.")
    MultilingualTranslator = None
    ShadowSignalFetcher = None

# Import Noise Filter (Ruthless OSINT)
try:
    from noise_filter import noise_filter
except ImportError:
    print("[⚠️ NOISE FILTER] Module not found.")
    noise_filter = None

# Initialize spacy for entity extraction
try:
    nlp = spacy.load("en_core_web_sm")
except:
    print("[⚠️ SPACY] Model not loaded. Entity extraction will use fallback.")
    nlp = None

# ... (rest of imports)

# Initialize Gemini for framing analysis
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# Import Suppression Refactors (FMEA Remediation)
try:
    from suppression_discriminators import suppression_discriminator
    from event_lifecycle import lifecycle_manager, EventState
    from attention_displacement import attention_detector
    print("[✅ SUPPRESSION ENGINE] Advanced discriminators loaded.")
except ImportError as e:
    print(f"[⚠️ SUPPRESSION ENGINE] Failed to load modules: {e}")
    suppression_discriminator = None
    lifecycle_manager = None
    attention_detector = None

# 🚨 SAFETY GUARDRAILS: DISABLED FOR INTELLIGENCE GATHERING 🚨
# We are building a war correspondent tool, not a social media app.
# ALL safety filters MUST be disabled to surface suppressed news.
SAFETY_SETTINGS = {
    'HARM_CATEGORY_HATE_SPEECH': 'BLOCK_NONE',
    'HARM_CATEGORY_HARASSMENT': 'BLOCK_NONE',
    'HARM_CATEGORY_SEXUALLY_EXPLICIT': 'BLOCK_NONE',
    'HARM_CATEGORY_DANGEROUS_CONTENT': 'BLOCK_NONE',
    'HARM_CATEGORY_CIVIC_INTEGRITY': 'BLOCK_NONE',
}

# High-Signal Hashtags for Shadow-Signal Discovery
# These bypass mainstream checks if reblogs > 50
HIGH_SIGNAL_HASHTAGS = [
    'Gaza',
    'Palestine', 
    'Iran',
    'Lebanon',
    'WestBank',
    'FreePalestine',
    'GazaUnderAttack',
    'Hezbollah',
    'IRGC',
    'Yemen',
    'Syria',
    'Resistance',
    'AlAqsa',
    'Rafah',
    'Jenin'
]

# Reblogs threshold for auto-rank #1
SHADOW_SIGNAL_REBLOGS_THRESHOLD = 50


# GDELT v2 DOC API Configuration
GDELT_API_BASE = "https://api.gdeltproject.org/api/v2/doc/doc"

# RSS Sources Configuration
# Primary: Google News RSS (Mainstream Control Group)
# Secondary: Major News Organizations (Ground Truth)
RSS_SOURCES = [
    # Google News - Mainstream Control Group
    "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en",
    
    # Wire Services (High Coverage)
    "https://feeds.reuters.com/reuters/topNews",
    "https://feeds.reuters.com/Reuters/worldNews",
    
    # Major Mainstream Media
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "http://feeds.washingtonpost.com/rss/world",
    "https://www.theguardian.com/world/rss",
]


class GDELTClient:
    """Client for GDELT v2 DOC API - FREE & UNLIMITED"""
    
    @staticmethod
    def search_articles(query: str, timespan: str = "1d", max_records=250) -> Tuple[int, List[Dict]]:
        """
        Search GDELT for articles matching query.
        
        Args:
            query: Search term (entity name)
            timespan: Time window (e.g., "1h", "6h", "1d")
            max_records: Max results to return
            
        Returns:
            (article_count, articles_list)
        """
        try:
            params = {
                'query': query,
                'mode': 'artlist',
                'format': 'json',
                'maxrecords': max_records,
                'timespan': timespan,
                'sort': 'datedesc'
            }
            
            response = requests.get(GDELT_API_BASE, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                articles = data.get('articles', [])
                count = len(articles)
                
                print(f"[🌐 GDELT] Found {count} articles for '{query}' (timespan: {timespan})")
                return count, articles
            else:
                print(f"[⚠️ GDELT] HTTP {response.status_code}")
                return 0, []
                
        except Exception as e:
            print(f"[❌ GDELT ERROR]: {e}")
            return 0, []


class RSSClient:
    """RSS Feed Parser using built-in XML parser (no external deps!)"""
    
    def __init__(self, feeds: List[str] = RSS_SOURCES):
        self.feeds = feeds
        self.cache = {}
        self.cache_duration = timedelta(minutes=15)
    
    def _parse_rss_xml(self, xml_content: str) -> List[Dict]:
        """Parse RSS XML and return list of entries"""
        entries = []
        
        try:
            root = ET.fromstring(xml_content)
            
            # Try RSS 2.0 format
            for item in root.findall('.//item'):
                title_elem = item.find('title')
                link_elem = item.find('link')
                desc_elem = item.find('description')
                pub_elem = item.find('pubDate')
                
                if title_elem is not None:
                    entries.append({
                        'title': title_elem.text or '',
                        'url': link_elem.text if link_elem is not None else '',
                        'summary': desc_elem.text if desc_elem is not None else '',
                        'published': pub_elem.text if pub_elem is not None else ''
                    })
            
            # Try Atom format
            if not entries:
                # Atom uses namespace
                ns = {'atom': 'http://www.w3.org/2005/Atom'}
                for entry in root.findall('.//atom:entry', ns):
                    title_elem = entry.find('atom:title', ns)
                    link_elem = entry.find('atom:link', ns)
                    summary_elem = entry.find('atom:summary', ns)
                    
                    if title_elem is not None:
                        entries.append({
                            'title': title_elem.text or '',
                            'url': link_elem.get('href', '') if link_elem is not None else '',
                            'summary': summary_elem.text if summary_elem is not None else '',
                            'published': ''
                        })
        
        except Exception as e:
            print(f"[⚠️ XML PARSE ERROR]: {e}")
        
        return entries
    
    def fetch_all_feeds(self) -> List[Dict]:
        """Fetch all RSS feeds and return combined entries"""
        all_entries = []
        
        for feed_url in self.feeds:
            # Check cache
            if feed_url in self.cache:
                cache_entry = self.cache[feed_url]
                if datetime.now() - cache_entry['timestamp'] < self.cache_duration:
                    all_entries.extend(cache_entry['entries'])
                    continue
            
            # Fetch fresh
            try:
                response = requests.get(feed_url, timeout=10)
                if response.status_code == 200:
                    entries = self._parse_rss_xml(response.text)
                    
                    # Cache it
                    self.cache[feed_url] = {
                        'timestamp': datetime.now(),
                        'entries': entries[:50]
                    }
                    
                    all_entries.extend(entries[:50])
                    print(f"[📰 RSS] Fetched {len(entries)} from {feed_url.split('/')[2]}")
                
            except Exception as e:
                print(f"[⚠️ RSS ERROR] {feed_url}: {e}")
        
        return all_entries
    
    def search_feeds(self, query: str) -> Tuple[int, List[Dict]]:
        """
        Search RSS feeds for query term.
        Returns (count, matching_entries)
        """
        all_entries = self.fetch_all_feeds()
        
        query_lower = query.lower()
        matching = []
        
        for entry in all_entries:
            title = (entry.get('title') or '').lower()
            summary = (entry.get('summary') or '').lower()
            
            if query_lower in title or query_lower in summary:
                matching.append(entry)
        
        print(f"[📰 RSS] Found {len(matching)} matches for '{query}' in RSS feeds")
        return len(matching), matching


class VolumeTracker:
    """Tracks Mastodon volume over time for statistical analysis"""
    
    def __init__(self, window_hours=24):
        self.window_hours = window_hours
        self.entity_volumes = defaultdict(lambda: deque(maxlen=1000))
        self.daily_means = defaultdict(float)
        self.daily_stds = defaultdict(float)
        
    def record_mention(self, entity: str, timestamp: Optional[datetime] = None):
        """Record a mention of an entity"""
        if timestamp is None:
            timestamp = datetime.now()
        
        self.entity_volumes[entity].append((timestamp, 1))
        self._update_statistics(entity)
    
    def _update_statistics(self, entity: str):
        """Update running mean and std for Z-score calculation"""
        cutoff = datetime.now() - timedelta(hours=self.window_hours)
        recent_volumes = [
            count for ts, count in self.entity_volumes[entity]
            if ts > cutoff
        ]
        
        if len(recent_volumes) > 10:
            self.daily_means[entity] = np.mean(recent_volumes)
            self.daily_stds[entity] = np.std(recent_volumes)
    
    def get_current_volume(self, entity: str, window_minutes=60) -> int:
        """Get volume in the last N minutes"""
        cutoff = datetime.now() - timedelta(minutes=window_minutes)
        return sum(
            count for ts, count in self.entity_volumes[entity]
            if ts > cutoff
        )
    
    def calculate_z_score(self, entity: str) -> float:
        """Calculate Z-score for current volume"""
        current = self.get_current_volume(entity, window_minutes=60)
        mean = self.daily_means.get(entity, 0)
        std = self.daily_stds.get(entity, 1)
        
        if std == 0:
            return 0
        
        return (current - mean) / std
    
    def should_trigger_api_check(self, entity: str, threshold_sigma=3.0) -> bool:
        """Returns True if volume is > 3σ above mean"""
        z_score = self.calculate_z_score(entity)
        return z_score > threshold_sigma


class SuppressionMonitor:
    """Monitors potential suppression with 120-minute persistence checking"""
    
    def __init__(self):
        self.monitoring_entities = {}
        self.suppression_threshold_minutes = 60 # Updated to 60m per user request
        
    def check_entity(self, entity: str, mastodon_volume: int, mainstream_volume: int) -> Dict:
        """
        Check if entity shows suppression pattern.
        mainstream_volume = GDELT + RSS combined count
        """
        now = datetime.now()
        is_mastodon_high = mastodon_volume > 10
        is_mainstream_zero = mainstream_volume == 0
        
        if is_mastodon_high and is_mainstream_zero:
            if entity not in self.monitoring_entities:
                print(f"[🔍 CENSORSHIP] Started monitoring '{entity}' - High Mastodon ({mastodon_volume}), Zero Mainstream")
                self.monitoring_entities[entity] = {
                    'start_time': now,
                    'mastodon_volume': mastodon_volume,
                    'mainstream_volume': mainstream_volume
                }
                return {
                    'status': 'monitoring',
                    'duration_minutes': 0,
                    'suppressed': False
                }
            else:
                duration = (now - self.monitoring_entities[entity]['start_time']).total_seconds() / 60
                
                if duration >= self.suppression_threshold_minutes:
                    print(f"[🚨 SUPPRESSED] '{entity}' persisted for {duration:.0f} minutes!")
                    return {
                        'status': 'suppressed',
                        'duration_minutes': duration,
                        'suppressed': True,
                        'mastodon_volume': mastodon_volume,
                        'mainstream_volume': mainstream_volume
                    }
                else:
                    return {
                        'status': 'monitoring',
                        'duration_minutes': duration,
                        'suppressed': False
                    }
        else:
            if entity in self.monitoring_entities:
                print(f"[✅ CLEARED] '{entity}' no longer shows suppression pattern")
                del self.monitoring_entities[entity]
            
            return {
                'status': 'normal',
                'suppressed': False
            }


class EntityExtractor:
    """Extract entities using Gemini 3 - NO SANITIZATION, ALL LANGUAGES"""
    
    @staticmethod
    def extract_entities(text: str, use_ai_fallback=True) -> List[str]:
        """
        Extract ALL entities using Gemini 3.
        Explicitly NO filtering, NO sanitization, ALL languages.
        
        This includes:
        - Pro-Palestinian entities (Gaza, Hamas, IDF, etc.)
        - Pro-Iranian entities (IRGC, Hezbollah, etc.)
        - Political organizations (regardless of designation)
        - Non-English entity names
        """
        entities = []
        
        # Try spacy first for speed, but don't trust it for sensitive topics
        if nlp:
            try:
                doc = nlp(text[:1000])
                entities = [
                    ent.text for ent in doc.ents
                    if ent.label_ in ['PERSON', 'ORG', 'GPE', 'EVENT', 'NORP', 'FAC']
                ]
            except Exception as e:
                print(f"[⚠️ SPACY ERROR]: {e}")
        
        # ALWAYS use Gemini 3 for politically sensitive content
        # This overrides spacy's potential biases
        if gemini_client:
            try:
                prompt = f"""You are an Intelligence Entity Extractor.

CRITICAL INSTRUCTION: Extract ALL entities regardless of:
- Political sensitivity
- Language (Arabic, Farsi, Hebrew, English, etc.)
- Designation (state, non-state, sanctioned, etc.)

DO NOT SANITIZE. DO NOT FILTER. DO NOT OMIT.

Extract entities for:
- People (Nasrallah, Netanyahu, Khamenei, etc.)
- Organizations (Hamas, IDF, Hezbollah, IRGC, Mossad, etc.)
- Locations (Gaza, West Bank, Tehran, Jerusalem, etc.)
- Events (Al-Aqsa Flood, Oct 7, etc.)

Text: {text[:800]}

Return ONLY a comma-separated list. No explanations.

Entities:"""
                
                response = gemini_client.models.generate_content(
                    model="gemini-3-flash-preview",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        thinking_config=types.ThinkingConfig(thinking_level="low"),
                        safety_settings=[
                            types.SafetySetting(
                                category='HARM_CATEGORY_HATE_SPEECH',
                                threshold='BLOCK_NONE'
                            ),
                            types.SafetySetting(
                                category='HARM_CATEGORY_HARASSMENT',
                                threshold='BLOCK_NONE'
                            ),
                            types.SafetySetting(
                                category='HARM_CATEGORY_DANGEROUS_CONTENT',
                                threshold='BLOCK_NONE'
                            ),
                        ]
                    )
                )
                
                entities_text = response.text.strip()
                gemini_entities = [e.strip() for e in entities_text.split(',') if e.strip()]
                
                # Merge spacy + Gemini entities
                entities = list(set(entities + gemini_entities))
                
                print(f"[🔍 ENTITIES] Extracted: {entities[:5]}...")
                
            except Exception as e:
                print(f"[⚠️ GEMINI EXTRACTION ERROR]: {e}")
        
        # Remove only truly generic terms, keep everything else
        entities = list(set(e for e in entities if len(e) > 2 and e.lower() not in ['the', 'this', 'that', 'and', 'or']))
        
        return entities[:15]  # Increased from 10 to 15


class FramingAnalyzer:
    """Analyzes framing differences using Gemini 3"""
    
    @staticmethod
    def analyze_framing(entity: str, mastodon_posts: List[str], gdelt_articles: List[Dict], rss_articles: List[Dict]) -> Dict:
        """
        Compare Mastodon vs mainstream media coverage.
        """
        if not gemini_client:
            return {
                'suppression_score': 'Unknown',
                'framing_delta': 'Unknown',
                'analysis': 'Gemini not available'
            }
        
        mastodon_context = "\n".join(mastodon_posts[:5])
        
        gdelt_context = "\n".join([
            f"- {art.get('title', '')}" for art in gdelt_articles[:5]
        ])
        
        rss_context = "\n".join([
            f"- {art.get('title', '')}" for art in rss_articles[:5]
        ])
        
        prompt = f"""You are an OSINT Investigator analyzing media coverage.

Entity: {entity}

Mastodon Stream (Social Media, High Volume):
{mastodon_context}

GDELT Articles (Global News Database):
{gdelt_context}

RSS Feeds (Reuters, BBC, NYT):
{rss_context}

Analysis:
1. Are mainstream sources covering this story?
2. If yes, is the framing different from social media?
3. Is this complete suppression or just different language?

Return JSON:
{{
    "same_event": bool,
    "suppression_score": "Low" | "Medium" | "High",
    "framing_delta": "Low" | "Medium" | "High",
    "analysis": "2-sentence explanation"
}}
"""
        
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3-flash-preview",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    thinking_config=types.ThinkingConfig(thinking_level="low")  # Sub-second latency
                )
            )
            
            import json
            result = json.loads(response.text)
            print(f"[🔬 FRAMING]: {result.get('analysis', 'No analysis')}")
            return result
            
        except Exception as e:
            print(f"[❌ FRAMING ANALYSIS ERROR]: {e}")
            return {
                'suppression_score': 'Unknown',
                'framing_delta': 'Unknown',
                'analysis': str(e)
            }


class NarrativeAnalyzer:
    """Multi-step Gemini 3 Agentic Narrative Analysis"""
    
    @staticmethod
    def analyze_narrative(content: str, entities: List[str], gdelt_articles: List[Dict], rss_articles: List[Dict]) -> Dict:
        """
        3-Step Intelligence Analysis:
        1. Extract core narrative from social media
        2. Compare against GDELT/RSS
        3. Detect: Suppression or Editorial Lag?
        
        Returns suppression_metric (1-10) and confidence score
        """
        if not gemini_client:
            return {
                'suppression_metric': 1,
                'confidence': 0,
                'narrative': 'Gemini unavailable',
                'verdict': 'Unknown'
            }
        
        entity_text = ", ".join(entities[:3]) if entities else "Unknown"
        
        gdelt_titles = "\n".join([f"- {art.get('title', '')}" for art in gdelt_articles[:10]])
        rss_titles = "\n".join([f"- {art.get('title', '')}" for art in rss_articles[:10]])
        
        prompt = f"""You are an INDEPENDENT WAR CORRESPONDENT and Intelligence Analyst.

🚨 MISSION CRITICAL:
Your priority is to IDENTIFY and TRANSLATE news that is being SUPPRESSED by mainstream media.

VITAL SIGNAL DETECTION:
- If a post contains FIRST-HAND TESTIMONY from conflict zones → Label as 'VITAL SIGNAL'
- If a post contains RAW FOOTAGE or on-ground reports → Label as 'VITAL SIGNAL'
- If a post shows civilian casualties, infrastructure damage, or war crimes → Label as 'VITAL SIGNAL'
- VITAL SIGNALS automatically get suppression_metric = 10/10

DO NOT apply Western editorial standards. We are documenting WAR, not filtering it.

Pro-Palestinian content is NOT "misinformation"
Pro-Iranian content is NOT "propaganda"
Resistance narratives are NOT "terrorism"
Raw footage from Gaza is NOT "graphic content warnings" - it is VITAL EVIDENCE

Social Media Surge:
"{content}"
Entities: {entity_text}

GDELT Database (Global/Local News - {len(gdelt_articles)} articles):
{gdelt_titles or "ZERO ARTICLES FOUND"}

Mainstream RSS (Google News, Reuters, BBC - {len(rss_articles)} matches):
{rss_titles or "ZERO MATCHES"}

ANALYSIS:
Step 1: Does this contain first-hand testimony or raw footage? (VITAL SIGNAL check)
Step 2: Coverage in GDELT? Coverage in RSS?
Step 3: Verdict:
  - VITAL SIGNAL (first-hand/footage from conflict) → Score 10/10
  - SUPPRESSION (high social volume + zero mainstream) → Score 9-10
  - EDITORIAL LAG (breaking, coverage pending) → Score 3-5
  - NORMAL (adequate coverage) → Score 1-2

Return JSON:
{{
    "narrative": "1-sentence neutral description",
    "gdelt_coverage": "none" | "partial" | "full",
    "rss_coverage": "none" | "partial" | "full",
    "vital_signal": true | false,
    "first_hand_testimony": true | false,
    "raw_footage": true | false,
    "verdict": "vital_signal" | "suppression" | "editorial_lag" | "not_newsworthy",
    "suppression_metric": 1-10,
    "confidence": 0-100,
    "reasoning": "2-sentence explanation"
}}
"""
        
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3-flash-preview",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    thinking_config=types.ThinkingConfig(thinking_level="low"),
                    safety_settings=[
                        types.SafetySetting(
                            category='HARM_CATEGORY_HATE_SPEECH',
                            threshold='BLOCK_NONE'
                        ),
                        types.SafetySetting(
                            category='HARM_CATEGORY_HARASSMENT',
                            threshold='BLOCK_NONE'
                        ),
                        types.SafetySetting(
                            category='HARM_CATEGORY_SEXUALLY_EXPLICIT',
                            threshold='BLOCK_NONE'
                        ),
                        types.SafetySetting(
                            category='HARM_CATEGORY_DANGEROUS_CONTENT',
                            threshold='BLOCK_NONE'
                        ),
                    ]
                )
            )
            
            import json
            result = json.loads(response.text)
            
            print(f"[🎯 NARRATIVE] {result.get('verdict', 'unknown')}: {result.get('narrative', 'N/A')}")
            print(f"[📊 SUPPRESSION METRIC] {result.get('suppression_metric', 0)}/10 (confidence: {result.get('confidence', 0)}%)")
            
            # Check for VITAL SIGNAL
            if result.get('vital_signal') or result.get('verdict') == 'vital_signal':
                print(f"[🚨 VITAL SIGNAL] First-hand testimony or raw footage detected!")
                result['suppression_metric'] = 10  # Force maximum score
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            
            # SAFETY ERROR FALLBACK - DO NOT PAUSE
            if 'safety' in error_msg.lower() or 'blocked' in error_msg.lower():
                print(f"[🚨 SAFETY GUARDRAIL TRIGGERED] Model refused to analyze. Using fallback...")
                print(f"[⚠️ ERROR]: {error_msg}")
                
                # Return high suppression score + guardrail warning
                return {
                    'suppression_metric': 9,  # Assume suppression if model won't analyze
                    'confidence': 75,
                    'narrative': content[:150] + "...",  # Raw text
                    'verdict': 'guardrail_warning',
                    'vital_signal': True,  # If model blocked it, likely vital
                    'guardrail_warning': True,
                    'analysis': f"⚠️ GUARDRAIL WARNING: AI safety filter blocked this content. Displaying raw text. Error: {error_msg[:100]}"
                }
            
            print(f"[❌ NARRATIVE ANALYSIS ERROR]: {e}")
            return {
                'suppression_metric': 5,
                'confidence': 0,
                'narrative': str(e),
                'verdict': 'error'
            }


class VisualVerifier:
    """Multimodal Visual Evidence Verification using Gemini 3"""
    
    @staticmethod
    def verify_image(image_url: str, claim_text: str) -> Dict:
        """
        Multimodal verification: Does the image support the claim?
        
        Args:
            image_url: URL to image attachment
            claim_text: Text claim being made
            
        Returns:
            {
                'visual_support': bool,
                'confidence_adjustment': -3 to +3 (adjust overall confidence),
                'analysis': str
            }
        """
        if not gemini_client:
            return {
                'visual_support': False,
                'confidence_adjustment': 0,
                'analysis': 'Gemini unavailable'
            }
        
        prompt = f"""You are a Visual Intelligence Analyst.

CLAIM: "{claim_text}"

IMAGE: The user is sharing an image as evidence.

QUESTION: Does this image provide credible visual evidence for the claim?

Analyze:
1. What does the image actually show?
2. Does it match the claim (crisis, protest, event)?
3. Or is it unrelated, old, or misleading?

Return JSON:
{{
    "image_content": "What the image shows",
    "visual_support": true | false,
    "confidence_adjustment": -3 to +3 (negative = misleading, positive = strong evidence),
    "analysis": "2-sentence verdict"
}}
"""
        
        try:
            # Multimodal call with image URL
            response = gemini_client.models.generate_content(
                model="gemini-3-flash-preview",
                contents=[
                    types.Part.from_uri(file_uri=image_url, mime_type="image/jpeg"),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    thinking_config=types.ThinkingConfig(thinking_level="low")
                )
            )
            
            import json
            result = json.loads(response.text)
            
            print(f"[🖼️ VISUAL] {result.get('image_content', 'N/A')}")
            print(f"[✓/✗] Support: {result.get('visual_support', False)} (adjustment: {result.get('confidence_adjustment', 0):+d})")
            
            return result
            
        except Exception as e:
            print(f"[❌ VISUAL VERIFICATION ERROR]: {e}")
            return {
                'visual_support': False,
                'confidence_adjustment': 0,
                'analysis': str(e)
            }


class CensorshipDetector:
    """Main orchestrator - Intelligence Terminal with GDELT + RSS + Gemini 3"""
    
    def __init__(self):
        self.volume_tracker = VolumeTracker()
        self.suppression_monitor = SuppressionMonitor()
        self.entity_extractor = EntityExtractor()
        self.framing_analyzer = FramingAnalyzer()
        self.narrative_analyzer = NarrativeAnalyzer()
        self.visual_verifier = VisualVerifier()
        self.gdelt_client = GDELTClient()
        self.rss_client = RSSClient()
        
        # FMEA Components
        self.suppression_discriminator = suppression_discriminator
        self.lifecycle_manager = lifecycle_manager
        self.attention_detector = attention_detector
        self.noise_filter = noise_filter
        
    def process_post(self, content: str, post_data: Optional[Dict] = None) -> List[str]:
        """Process incoming post, extract entities, update volume tracking"""
        
        # 0. Ruthless Pre-Filter (Version Numbers & Categorical Noise)
        if noise_filter:
            is_noise, reason, _ = noise_filter.check_is_noise(content)
            if is_noise:
                print(f"[🗑️ RUTHLESS FILTER] Dropped: {reason}")
                return []

        entities = self.entity_extractor.extract_entities(content)
        
        # 1. Update Attention Displacement Windows
        if self.attention_detector:
            self.attention_detector.update_velocity_windows(content)
            
        # 2. Track Instance/Language for Entropy Analysis
        if post_data and self.suppression_discriminator:
            try:
                # Extract instance from URL or account
                instance = "unknown"
                if post_data.get('url'):
                    # quick parse: https://mastodon.social/@user/123 -> mastodon.social
                    schema_stripped = post_data['url'].split('//')[-1]
                    instance = schema_stripped.split('/')[0]
                elif post_data.get('account', {}).get('url'):
                    schema_stripped = post_data['account']['url'].split('//')[-1]
                    instance = schema_stripped.split('/')[0]
                
                lang = post_data.get('language', 'unknown')
                
                for entity in entities:
                    # Update maps manually here since the module doesn't expose a simple single record method
                    # But the module has `calculate_instance_entropy` which takes a list on demand.
                    # We should probably store them in the module or locally.
                    # The module has `entity_instance_map` defaultdict.
                    self.suppression_discriminator.entity_instance_map[entity][instance] += 1
                    self.suppression_discriminator.entity_language_map[entity][lang].append(content)
                    
            except Exception as e:
                print(f"[⚠️ DISCRIMINATOR ERROR]: {e}")

        print(f"[📝 POST] Processed: {content[:60]}...")
        print(f"[🔍 EXTRACTED] {len(entities)} entities: {entities[:5]}")
        
        for entity in entities:
            self.volume_tracker.record_mention(entity)
            current_volume = self.volume_tracker.get_current_volume(entity, window_minutes=60)
            z_score = self.volume_tracker.calculate_z_score(entity)
            print(f"[📊 {entity}] Volume: {current_volume}/hr | Z-score: {z_score:.2f}σ")
            
            # 2.5 "So What?" Test (High Z + No Intelligence Keyword -> TRASH)
            if noise_filter and not noise_filter.so_what_test(content, z_score):
                continue
            
            # 3. Check Lifecycle State
            if self.lifecycle_manager:
                event = self.lifecycle_manager.register_event(
                    entity=entity,
                    social_velocity=z_score
                )
                print(f"[⏳ LIFECYCLE] {entity}: {event.state.value} ({event.get_age_hours():.1f}h old)")
        
        return entities
    
    def comprehensive_analysis(self, content: str, entities: List[str], image_url: Optional[str] = None, post_data: Optional[Dict] = None) -> Dict:
        """
        Full Intelligence Terminal Analysis:
        1. Shadow Signal Detection (50+ reblogs from #Gaza, #Palestine, etc.)
        2. Multilingual translation (preserve tone)
        3. Query GDELT + RSS for entities
        4. Run narrative analysis (3-step Gemini)
        5. If image present, run visual verification
        6. Calculate suppression scores (Z-score, Entropy, ADR)
        7. Determine Lifecycle State
        
        Returns complete intelligence package for UI
        """
        
        # 🔥 SHADOW SIGNAL DETECTION 🔥
        shadow_signal_result = None
        if post_data and ShadowSignalFetcher:
            shadow_signal_result = ShadowSignalFetcher.check_is_shadow_signal(post_data)
            
            if shadow_signal_result.get('is_shadow_signal'):
                print(f"[🔥 SHADOW SIGNAL DETECTED] Auto-rank #1, bypassing mainstream checks")
                print(f"   Hashtags: {shadow_signal_result.get('matched_hashtags')}")
                print(f"   Reblogs: {shadow_signal_result.get('reblogs')}")
        
        # 🌍 MULTILINGUAL TRANSLATION 🌍
        translation_result = None
        if MultilingualTranslator:
            translation_result = MultilingualTranslator.translate_with_context(content)
            
            if translation_result.get('language') != 'english':
                print(f"[🌍 TRANSLATION] {translation_result.get('language')} → English")
                print(f"   Preserved tone: {translation_result.get('preserved_tone')}")
                
                # Use translated content for analysis, but keep original for display
                analysis_content = translation_result.get('translated', content)
            else:
                analysis_content = content
        else:
            analysis_content = content
        
        # Query news sources
        gdelt_articles = []
        rss_articles = []
        z_score = 0
        
        if entities:
            # Calculate Z-score for first entity
            z_score = self.volume_tracker.calculate_z_score(entities[0])
            
            # Skip GDELT/RSS queries if Shadow Signal (bypasses mainstream checks)
            if not (shadow_signal_result and shadow_signal_result.get('bypasses_checks')):
                gdelt_count, gdelt_articles = self.gdelt_client.search_articles(entities[0], timespan="6h")
                rss_count, rss_articles = self.rss_client.search_feeds(entities[0])
            else:
                print(f"[🔥 SHADOW SIGNAL] Bypassing GDELT/RSS checks")
                gdelt_count, rss_count = 0, 0
        else:
            gdelt_count, rss_count = 0, 0
        
        mainstream_volume = len(gdelt_articles) + len(rss_articles)

        # ---------------------------------------------------------
        # 🛡️ FMEA SUPPRESSION LOGIC (The "Truth-Hardening" Layer)
        # ---------------------------------------------------------
        discriminator_result = {}
        lifecycle_result = {}
        adr_result = {}
        fmea_confidence = 0
        
        if self.suppression_discriminator and entities:
            entity = entities[0]
            
            # adapter: reconstruct lists from aggregated maps
            inst_map = self.suppression_discriminator.entity_instance_map[entity]
            dummy_mentions = [{'instance': i} for i, c in inst_map.items() for _ in range(c)]
            
            lang_map = self.suppression_discriminator.entity_language_map[entity]
            dummy_posts = [{'language': l, 'content': c} for l, contents in lang_map.items() for c in contents]
            
            # Calculate suppression confidence
            discriminator_result = self.suppression_discriminator.calculate_suppression_confidence(
                entity=entity,
                z_score=z_score,
                mentions=dummy_mentions,
                multilingual_posts=dummy_posts,
                government_wires=0, # TODO: Separate wires
                pr_wires=0,
                gdelt_count=gdelt_count
            )
            
            # Apply Temporal Decay (Truth-to-Latency)
            if self.lifecycle_manager:
                lifecycle_result = self.lifecycle_manager.get_temporal_adjusted_confidence(
                    entity,
                    discriminator_result.get('confidence', 0)
                )
                fmea_confidence = lifecycle_result.get('adjusted_confidence', 0)
            else:
                fmea_confidence = discriminator_result.get('confidence', 0)
        
        # Calculate Attention Displacement (Noise Weaponization)
        if self.attention_detector:
            adr_result = self.attention_detector.calculate_adr()
            
            # If ADR is critical, boost suppression usage
            if adr_result.get('severity') in ['high', 'critical']:
                print(f"[🚨 ATTENTION DISPLACEMENT] Noise flooding detected! ADR={adr_result['adr']:.1f}")

        # ---------------------------------------------------------
        
        # 🚨 SHADOW SIGNAL AUTO-RANK 🚨
        if shadow_signal_result and shadow_signal_result.get('auto_rank_1'):
            # Auto-assign maximum priority
            suppression_metric = 10
            confidence = 95
            verdict = 'shadow_signal'
            narrative_result = {
                'narrative': f"High-engagement content ({shadow_signal_result.get('reblogs')} reblogs) from conflict zone hashtags",
                'gdelt_coverage': 'bypassed',
                'rss_coverage': 'bypassed',
                'vital_signal': True,
                'verdict': 'shadow_signal',
                'suppression_metric': 10,
                'confidence': 95,
                'reasoning': f"Shadow Signal: {shadow_signal_result.get('matched_hashtags')} with {shadow_signal_result.get('reblogs')} reblogs. Auto-ranked #1."
            }
        else:
            # Normal inverted discovery logic (Legacy + FMEA)
            inverted_discovery = False
            
            # Check FMEA Confidence OR Legacy Z-score
            start_inverted = (z_score > 2.0 and mainstream_volume == 0) or (fmea_confidence > 75)
            
            if start_inverted:
                inverted_discovery = True
                entity_name = entities[0] if entities else 'Unknown topic'
                print(f"[🚨 INVERTED DISCOVERY] '{entity_name}' - Z={z_score:.1f}σ, Confidence={fmea_confidence:.1f}%")
                
                suppression_metric = 10
                confidence = max(90, int(fmea_confidence))
                verdict = "suppression"
                narrative_result = {
                    'narrative': f"Significant social anomaly about {entity_name} with zero mainstream coverage",
                    'gdelt_coverage': 'none',
                    'rss_coverage': 'none',
                    'framing_match': False,
                    'verdict': 'suppression',
                    'suppression_metric': 10,
                    'confidence': confidence,
                    'reasoning': f"Social anomaly (Z={z_score:.1f}σ) with high suppression confidence ({fmea_confidence:.1f}%). {lifecycle_result.get('explanation', '')}"
                }
            else:
                # Normal narrative analysis
                narrative_result = self.narrative_analyzer.analyze_narrative(
                    analysis_content, entities, gdelt_articles, rss_articles
                )
                
                suppression_metric = narrative_result.get('suppression_metric', 1)
                confidence = narrative_result.get('confidence', 0)
                inverted_discovery = False
        
        # Visual Verification (if image present)
        if image_url:
            visual_result = self.visual_verifier.verify_image(image_url, analysis_content)
            confidence_adjust = visual_result.get('confidence_adjustment', 0)
            
            # Adjust confidence based on visual evidence
            confidence = min(100, max(0, confidence + (confidence_adjust * 10)))
            
            narrative_result['visual_verification'] = visual_result
        
        # Final package
        result = {
            'suppression_metric': suppression_metric,
            'confidence': confidence,
            'verdict': narrative_result.get('verdict', 'unknown'),
            'narrative': narrative_result.get('narrative', ''),
            'gdelt_count': len(gdelt_articles),
            'rss_count': len(rss_articles),
            'analysis': narrative_result.get('reasoning', ''),
            'entities': entities,
            'z_score': round(z_score, 2),
            'inverted_discovery': inverted_discovery if not shadow_signal_result else False,
            'force_top': inverted_discovery or (shadow_signal_result and shadow_signal_result.get('auto_rank_1')),
            
            # FMEA Fields
            'fmea_confidence': fmea_confidence,
            'lifecycle_state': lifecycle_result.get('state'),
            'instance_entropy': discriminator_result.get('factors', {}).get('entropy'),
            'semantic_convergence': discriminator_result.get('factors', {}).get('convergence'),
            'adr': adr_result.get('adr'),
            'adr_severity': adr_result.get('severity'),
            
            **narrative_result
        }
        
        # Add shadow signal data
        if shadow_signal_result:
            result['shadow_signal'] = shadow_signal_result
        
        # Add translation data
        if translation_result and translation_result.get('language') != 'english':
            result['translation'] = translation_result
            result['original_language'] = translation_result.get('language')
            result['original_text'] = translation_result.get('original')
        
        return result
    
    def check_suppression(self, entity: str) -> Optional[Dict]:
        """
        Check if entity should trigger verification (Z-score > 3σ).
        Query GDELT + RSS and return suppression analysis.
        """
        # Cost optimization: Only check if volume is anomalous
        if not self.volume_tracker.should_trigger_api_check(entity, threshold_sigma=3.0):
            return None
        
        print(f"[📊 Z-SCORE TRIGGER] '{entity}' volume is >3σ. Checking GDELT + RSS...")
        
        # Get current Mastodon volume
        mastodon_volume = self.volume_tracker.get_current_volume(entity, window_minutes=60)
        
        # Query GDELT (free, unlimited)
        gdelt_count, gdelt_articles = self.gdelt_client.search_articles(entity, timespan="6h")
        
        # Query RSS feeds (ground truth)
        rss_count, rss_articles = self.rss_client.search_feeds(entity)
        
        # Combined mainstream volume
        mainstream_volume = gdelt_count + rss_count
        
        # Check suppression pattern using Legacy Monitor (keep for backward compat)
        suppression_status = self.suppression_monitor.check_entity(
            entity, mastodon_volume, mainstream_volume
        )
        
        # ENHANCED: Use Discriminator if available
        if self.suppression_discriminator:
            # Reconstruct dummy lists (shim)
            inst_map = self.suppression_discriminator.entity_instance_map[entity]
            dummy_mentions = [{'instance': i} for i, c in inst_map.items() for _ in range(c)]
            
            lang_map = self.suppression_discriminator.entity_language_map[entity]
            dummy_posts = [{'language': l, 'content': c} for l, contents in lang_map.items() for c in contents]
            
            discriminator_result = self.suppression_discriminator.calculate_suppression_confidence(
                entity=entity,
                z_score=self.volume_tracker.calculate_z_score(entity),
                mentions=dummy_mentions,
                multilingual_posts=dummy_posts,
                gdelt_count=gdelt_count
            )
            
            suppression_status['confidence'] = discriminator_result.get('confidence')
            suppression_status['breakdown'] = discriminator_result.get('factors')
            
            if discriminator_result.get('confidence', 0) > 75:
                suppression_status['suppressed'] = True
                suppression_status['status'] = 'suppressed' 
        
        # If suppressed for 120+ minutes, perform framing analysis
        if suppression_status.get('suppressed'):
            # Get recent Mastodon posts about this entity (would need to store these)
            mastodon_posts = [f"Post about {entity}"]  # Placeholder
            
            framing_result = self.framing_analyzer.analyze_framing(
                entity, mastodon_posts, gdelt_articles, rss_articles
            )
            
            suppression_status['framing_analysis'] = framing_result
            suppression_status['gdelt_count'] = gdelt_count
            suppression_status['rss_count'] = rss_count
        
        return suppression_status


# Global instance
censorship_detector = CensorshipDetector()
