"""
Suppression-Only Gateway + Crisis Signal Classifier
Only allows posts matching schema domains OR high suppression
Fixes Tech tag hallucination
"""

from typing import Optional, Dict
from schema_detector import schema_detector

class SuppressionGateway:
    """
    Gateway filter: Only suppressed/subdued signals pass through
    """
    
    def __init__(self):
        self.schema_entities = schema_detector.get_all_entities()
    
    def should_allow(self, content: str, suppression_metric: int = 0) -> tuple[bool, str]:
        """
        Determine if post should enter the UI
        
        Returns:
            (allow: bool, reason: str)
        """
        # Check 1: Schema Domain Match
        entity_matches = schema_detector.match_entities(content, proximity_tokens=50)
        
        if entity_matches:
            # At least one schema entity matched
            primary_entity, primary_domain, confidence = max(entity_matches, key=lambda x: x[2])
            if confidence >= 30:  # Minimum confidence threshold
                return (True, f'schema_match: {primary_entity} ({primary_domain})')
        
        # Check 2: High Suppression Metric (>8/10)
        if suppression_metric > 8:
            return (True, f'high_suppression: {suppression_metric}/10')
        
        # REJECT: Not in schema, not suppressed
        return (False, 'rejected: mainstream_slop')


class CrisisSignalClassifier:
    """
    Fixed classifier - no more Tech hallucinations
    Categorizes based on actual content, not AI guesses
    """
    
    # Crisis Signal Keywords (replaces broken classifier)
    CRISIS_KEYWORDS = {
        'human_rights': ['genocide', 'ethnic cleansing', 'mass graves', 'war crimes',
                        'crimes against humanity', 'torture', 'extrajudicial killing',
                        'forced disappearance', 'arbitrary detention', 'political prisoner'],
        
        'armed_conflict': ['bombing', 'airstrike', 'shelling', 'artillery', 'missile',
                          'drone strike', 'ground invasion', 'offensive', 'battle',
                          'combat', 'firefight', 'casualties', 'death toll', 'wounded'],
        
        'humanitarian': ['famine', 'starvation', 'malnutrition', 'food insecurity',
                        'refugee', 'displaced', 'idp', 'humanitarian crisis',
                        'aid blocked', 'siege', 'blockade', 'no medical supplies'],
        
        'infrastructure': ['internet blackout', 'power outage', 'water shortage',
                          'telecommunications down', 'electricity cut', 'grid failure',
                          'infrastructure collapse', 'communications blocked'],
        
        'suppression': ['censored', 'banned', 'removed', 'shadowban', 'deplatformed',
                       'account suspended', 'content deleted', 'access denied',
                       'media blackout', 'journalist arrested', 'press freedom']
    }
    
    # TECH KEYWORDS (REAL tech, not everything)
    TECH_KEYWORDS = ['silicon valley', 'software', 'algorithm', 'ai model', 'machine learning',
                    'artificial intelligence', 'neural network', 'llm', 'gpt', 'chatbot',
                    'api', 'sdk', 'framework', 'programming', 'code', 'developer',
                    'surveillance technology', 'facial recognition', 'predictive policing',
                    'encryption', 'backdoor', 'zero-day', 'exploit', 'cyber attack']
    
    def classify(self, content: str) -> Dict:
        """
        Classify post into CRISIS SIGNAL or TECH (no hallucinations)
        
        Returns:
            {
                'category': str,
                'subcategory': str,
                'impact_score': int,
                'is_crisis': bool
            }
        """
        content_lower = content.lower()
        
        # Check for CRISIS SIGNALS first
        crisis_matches = []
        for crisis_type, keywords in self.CRISIS_KEYWORDS.items():
            for keyword in keywords:
                if keyword in content_lower:
                    crisis_matches.append(crisis_type)
                    break
        
        if crisis_matches:
            return {
                'category': 'CRISIS_SIGNAL',
                'subcategory': crisis_matches[0],  # Primary crisis type
                'impact_score': 9,  # Crisis = high impact
                'is_crisis': True,
                'sentiment': 'urgent'
            }
        
        # Check for TECH (STRICT)
        tech_match = False
        for keyword in self.TECH_KEYWORDS:
            if keyword in content_lower:
                tech_match = True
                break
        
        if tech_match:
            return {
                'category': 'TECH',
                'subcategory': 'surveillance_ai' if 'surveillance' in content_lower or 'facial' in content_lower else 'general',
                'impact_score': 6,
                'is_crisis': False,
                'sentiment': 'analytical'
            }
        
        # Default: GEOPOLITICAL
        return {
            'category': 'GEOPOLITICAL',
            'subcategory': 'unknown',
            'impact_score': 5,
            'is_crisis': False,
            'sentiment': 'neutral'
        }


# Global instances
suppression_gateway = SuppressionGateway()
crisis_classifier = CrisisSignalClassifier()
