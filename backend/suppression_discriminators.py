"""
Suppression Discriminators - Multi-Factor Validation
Replaces single Z-score threshold with composite confidence scoring
"""

import numpy as np
from typing import List, Dict, Tuple
from collections import defaultdict
from datetime import datetime
import re

class SuppressionDiscriminator:
    """
    Distinguishes genuine suppression from localized noise using:
    1. Instance Entropy (cross-instance spread)
    2. Semantic Convergence (cross-language narrative similarity)
    3. Sanitized Uptake (government/PR wire presence)
    4. Velocity Z-score (as supporting factor)
    """
    
    def __init__(self):
        # Track entity mentions by instance
        self.entity_instance_map = defaultdict(lambda: defaultdict(int))
        
        # Track multilingual mentions
        self.entity_language_map = defaultdict(lambda: defaultdict(list))
        
    def calculate_instance_entropy(self, entity: str, mentions: List[Dict]) -> float:
        """
        Instance Entropy: Measure cross-instance spread
        
        High entropy = distributed consensus (genuine event)
        Low entropy = single-instance spam (localized noise)
        
        Returns: 0-1 scale
        """
        instance_counts = defaultdict(int)
        
        for mention in mentions:
            instance = mention.get('instance', 'unknown')
            instance_counts[instance] += 1
        
        if len(instance_counts) == 0:
            return 0.0
        
        # Calculate Shannon entropy
        total = sum(instance_counts.values())
        probabilities = [count / total for count in instance_counts.values()]
        
        if len(probabilities) == 1:
            # Single instance = low entropy
            return 0.1
        
        entropy = -sum(p * np.log2(p) if p > 0 else 0 for p in probabilities)
        
        # Normalize: max entropy = log2(n_instances)
        max_entropy = np.log2(len(instance_counts))
        normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0
        
        # Boost if >3 instances
        if len(instance_counts) >= 3:
            normalized_entropy = min(normalized_entropy * 1.2, 1.0)
        
        return normalized_entropy
    
    def calculate_semantic_convergence(
        self, 
        entity: str, 
        multilingual_posts: List[Dict]
    ) -> float:
        """
        Semantic Convergence: Cross-language narrative similarity
        
        Checks if Arabic, Farsi, Urdu, English posts converge on same narrative
        
        Method:
        - Extract keywords from each language
        - Check for role/action convergence (bombing vs protest vs election)
        - High convergence = same story across languages
        
        Returns: 0-1 scale
        """
        if len(multilingual_posts) < 2:
            return 0.3  # Default low convergence
        
        # Group by language
        language_groups = defaultdict(list)
        for post in multilingual_posts:
            lang = post.get('language', 'unknown')
            content = post.get('content', '').lower()
            language_groups[lang].append(content)
        
        if len(language_groups) < 2:
            return 0.3  # Need at least 2 languages
        
        # Extract role/action keywords
        action_keywords = {
            'armed_conflict': ['bomb', 'strike', 'attack', 'kill', 'dead', 'casualties', 
                              'missile', 'drone', 'airstrike', 'shelling'],
            'protest': ['protest', 'demonstration', 'rally', 'march', 'uprising'],
            'humanitarian': ['refugee', 'displaced', 'famine', 'aid', 'crisis'],
            'infrastructure': ['blackout', 'outage', 'shutdown', 'disconnect', 'cut off'],
            'suppression': ['censor', 'ban', 'remove', 'silence', 'block']
        }
        
        # Check which action domain each language group mentions
        language_actions = {}
        for lang, posts in language_groups.items():
            combined = ' '.join(posts)
            matched_actions = set()
            
            for action_domain, keywords in action_keywords.items():
                if any(keyword in combined for keyword in keywords):
                    matched_actions.add(action_domain)
            
            language_actions[lang] = matched_actions
        
        # Calculate overlap
        if not language_actions:
            return 0.3
        
        # Find intersection of action domains across languages
        all_actions = [actions for actions in language_actions.values() if actions]
        if len(all_actions) < 2:
            return 0.3
        
        intersection = set.intersection(*all_actions)
        union = set.union(*all_actions)
        
        if len(union) == 0:
            return 0.3
        
        # Jaccard similarity
        convergence = len(intersection) / len(union)
        
        # Boost if 3+ languages agree
        if len(language_groups) >= 3:
            convergence = min(convergence * 1.3, 1.0)
        
        return convergence
    
    def calculate_sanitized_uptake(
        self, 
        entity: str, 
        government_wires: int,
        pr_wires: int,
        gdelt_count: int
    ) -> float:
        """
        Sanitized Uptake: Presence in "official" sanitized channels
        
        Channels:
        - Government portals (.gov, official statements)
        - PR wires (AP, Reuters official, State Department)
        - GDELT is NOT included (it aggregates non-sanitized sources too)
        
        High uptake = story is being officially covered (NOT suppressed)
        Low uptake = story is being ignored (SUPPRESSED)
        
        Returns: 0-1 scale (0 = no sanitized coverage, 1 = full coverage)
        """
        total_sanitized = government_wires + pr_wires
        
        # Thresholds
        if total_sanitized == 0:
            return 0.0  # Complete sanitized blackout
        elif total_sanitized < 3:
            return 0.2  # Minimal coverage
        elif total_sanitized < 10:
            return 0.5  # Partial coverage
        else:
            return 0.8  # Full coverage
    
    def calculate_suppression_confidence(
        self,
        entity: str,
        z_score: float,
        mentions: List[Dict],
        multilingual_posts: List[Dict],
        government_wires: int = 0,
        pr_wires: int = 0,
        gdelt_count: int = 0
    ) -> Dict:
        """
        Multi-factor suppression confidence score
        
        Returns:
        {
            'confidence': 0-100,
            'factors': {
                'velocity': 0-1,
                'entropy': 0-1,
                'convergence': 0-1,
                'suppression': 0-1
            },
            'classification': 'genuine_suppression' | 'localized_noise' | 'ambiguous'
        }
        """
        # Factor 1: Velocity (capped)
        velocity_factor = min(z_score / 5.0, 1.0)
        
        # Factor 2: Instance Entropy
        entropy_factor = self.calculate_instance_entropy(entity, mentions)
        
        # Factor 3: Semantic Convergence
        convergence_factor = self.calculate_semantic_convergence(entity, multilingual_posts)
        
        # Factor 4: Sanitized Uptake (inverted for suppression)
        sanitized_uptake = self.calculate_sanitized_uptake(entity, government_wires, pr_wires, gdelt_count)
        suppression_factor = 1.0 - sanitized_uptake
        
        # Weighted composite (0-100)
        confidence = (
            velocity_factor * 0.25 +      # Velocity is 25%
            entropy_factor * 0.30 +       # Cross-instance spread is 30%
            convergence_factor * 0.25 +   # Semantic consensus is 25%
            suppression_factor * 0.20     # Sanitized absence is 20%
        ) * 100
        
        # Classification
        if confidence >= 70 and entropy_factor >= 0.5:
            classification = 'genuine_suppression'
        elif entropy_factor < 0.3:
            classification = 'localized_noise'
        else:
            classification = 'ambiguous'
        
        return {
            'confidence': confidence,
            'factors': {
                'velocity': velocity_factor,
                'entropy': entropy_factor,
                'convergence': convergence_factor,
                'suppression': suppression_factor
            },
            'classification': classification,
            'breakdown': {
                'z_score': z_score,
                'instance_count': len(set(m.get('instance', 'unknown') for m in mentions)),
                'language_count': len(set(p.get('language', 'unknown') for p in multilingual_posts)),
                'sanitized_mentions': government_wires + pr_wires
            }
        }

# Global instance
suppression_discriminator = SuppressionDiscriminator()
