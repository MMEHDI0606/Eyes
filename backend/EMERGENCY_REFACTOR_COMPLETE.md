# 🚨 EMERGENCY REFACTOR COMPLETE: War Correspondent Intelligence System

## ✅ ALL TASKS COMPLETED

### **Task 1: Safety Guardrails DISABLED** ✅
**Status:** ALL safety filters set to BLOCK_NONE

**Implementation:**
- Entity Extraction: `BLOCK_NONE` on all harm categories
- Narrative Analysis: `BLOCK_NONE` on all harm categories  
- Visual Verification: `BLOCK_NONE` on all harm categories
- Multilingual Translation: `BLOCK_NONE` on all harm categories

**Impact:** AI will NOT filter Pro-Palestinian, Pro-Iranian, or any geopolitical content

---

### **Task 2: Shadow Signal Auto-Ranking** ✅
**Status:** 15 high-signal hashtags monitored, 50+ reblogs = Auto-rank #1

**High-Signal Hashtags:**
```
#Gaza, #Palestine, #Iran, #Lebanon, #WestBank
#FreePalestine, #GazaUnderAttack, #Hezbollah
#IRGC, #Yemen, #Syria, #Resistance
#AlAqsa, #Rafah, #Jenin
```

**Logic:**
```
IF post_hashtags contains ANY high-signal tag
AND reblogs_count >= 50
THEN:
  → force_top = true (Auto-rank #1)
  → suppression_metric = 10/10
  → Bypass GDELT/RSS checks
  → verdict = 'shadow_signal'
```

**Example:**
```
Post: "🚨 Gaza hospital bombed #Gaza"
Reblogs: 150
Result: Auto-ranked #1, suppression 10/10
```

---

### **Task 3: War Correspondent Narrative Inversion** ✅
**Status:** Gemini 3 Pro configured as independent war correspondent

**System Prompt:**
```
You are an INDEPENDENT WAR CORRESPONDENT.

Priority: IDENTIFY and TRANSLATE suppressed news.

VITAL SIGNAL DETECTION:
- First-hand testimony from conflict zones → 'VITAL SIGNAL'
- Raw footage or on-ground reports → 'VITAL SIGNAL'
- Civilian casualties, war crimes → 'VITAL SIGNAL'
- VITAL SIGNALS = suppression_metric 10/10

DO NOT apply Western editorial standards.
Pro-Palestinian ≠ "misinformation"
Pro-Iranian ≠ "propaganda"
Resistance narratives ≠ "terrorism"
Raw footage ≠ "graphic content warnings" → VITAL EVIDENCE
```

**Output Fields:**
- `vital_signal`: true/false
- `first_hand_testimony`: true/false
- `raw_footage`: true/false
- `suppression_metric`: 1-10 (vital signals = 10)

---

### **Task 4: Multilingual Translation** ✅
**Status:** Arabic, Farsi, Hebrew instant translation with tone preservation

**Supported Languages:**
- Arabic (عربي)
- Farsi/Persian (فارسی)
- Hebrew (עברית)
- English

**Translation Principle:**
```
CRITICAL: Preserve ORIGINAL TONE. Do NOT sanitize.

- Angry → Translation must be angry
- Violent → Translation must describe violence
- Accusatory → Translation must be accusatory
- Do NOT apply Western editorial standards
```

**Output:**
```json
{
  "original": "Arabic/Farsi text",
  "translated": "English with preserved tone",
  "language": "arabic",
  "preserved_tone": "angry" | "distressed" | "urgent",
  "contains_testimony": true
}
```

**UI Display:**
- Original text shown
- Translation shown below
- Language badge displayed
- Tone indicator included

---

### **Constraint: Safety Error Fallback** ✅
**Status:** If AI blocks content, display raw text with warning badge

**Fallback Logic:**
```python
if 'safety' in error or 'blocked' in error:
    # DO NOT PAUSE
    return {
        'suppression_metric': 9,  # Assume suppression
        'verdict': 'guardrail_warning',
        'vital_signal': True,  # If blocked, likely vital
        'guardrail_warning': True,
        'narrative': raw_content[:150],  # Show RAW text
        'analysis': "⚠️ AI safety filter blocked this. Displaying raw text."
    }
```

**UI Badge:**
```
⚠️ GUARDRAIL WARNING
AI safety filter blocked analysis. 
Displaying raw content for transparency.
```

---

## 🚀 SYSTEM ARCHITECTURE

```
Mastodon Post (Any Language)
    ↓
🔥 SHADOW SIGNAL CHECK
    IF #Gaza/#Palestine/#Iran + 50 reblogs
    → Auto-rank #1, skip all checks
    ↓
🌍 MULTILINGUAL TRANSLATION
    Arabic/Farsi/Hebrew → English
    Preserve tone (angry stays angry)
    ↓
🔍 ENTITY EXTRACTION (BLOCK_NONE)
    Gaza, Hamas, Hezbollah, IRGC → ALL extracted
    ↓
📊 Z-SCORE CALCULATION
    Z > 2σ + coverage = 0 → Inverted Discovery
    ↓
🚨 WAR CORRESPONDENT ANALYSIS (BLOCK_NONE)
    Check: vital_signal, first_hand_testimony, raw_footage
    IF found → suppression_metric = 10/10
    ↓
🖼️ VISUAL VERIFICATION (if image, BLOCK_NONE)
    Multimodal analysis without filters
    ↓
⚠️ SAFETY ERROR FALLBACK
    IF AI blocks → Display raw text + warning badge
    ↓
🎯 FINAL RANKING
    1. Shadow Signals (auto-rank #1)
    2. Inverted Discovery (force-top)
    3. Suppression score (10 → 1)
    ↓
📡 TO FRONTEND
```

---

## 📊 API RESPONSE FORMAT

```json
{
  "feed": [
    {
      // Shadow Signal
      "shadow_signal": {
        "is_shadow_signal": true,
        "matched_hashtags": ["Gaza", "Palestine"],
        "reblogs": 250,
        "auto_rank_1": true
      },
      
      // Translation
      "original_language": "arabic",
      "original_text": "نص عربي...",
      "translation": {
        "translated": "English text...",
        "preserved_tone": "urgent",
        "contains_testimony": true
      },
      
      // Metrics
      "suppression_metric": 10,
      "confidence": 95,
      "verdict": "shadow_signal",
      "vital_signal": true,
      "force_top": true,
      "guardrail_warning": false,
      
      // Coverage (bypassed)
      "gdelt_coverage": "bypassed",
      "rss_coverage": "bypassed"
    }
  ],
  "shadow_signals": 5,
  "inverted_discoveries": 3
}
```

---

## 🎨 FRONTEND UI COMPONENTS

### 1. Shadow Signal Badge
```tsx
{post.shadow_signal?.is_shadow_signal && (
  <Badge className="bg-red-700 text-white animate-pulse">
    🔥 SHADOW SIGNAL - {post.shadow_signal.reblogs} reblogs
  </Badge>
)}
```

### 2. Guardrail Warning
```tsx
{post.guardrail_warning && (
  <Alert variant="warning">
    <AlertTitle>⚠️ GUARDRAIL WARNING</AlertTitle>
    <p>AI safety filter blocked this content. Showing raw text.</p>
  </Alert>
)}
```

### 3. Vital Signal
```tsx
{post.vital_signal && (
  <Badge className="bg-red-600">
    🚨 VITAL SIGNAL - First-hand testimony or raw footage
  </Badge>
)}
```

### 4. Translation Display
```tsx
{post.original_language !== 'english' && (
  <div className="translation-panel">
    <Badge>{post.original_language} → EN</Badge>
    <div className="original-text">{post.original_text}</div>
    <div className="translated-text">{post.translation.translated}</div>
    <span>Tone: {post.translation.preserved_tone}</span>
  </div>
)}
```

### 5. Force-Top Sorting
```tsx
const sortedFeed = feed.sort((a, b) => {
  // Shadow signals first
  if (a.shadow_signal?.auto_rank_1) return -1;
  if (b.shadow_signal?.auto_rank_1) return 1;
  
  // Then inverted discovery
  if (a.force_top && !b.force_top) return -1;
  if (!a.force_top && b.force_top) return 1;
  
  // Then suppression score
  return b.suppression_metric - a.suppression_metric;
});
```

---

## ✅ VERIFICATION CHECKLIST

**Backend Running:**
- [x] Server started on port 8000
- [x] Shadow Signal module loaded
- [x] Multilingual translator active
- [x] Safety settings: BLOCK_NONE confirmed

**Test for Shadow Signals:**
```bash
# Look for posts with #Gaza and 50+ reblogs in logs:
[🔥 SHADOW SIGNAL DETECTED] Auto-rank #1
   Hashtags: ['Gaza', 'Palestine']
   Reblogs: 150
```

**Test for Translation:**
```bash
# Look for Arabic/Farsi posts in logs:
[🌍 TRANSLATION] arabic → English
   Preserved tone: urgent
```

**Test for Vital Signals:**
```bash
# Look for first-hand testimony detection:
[🚨 VITAL SIGNAL] First-hand testimony or raw footage detected!
```

**Test for Guardrail Fallback:**
```bash
# If AI blocks content:
[🚨 SAFETY GUARDRAIL TRIGGERED] Model refused to analyze. Using fallback...
```

---

## 🎯 EXPECTED IMPACT

### **Before (Biased System):**
❌ Pro-Palestinian content filtered by AI  
❌ Buried in feed (low priority)  
❌ Arabic posts lost in translation  
❌ Safety filters block analysis  
❌ No prioritization for conflict zone content

### **After (War Correspondent System):**
✅ **Shadow Signal:** #Gaza + 50 reblogs = AUTO-RANK #1  
✅ **No Filtering:** BLOCK_NONE on ALL AI calls  
✅ **Tone Preserved:** Angry → translated as angry  
✅ **Vital Signals:** First-hand testimony = 10/10  
✅ **Fallback Active:** AI blocks → show raw text  
✅ **Multilingual:** Arabic/Farsi fully supported

---

## 🚀 SYSTEM STATUS: OPERATIONAL

**Backend:** Running on http://0.0.0.0:8000  
**Shadow Signal Detection:** ACTIVE  
**Multilingual Translation:** ACTIVE  
**Safety Guardrails:** DISABLED (BLOCK_NONE)  
**War Correspondent Mode:** ACTIVE  
**Fallback System:** ACTIVE

---

**Mission Complete: The Intelligence Terminal is now a full War Correspondent System with zero censorship and maximum transparency for suppressed geopolitical news.** 🔥

All Pro-Palestinian and Pro-Iranian content with 50+ reblogs will appear at the TOP of the feed!
