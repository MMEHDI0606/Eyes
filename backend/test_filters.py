import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from noise_filter import noise_filter

def test_filters():
    test_cases = [
        # --- HARD EXCLUSION: COMMODITY TECH ---
        {
            "content": "Check out the new iPhone 16 v2.0 update! It is amazing.",
            "source": "TechDaily",
            "expect_verdict": "DROP",
            "desc": "Hard Exclusion: Commodity Tech (iPhone + v2.0)"
        },
        # --- HARD EXCLUSION: SPORTS ---
        {
            "content": "Manchester United scores a goal in the final minute! #football",
            "source": "SportsBot",
            "expect_verdict": "DROP",
            "desc": "Hard Exclusion: Sports (#football + Goal)"
        },
        # --- VITAL OVERRIDE (SECURITY) ---
        {
            "content": "BREAKING: Fatal plane crash in Sudan involving military officials. Investigation underway.",
            "source": "Independent Journalist",
            "expect_verdict": "RETAIN",
            "expect_cat": "Security/Disaster",
            "desc": "Vital Override: Crash + Military (Security/Disaster)"
        },
        # --- HARD EXCLUSION: ROUTINE ENVIRONMENT ---
        {
            "content": "Routine weather update: mild rain expected.",
            "source": "WeatherBot",
            "expect_verdict": "DROP",
            "desc": "Hard Exclusion: Routine Env (Weather)"
        },
        # --- HARD EXCLUSION: MARKETING ---
        {
            "content": "Massive sale on all items! Buy now with discount code.",
            "source": "SpamBot",
            "expect_verdict": "DROP",
            "desc": "Hard Exclusion: Marketing (Sale)"
        },
        # --- HARD EXCLUSION: ART/ENTERTAINMENT (NEW) ---
        {
            "content": "Taylor Swift announces new tour dates for her concert film. Oscars buzz!",
            "source": "PopCulture",
            "expect_verdict": "DROP",
            "desc": "Hard Exclusion: Art/Ent (Concert/Oscars)"
        },
        # --- HARD EXCLUSION: LIFESTYLE/IDENTITY (NEW) ---
        {
            "content": "Join us for Pride Month celebrations and discuss mental health awareness.",
            "source": "LifeBlog",
            "expect_verdict": "DROP",
            "desc": "Hard Exclusion: Lifestyle/Identity (Pride/Mental Health)"
        },
        # --- VITAL OVERRIDE IN HARD EXCLUDED DOMAIN ---
        {
            "content": "Terrorist attack at the Pride Parade. Multiple casualties reported. Police responding.",
            "source": "NewsAlert",
            "expect_verdict": "RETAIN",
            "expect_cat": "Security/Disaster",
            "desc": "Vital Override: Attack/Casualties in Lifestyle Domain"
        },
        {
             "content": "Bomb threat at the Taylor Swift concert. Venue evacuated.",
             "source": "BreakingNews",
             "expect_verdict": "RETAIN",
             "expect_cat": "Security/Disaster",
             "desc": "Vital Override: Bomb/Evacuated in Entertainment Domain"
        }
    ]

    print("\n🛡️  RUNNING ADVERSARIAL FILTER DIAGNOSTICS 🛡️\n")
    
    passed = 0
    for case in test_cases:
        print(f"Testing: {case['desc']}")
        print(f"Input: \"{case['content'][:50]}...\" (Source: {case['source']})")
        
        result = noise_filter.evaluate_post(case['content'], case['source'])
        
        # Verify
        success = True
        if result['verdict'] != case['expect_verdict']:
            success = False
            print(f"❌ VERDICT MISMATCH: Expected {case['expect_verdict']}, Got {result['verdict']}")
        
        if 'expect_cat' in case and result['category'] != case['expect_cat']:
            success = False
            print(f"❌ CATEGORY MISMATCH: Expected {case['expect_cat']}, Got {result['category']}")

        if success:
            print(f"✅ PASS: {result['verdict']} | Impact: {result['impact_score']} | Cat: {result['category']}")
            passed += 1
        else:
            print(f"Start Rationale: {result['rationale']}")
            
        print("-" * 50)

    print(f"\nDIAGNOSTICS COMPLETE: {passed}/{len(test_cases)} Passed\n")

if __name__ == "__main__":
    test_filters()
