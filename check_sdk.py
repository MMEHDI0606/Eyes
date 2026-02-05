try:
    from google import genai
    print("google.genai is available")
except ImportError:
    print("google.genai is NOT available")

try:
    import google.generativeai as old_genai
    print("google.generativeai is available")
except ImportError:
    print("google.generativeai is NOT available")
