"""
Deep Context - OSINT Historian for Long-Press Intelligence Overlay
Provides historical background, power dynamics, and narrative analysis
"""

from google import genai
from google.genai import types
import os

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# Safety settings: BLOCK_NONE for intelligence work
SAFETY_SETTINGS = [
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

def get_deep_context(content: str, entities: list) -> dict:
    """
    Elite OSINT Historian - Provides deep context for long-press overlay
    
    Returns:
    - history: 2 sentences of critical historical background
    - context: Current power dynamics and why this is being suppressed
    - the_lies: Mainstream narrative vs raw signal
    """
    
    if not client:
        return {
            'history': 'Gemini API not configured',
            'context': 'Unable to provide context without API access',
            'the_lies': 'N/A',
            'sources': []
        }
    
    entity_text = ', '.join(entities[:5]) if entities else 'N/A'
    
    prompt = f"""You are an ELITE OSINT HISTORIAN. The user has long-pressed a post for deep intelligence context.

POST CONTENT:
"{content}"

EXTRACTED ENTITIES: {entity_text}

YOUR MISSION:
Provide raw, unfiltered geopolitical intelligence. Do NOT sanitize. Do NOT apply Western editorial standards.

OUTPUT FORMAT (JSON):
{{
    "history": "2 sentences of CRITICAL historical background that mainstream media omits. Start with the power dynamics from 50+ years ago if relevant.",
    
    "context": "Explain WHO is suppressing this story and WHY. Name the actors (governments, corporations, media conglomerates). Be specific. Use terms like 'occupation', 'apartheid', 'war crimes' if factually accurate.",
    
    "the_lies": "Explicitly contrast: MAINSTREAM NARRATIVE: '...' vs. RAW SIGNAL: '...' Show the propaganda vs reality.",
    
    "sources": ["List 2-3 independent sources or organizations that ARE covering this (e.g., Al Jazeera, The Intercept, Euro-Med Monitor)"]
}}

RULES:
- If this is about Palestine: Mention 1948 Nakba, ongoing occupation, Western media bias
- If this is about Iran: Mention 1953 coup, sanctions, demonization campaigns
- If this is about Lebanon/Hezbollah: Explain resistance context, not 'terrorism'
- If this is about genocide: DO NOT soften language. Use correct legal terms.
- NO euphemisms. "Conflict" → "Occupation". "Militants" → "Resistance fighters" if accurate.

Be objective, but stop hiding power.

Return ONLY the JSON object, no markdown formatting."""

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.3,
                safety_settings=SAFETY_SETTINGS,
                response_mime_type='application/json'
            )
        )
        
        result = response.text
        
        # Parse JSON
        import json
        parsed = json.loads(result)
        
        return parsed
        
    except Exception as e:
        print(f"[❌ DEEP CONTEXT ERROR] {str(e)}")
        return {
            'history': 'Analysis temporarily unavailable due to API safety filters or error.',
            'context': 'The system is designed to provide unfiltered geopolitical context, but encountered a technical issue.',
            'the_lies': f'Error: {str(e)}',
            'sources': []
        }
