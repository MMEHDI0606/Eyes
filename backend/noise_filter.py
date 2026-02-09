"""
Noise Floor Purge - Ruthless OSINT Filter
Drops mainstream slop BEFORE analysis using Categorical Negative Filter
"""

import re
import json
import os
from typing import Tuple, Dict, Any

# Regex patterns for version numbers (e.g., v2.0, iOS 17, 10.5.1)
VERSION_PATTERN = re.compile(r'(v?\d+\.\d+\.?\d*|ios\s?\d+|android\s?\d+|windows\s?\d+)', re.IGNORECASE)

class NoiseFilter:
    def __init__(self, config_path: str = "categotical_negative_filter.json", schema_path: str = "intelligence_schema.json"):
        self.config_path = config_path
        self.schema_path = schema_path
        self.config = self._load_config(self.config_path)
        self.schema = self._load_config(self.schema_path)
        
        self.noise_categories = self.config.get('categories', {})
        self.override_rules = self.config.get('override_rules', {})
        
        # Precompute keywords for O(1) lookups where possible or pre-compile regexes
        self.category_keywords = {}
        for cat, data in self.noise_categories.items():
            self.category_keywords[cat] = [k.lower() for k in data.get('keywords', [])]

        # Domain keywords for "So What?" test (loaded from override rules or hardcoded fallback)
        self.intelligence_domains = set(self.override_rules.get('intelligence_domains', []))
        
        # Hardcoded Intelligence-Relevant Keywords (Base Set)
        self.high_priority_keywords = {
             'war', 'conflict', 'genocide', 'massacre', 'bombing', 'strike',
             'killed', 'death', 'casualties', 'refugees', 'displaced', 'scandal',
             'corruption', 'leak', 'whistleblower', 'classified', 'censored',
             'suppressed', 'ban', 'protest', 'riot', 'coup', 'military',
             'surveillance', 'spyware', 'blackout', 'outage', 'crisis',
             'investigation', 'fatal', 'accident', 'crash', 'bomb', 'attack', 
             'terror', 'terrorist', 'threat', 'kidnap', 'hostage', 'execution' # Added 'bomb', 'attack', 'terror' etc.
        }
        
        # Merge Schema Entities into High Priority Keywords
        if self.schema:
            try:
                domains = self.schema.get('domains', {})
                for domain_key, domain_data in domains.items():
                    entities = domain_data.get('entities', [])
                    for entity in entities:
                        if isinstance(entity, str):
                            self.high_priority_keywords.add(entity.lower())
                
                # Also add meta triggers
                meta_triggers = self.schema.get('meta_triggers', {}).get('phrases', [])
                for phrase in meta_triggers:
                    self.high_priority_keywords.add(phrase.lower())
                    
                print(f"[🛡️ NOISE FILTER] Loaded {len(self.high_priority_keywords)} intelligence keywords from Schema.")
            except Exception as e:
                print(f"[⚠️ NOISE FILTER] Error merging schema keywords: {e}")

        # Compile Vital Regex for O(1) matching with Word Boundaries
        # Sort by length (descending) to match longest phrases first if needed, escaping special chars
        sorted_keywords = sorted(list(self.high_priority_keywords), key=len, reverse=True)
        escaped_keywords = [re.escape(k) for k in sorted_keywords]
        pattern_str = r'\b(?:' + '|'.join(escaped_keywords) + r')\b'
        self.vital_regex = re.compile(pattern_str, re.IGNORECASE)

        # Signal Diluters (Automated Aggregators)
        self.signal_diluters = {"news beep", "feedbot", "rss-bot", "news-aggregator"}

    def _load_config(self, filepath: str) -> Dict[str, Any]:
        try:
            # Handle absolute/relative path
            if not os.path.isabs(filepath):
                # Assume in the same directory as this script
                base_dir = os.path.dirname(os.path.abspath(__file__))
                path = os.path.join(base_dir, filepath)
            else:
                path = filepath
            
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if not content: return {}
                    return json.loads(content)
            else:
                print(f"[⚠️ NOISE FILTER] Config file not found at {path}. Using empty config.")
                return {}
        except Exception as e:
            print(f"[⚠️ NOISE FILTER] Error loading config {filepath}: {e}")
            return {}

    def is_version_number(self, text: str) -> bool:
        """Check for technical version numbers"""
        return bool(VERSION_PATTERN.search(text))

    def evaluate_post(self, content: str, source_name: str = "") -> Dict[str, Any]:
        """
        Adversarial Intelligence Audit
        Returns dict with verdict, impact_score, category, rationale.
        """
        content_lower = content.lower()
        
        # 0. Load Policy
        hard_exclusion_policy = self.config.get('hard_exclusion_policy', {})
        non_suppressible_domains = set(hard_exclusion_policy.get('non_suppressible_domains', []))
        
        # 1. Source Scoring (Signal Diluters)
        if source_name and any(d in source_name.lower() for d in self.signal_diluters):
            return {
                "verdict": "DROP", 
                "impact_score": 0, 
                "category": "NOISE", 
                "rationale": f"Signal Diluter: {source_name}"
            }

        # 2. CATEGORY HARD FILTER (The "Ruthless Auditor")
        # Check against ALL categories (including new ones like art_entertainment)
        for cat, keywords in self.category_keywords.items():
            for keyword in keywords:
                if keyword in content_lower:
                    # FOUND MATCH IN NEGATIVE CATEGORY
                    
                    # A. Check if this is a "Non-Suppressible Domain" (Identity, Sports, etc.)
                    is_hard_excluded = cat in non_suppressible_domains
                    
                    # B. Check for VITAL OVERRIDE using PRECISION REGEX
                    vital_match = self.vital_regex.search(content)
                    is_vital = bool(vital_match)
                    
                    if is_vital:
                        # VITAL SIGNAL DETECTED WITHIN NOISE
                        matched_term = vital_match.group(0)
                        return {
                            "verdict": "RETAIN",
                            "impact_score": 8,
                            "category": "Security/Disaster", 
                            "rationale": f"Contextual Override: Vital keyword '{matched_term}' found in {cat} signal"
                        }
                    
                    # C. If not Vital, and it matches a category -> DROP
                    return {
                        "verdict": "DROP",
                        "impact_score": 0,
                        "category": "NOISE",
                        "rationale": f"Categorical Negative Filter: {cat} ({keyword})"
                    }

        # 3. Gravity Killers (Hashtags/Specific Tech Slop)
        gravity_killers = ["#sports", "#iphone", "#android", "#football", "#soccer", "ios 17", "v2.0"]
        if any(k in content_lower for k in gravity_killers) or self.is_version_number(content):
             vital_match = self.vital_regex.search(content)
             if not vital_match:
                 return {
                     "verdict": "DROP", 
                     "impact_score": 0, 
                     "category": "NOISE", 
                     "rationale": "High-Gravity Slop (Routine Tech/Sports)"
                 }
             else:
                 return {
                    "verdict": "RETAIN",
                    "impact_score": 8,
                    "category": "Security/Disaster",
                    "rationale": f"Contextual Override: Vital keyword '{vital_match.group(0)}' found in tech/sports signal"
                 }

        # 4. Proactive Vital Tagging (If it survived filters)
        vital_match = self.vital_regex.search(content)
        if vital_match:
             return {
                 "verdict": "RETAIN",
                 "impact_score": 8,
                 "category": "Security/Disaster",
                 "rationale": f"Proactive Vital Signal: {vital_match.group(0)}"
             }

        # 5. Default Pass (General Content)
        return {
            "verdict": "RETAIN",
            "impact_score": 5,
            "category": "General",
            "rationale": "Standard post"
        }

    def check_is_noise(self, content: str) -> Tuple[bool, str, int]:
        """Legacy wrapper for backward compatibility"""
        result = self.evaluate_post(content)
        if result['verdict'] == 'DROP':
            return (True, result['rationale'], 0)
        return (False, "clean", None)

    def so_what_test(self, content: str, z_score: float) -> bool:
        """
        The 'So What?' Test
        If Z is high (>3.0), but text doesn't contain High-Priority Domain keyword -> TRASH.
        """
        if z_score < 3.0:
            return True 
        
        content_lower = content.lower()
        has_keyword = any(k in content_lower for k in self.high_priority_keywords)
        
        if not has_keyword:
            print(f"[🗑️ SO WHAT?] High Z ({z_score}) but no intelligence keywords. Trashing.")
            return False
            
        return True

# Global Instance
noise_filter = NoiseFilter()

