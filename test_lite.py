import os
from google import genai
import traceback

GEMINI_API_KEY = "AIzaSyBtmEQK7NXFcBfDELA8dbg7QAE-z3McllM"
client = genai.Client(api_key=GEMINI_API_KEY)

try:
    print("Testing gemini-2.0-flash-lite-001...")
    response = client.models.generate_content(
        model='gemini-2.0-flash-lite-001',
        contents='Hello',
    )
    print(f"SUCCESS: {response.text}")
except Exception as e:
    print(f"FAILED: {e}")
