import os
from google import genai

GEMINI_API_KEY = "AIzaSyBtmEQK7NXFcBfDELA8dbg7QAE-z3McllM"
client = genai.Client(api_key=GEMINI_API_KEY)

try:
    print("Listing models...")
    # The SDK method to list models might differ, usually client.models.list()
    # It returns an iterator
    for m in client.models.list():
        print(f"Model: {m.name}")
except Exception as e:
    print(f"Error listing models: {e}")
