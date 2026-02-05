import google.generativeai as genai
import json
import os
from typing import List, Dict

# CONFIGURATION
# In a production app, use os.environ["GEMINI_API_KEY"]
GEMINI_API_KEY = "AIzaSyBtmEQK7NXFcBfDELA8dbg7QAE-z3McllM" 
genai.configure(api_key=GEMINI_API_KEY)

# Initialize Model (Gemini Pro or Gemini 1.5 Flash if available)
model = genai.GenerativeModel('gemini-1.5-flash')

def analyze_feed_batch(posts: List[Dict]) -> Dict:
    """
    Analyzes a batch of posts using Gemini 3 to find contradictions, summaries, and bias.
    """
    
    # Limit context to save tokens/latency
    context_text = ""
    for p in posts[:20]: # Analyze top 20 recent posts
        context_text += f"- [{p['author_name']} (@{p['author_handle']})] ({p['category']}): {p['content']}\n"

    prompt = f"""
    You are an AI Intelligence Analyst for a News Feed called "EYES".
    
    SYSTEM INSTRUCTIONS:
    1. Analyze the following Mastodon posts.
    2. Identify the MAIN NARRATIVE (what is everyone talking about?).
    3. Perform "CONTRADICTION MAPPING": If Journalist A says X and Journalist B says Y, flag it.
    4. Calculate a "GLOBAL BIAS SCORE" (-10 = Left, +10 = Right, 0 = Neutral) based on the aggregate sentiment.
    5. Return valid JSON only.

    INPUT POSTS:
    {context_text}

    OUTPUT FORMAT (JSON):
    {{
      "main_narrative": "One sentence summary of the verified facts.",
      "contradictions": [
         {{ "claim_a": "...", "source_a": "...", "claim_b": "...", "source_b": "..." }}
      ],
      "bias_score": 0,
      "executive_brief": "3 bullet points summarizing the 'Signal' from the noise."
    }}
    """

    try:
        response = model.generate_content(prompt)
        # Clean response to ensure JSON
        text = response.text.strip()
        if text.startswith("```json"):
            text = text[7:-3]
        return json.loads(text)
    except Exception as e:
        print(f"Gemini Analysis Failed: {e}")
        return {
            "main_narrative": "Analysis unavailable.",
            "contradictions": [],
            "bias_score": 0,
            "executive_brief": "Could not generate briefing."
        }
