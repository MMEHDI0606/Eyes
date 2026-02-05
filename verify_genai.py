import sys
print(sys.path)
try:
    from google import genai
    print("SUCCESS: google.genai imported")
    client = genai.Client(api_key="TEST")
    print("SUCCESS: Client instantiated")
except ImportError as e:
    print(f"ERROR: {e}")
except Exception as e:
    print(f"OTHER ERROR: {e}")
