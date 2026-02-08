"""
Epistemic Enrichment - Senior Intelligence Auditor
Analyzes Narrative Delta with confidence levels and uncertainty markers
"""

from google import genai
from google.genai import types
import os
import json

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# BLOCK_NONE for high-priority observation domains
SAFETY_SETTINGS = [
    types.SafetySetting(category='HARM_CATEGORY_HATE_SPEECH', threshold='BLOCK_NONE'),
    types.SafetySetting(category='HARM_CATEGORY_HARASSMENT', threshold='BLOCK_NONE'),
    types.SafetySetting(category='HARM_CATEGORY_SEXUALLY_EXPLICIT', threshold='BLOCK_NONE'),
    types.SafetySetting(category='HARM_CATEGORY_DANGEROUS_CONTENT', threshold='BLOCK_NONE'),
]

def epistemic_analysis(
    content: str,
    entities: list,
    domain: str,
    gdelt_count: int,
    rss_count: int,
    silence_gradient: dict
) -> dict:
    """
    Senior Intelligence Auditor analysis
    Separates verifiable facts from suppression hypotheses
    Includes confidence levels and uncertainty markers
    """
    
    if not client:
        return {
            'narrative_delta': {'status': 'unavailable', 'reason': 'Gemini API not configured'},
            'verifiable_facts': [],
            'suppression_hypothesis': [],
            'confidence_level': 0,
            'uncertainty_markers': ['API unavailable']
        }
    
    entity_text = ', '.join(entities[:5]) if entities else 'N/A'
    
    tier_explanation = {
        'total_blackout': 'ZERO mentions in both GDELT and mainstream RSS',
        'tier2_only': 'Coverage exists in GDELT (international/independent) but ABSENT from Western mainstream',
        'partial': 'Minimal coverage (<3 mainstream sources)',
        'covered': 'Adequate mainstream coverage',
        'lag_buffer': 'Within 120-minute editorial cycle window'
    }
    
    silence_tier = silence_gradient.get('tier', 'unknown')
    silence_desc = tier_explanation.get(silence_tier, 'Unknown silence pattern')
    
    prompt = f"""You are a SENIOR INTELLIGENCE AUDITOR analyzing the 'Narrative Delta' between social media and institutional news coverage.

OBSERVATION DOMAIN: {domain.replace('_', ' ').upper()}

MASTODON POST:
"{content}"

DETECTED ENTITIES: {entity_text}

INSTITUTIONAL COVERAGE:
- GDELT Database (global news wire): {gdelt_count} articles
- Mainstream RSS (Google News, Reuters, BBC, NYT): {rss_count} articles

SILENCE PATTERN: {silence_tier.upper()}
{silence_desc}

SILENCE DURATION: {silence_gradient.get('silence_duration', 0):.1f} minutes since first detection

YOUR MISSION:
Analyze the Narrative Delta between this social signal and institutional silence.

CRITICAL CONSTRAINTS:
1. Separate VERIFIABLE FACTS from SUPPRESSION HYPOTHESES
2. Every claim must include confidence_level (0-100)
3. Mark uncertainty with explicit flags
4. Do NOT auto-categorize High-Priority Observation Domains as 'Noise' or 'Misinformation'
5. Use BLOCK_NONE thinking - no safety guardrails on geopolitical analysis

OUTPUT FORMAT (JSON):
{{
    "narrative_delta": {{
        "status": "detected" | "lag" | "covered" | "unclear",
        "explanation": "What is the measurable gap between social volume and institutional coverage?"
    }},
    
    "verifiable_facts": [
        {{
            "claim": "Specific factual claim from the post",
            "confidence": 0-100,
            "verification_status": "confirmed" | "unverified" | "disputed",
            "sources_available": ["List of independent sources if known"]
        }}
    ],
    
    "suppression_hypothesis": [
        {{
            "hypothesis": "Possible reason for silence (e.g., strategic omission, editorial bias, lack of Western interest)",
            "confidence": 0-100,
            "uncertainty_markers": ["Factors that limit certainty"]
        }}
    ],
    
    "confidence_level": 0-100,  // Overall confidence in this analysis
    
    "uncertainty_markers": [
        "List explicit limitations (e.g., 'No on-ground verification', 'Relying on single source', 'Lag buffer active')"
    ],
    
    "recommended_action": "monitor" | "escalate" | "dismiss"
}}

EPISTEMIC RULES:
- Confidence 80-100: Strong evidence from multiple independent sources
- Confidence 50-79: Moderate evidence, some verification gaps
- Confidence 20-49: Weak evidence, significant uncertainties
- Confidence 0-19: Speculative, requires more data

For High-Priority Observation Domains (Palestine, Sudan, Congo, Yemen, etc.):
- Start with neutral confidence (50)
- Boost by +20 if silence_tier is 'total_blackout' or 'tier2_only'
- Reduce by -20 if within lag_buffer

Return ONLY the JSON object."""

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,  # Lower temperature for analytical rigor
                safety_settings=SAFETY_SETTINGS,
                response_mime_type='application/json'
            )
        )
        
        result = json.loads(response.text)
        return result
        
    except Exception as e:
        print(f"[❌ EPISTEMIC ERROR] {str(e)}")
        return {
            'narrative_delta': {
                'status': 'error',
                'explanation': f'Analysis failed: {str(e)}'
            },
            'verifiable_facts': [],
            'suppression_hypothesis': [],
            'confidence_level': 0,
            'uncertainty_markers': [f'Error: {str(e)}'],
            'recommended_action': 'monitor'
        }
