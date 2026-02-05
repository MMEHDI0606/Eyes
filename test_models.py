import os
from google import genai

GEMINI_API_KEY = "AIzaSyBtmEQK7NXFcBfDELA8dbg7QAE-z3McllM" 
client = genai.Client(api_key=GEMINI_API_KEY)

try:
    print("Testing gemini-1.5-flash...")
    response = client.models.generate_content(
        model='gemini-1.5-flash',
        contents='Hello',
    )
    print("SUCCESS: gemini-1.5-flash works")
except Exception as e:
    print(f"FAILED gemini-1.5-flash: {e}")

try:
    print("Testing models/gemini-1.5-flash...")
    response = client.models.generate_content(
        model='models/gemini-1.5-flash',
        contents='Hello',
    )
    print("SUCCESS: models/gemini-1.5-flash works")
except Exception as e:
    print(f"FAILED models/gemini-1.5-flash: {e}")

try:
    print("Testing gemini-2.0-flash-exp...")
    response = client.models.generate_content(
        model='gemini-2.0-flash-exp',
        contents='Hello',
    )
    print("SUCCESS: gemini-2.0-flash-exp works")
except Exception as e:
    print(f"FAILED gemini-2.0-flash-exp: {e}")
