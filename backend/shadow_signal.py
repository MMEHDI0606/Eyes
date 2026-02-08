"""
Shadow Signal Detection & Multilingual Translation
Surfaces suppressed geopolitical content
"""

from typing import Dict, List, Optional
from google import genai
from google.genai import types
import os

# Import Gemini client from parent module
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# High-Signal Hashtags for Shadow-Signal Discovery
HIGH_SIGNAL_HASHTAGS = [
    'Gaza', 'Palestine', 'Iran', 'Lebanon', 'WestBank',
    'FreePalestine', 'GazaUnderAttack', 'Hezbollah',
    'IRGC', 'Yemen', 'Syria', 'Resistance',
    'AlAqsa', 'Rafah', 'Jenin'
]

SHADOW_SIGNAL_REBLOGS_THRESHOLD = 50


class MultilingualTranslator:
    """Instant translation for Arabic, Farsi, Hebrew posts while preserving original tone"""
    
    @staticmethod
    def translate_with_context(text: str, detected_language: str = None) -> Dict:
        """
        Translate non-English text while preserving original tone and emotion.
        
        Returns:
            {
                'original': str,
                'translated': str,
                'language': str,
                'preserved_tone': str
            }
        """
        if not gemini_client:
            return {
                'original': text,
                'translated': text,
                'language': 'unknown',
                'preserved_tone': 'neutral'
            }
        
        # Check if text contains Arabic, Farsi, or Hebrew characters
        has_arabic = any('\u0600' <= c <= '\u06FF' for c in text)
        has_farsi = any('\u0600' <= c <= '\u06FF' for c in text)  # Farsi uses Arabic script
        has_hebrew = any('\u0590' <= c <= '\u05FF' for c in text)
        
        if not (has_arabic or has_farsi or has_hebrew):
            # Assume English, no translation needed
            return {
                'original': text,
                'translated': text,
                'language': 'english',
                'preserved_tone': 'original'
            }
        
        language = detected_language or ('arabic' if has_arabic else 'farsi' if has_farsi else 'hebrew')
        
        prompt = f"""You are a war correspondent translator.

CRITICAL: Preserve the ORIGINAL TONE and EMOTION. Do NOT sanitize.

- If the original is angry → Translation must be angry
- If the original describes violence → Translation must describe violence
- If the original is accusatory → Translation must be accusatory
- Do NOT apply Western editorial standards

Original Text ({language}):
{text}

Translate to English while preserving:
1. Original emotional tone
2. Political terminology (do not soften)
3. Urgency and intensity

Return JSON:
{{
    "translated": "English translation with preserved tone",
    "language": "{language}",
    "preserved_tone": "angry" | "distressed" | "urgent" | "accusatory" | "neutral",
    "contains_testimony": true | false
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
                            category='HARM_CATEGORY_DANGEROUS_CONTENT',
                            threshold='BLOCK_NONE'
                        ),
                    ]
                )
            )
            
            import json
            result = json.loads(response.text)
            
            return {
                'original': text,
                'translated': result.get('translated', text),
                'language': result.get('language', language),
                'preserved_tone': result.get('preserved_tone', 'unknown'),
                'contains_testimony': result.get('contains_testimony', False)
            }
            
        except Exception as e:
            # FALLBACK: Return original text if translation fails
            print(f"[⚠️ TRANSLATION ERROR]: {e}")
            return {
                'original': text,
                'translated': f"[Translation unavailable] {text}",
                'language': language,
                'preserved_tone': 'unknown',
                'error': str(e)
            }


class ShadowSignalFetcher:
    """Fetches high-signal geopolitical posts from specific hashtags"""
    
    @staticmethod
    def check_is_shadow_signal(post: Dict) -> Dict:
        """
        Check if a post qualifies as Shadow Signal.
        
        Criteria:
        - Contains HIGH_SIGNAL_HASHTAGS
        - Reblogs > SHADOW_SIGNAL_REBLOGS_THRESHOLD
        
        Returns:
            {
                'is_shadow_signal': bool,
                'matched_hashtags': List[str],
                'reblogs': int,
                'auto_rank_1': bool
            }
        """
        tags = post.get('tags', [])
        tag_names = [tag.get('name', '').lower() if isinstance(tag, dict) else str(tag).lower() for tag in tags]
        
        # Check for high-signal hashtags
        matched_hashtags = [
            tag for tag in HIGH_SIGNAL_HASHTAGS 
            if tag.lower() in tag_names
        ]
        
        reblogs = post.get('reblogs_count', 0)
        
        # Shadow Signal criteria
        is_shadow_signal = len(matched_hashtags) > 0 and reblogs >= SHADOW_SIGNAL_REBLOGS_THRESHOLD
        
        if is_shadow_signal:
            print(f"[🔥 SHADOW SIGNAL] Found high-engagement post: {matched_hashtags} ({reblogs} reblogs)")
        
        return {
            'is_shadow_signal': is_shadow_signal,
            'matched_hashtags': matched_hashtags,
            'reblogs': reblogs,
            'auto_rank_1': is_shadow_signal,  # Auto-rank #1 if shadow signal
            'bypasses_checks': is_shadow_signal  # Bypasses mainstream checks
        }
