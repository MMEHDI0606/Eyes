"""
Schema-Grounded Intelligence Detector
Uses intelligence_schema.json as the primary authority for signal detection
Implements Silence Gradient, proximity matching, and velocity normalization
"""

import json
import os
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict
import numpy as np

class SchemaGroundedDetector:
    def __init__(self, schema_path: str = "intelligence_schema.json"):
        self.schema_path = schema_path
        self.schema = self._load_schema()
        
        # Entity cache for proximity matching
        self.entity_cache = defaultdict(list)
        
        # Velocity tracking (rolling window)
        self.velocity_window = defaultdict(list)  # entity -> [(timestamp, count)]
        self.window_size = 3600  # 1 hour in seconds
        
        # Baseline velocities (updated periodically)
        self.baseline_velocities = {}
        
        # Silence tracking
        self.silence_tracker = defaultdict(dict)  # entity -> {first_seen, gdelt_count, rss_count}
        
    def _load_schema(self) -> Dict:
        """Load intelligence schema from JSON file"""
        try:
            with open(self.schema_path, 'r', encoding='utf-8') as f:
                schema = json.load(f)
            print(f"[📋 SCHEMA] Loaded {len(schema['domains'])} intelligence domains")
            return schema
        except Exception as e:
            print(f"[❌ SCHEMA ERROR] Failed to load schema: {e}")
            return {"domains": {}, "meta_triggers": {}, "suppression_indicators": {}}
    
    def get_all_entities(self) -> Set[str]:
        """Get all entities from all domains"""
        entities = set()
        for domain_data in self.schema['domains'].values():
            entities.update(domain_data.get('entities', []))
        return entities
    
    def match_entities(self, text: str, proximity_tokens: int = 50) -> List[Tuple[str, str, int]]:
        """
        Match entities with proximity check for semantic linking
        Returns: [(entity, domain, confidence)]
        """
        matches = []
        text_lower = text.lower()
        tokens = text_lower.split()
        
        for domain_name, domain_data in self.schema['domains'].items():
            domain_entities = [e.lower() for e in domain_data.get('entities', [])]
            
            # Find all entity positions in text
            entity_positions = []
            for entity in domain_entities:
                entity_words = entity.split()
                for i in range(len(tokens) - len(entity_words) + 1):
                    if ' '.join(tokens[i:i+len(entity_words)]) == entity:
                        entity_positions.append((entity, i, i + len(entity_words)))
            
            # Check for proximity co-occurrence
            for i, (entity1, start1, end1) in enumerate(entity_positions):
                for entity2, start2, end2 in entity_positions[i+1:]:
                    distance = abs(start2 - end1)
                    if distance <= proximity_tokens:
                        # Co-occurrence detected
                        confidence = 100 - min(distance * 2, 50)  # Closer = higher confidence
                        matches.append((entity1, domain_name, confidence))
                        matches.append((entity2, domain_name, confidence))
            
            # Single entity matches with lower confidence
            for entity, start, end in entity_positions:
                if not any(m[0] == entity for m in matches):
                    matches.append((entity, domain_name, 30))  # Base confidence for single match
        
        # Check meta-triggers
        meta_triggers = self.schema.get('meta_triggers', {}).get('phrases', [])
        for trigger in meta_triggers:
            if trigger.lower() in text_lower:
                # Boost confidence of all matches if meta-trigger present
                matches = [(e, d, min(c + 20, 100)) for e, d, c in matches]
                break
        
        # Remove duplicates, keep highest confidence
        unique_matches = {}
        for entity, domain, confidence in matches:
            if entity not in unique_matches or confidence > unique_matches[entity][1]:
                unique_matches[entity] = (domain, confidence)
        
        return [(e, d, c) for e, (d, c) in unique_matches.items()]
    
    def calculate_velocity_zscore(self, entity: str, current_count: int = 1) -> float:
        """
        Calculate Z-score for entity velocity
        Excludes internal app engagement to prevent feedback loops
        """
        now = datetime.now().timestamp()
        
        # Update velocity window
        self.velocity_window[entity].append((now, current_count))
        
        # Remove old data points (outside window)
        self.velocity_window[entity] = [
            (ts, cnt) for ts, cnt in self.velocity_window[entity]
            if now - ts <= self.window_size
        ]
        
        # Calculate velocity (mentions per hour)
        if len(self.velocity_window[entity]) < 2:
            return 0.0
        
        recent_velocity = sum(cnt for _, cnt in self.velocity_window[entity])
        
        # Get baseline or calculate
        if entity not in self.baseline_velocities:
            # Use historical average as baseline
            historical_data = self.velocity_window[entity][-20:]  # Last 20 data points
            if len(historical_data) >= 3:
                self.baseline_velocities[entity] = {
                    'mean': np.mean([cnt for _, cnt in historical_data]),
                    'std': np.std([cnt for _, cnt in historical_data]) or 1.0
                }
            else:
                return 0.0
        
        baseline = self.baseline_velocities[entity]
        z_score = (recent_velocity - baseline['mean']) / baseline['std']
        
        return z_score
    
    def calculate_silence_gradient(
        self, 
        entity: str, 
        gdelt_count: int, 
        rss_count: int,
        lag_buffer_minutes: int = 120
    ) -> Dict:
        """
        Calculate Silence Gradient instead of binary suppression
        
        Returns:
        {
            'gradient': 0-10 scale,
            'tier': 'total_blackout' | 'tier2_only' | 'partial' | 'covered',
            'silence_duration': minutes,
            'lag_buffer_active': bool
        }
        """
        now = datetime.now()
        
        # Track first seen time
        if entity not in self.silence_tracker or 'first_seen' not in self.silence_tracker[entity]:
            self.silence_tracker[entity] = {
                'first_seen': now,
                'gdelt_count': gdelt_count,
                'rss_count': rss_count
            }
        
        tracker = self.silence_tracker[entity]
        silence_duration = (now - tracker['first_seen']).total_seconds() / 60  # minutes
        
        # Update counts
        tracker['gdelt_count'] = gdelt_count
        tracker['rss_count'] = rss_count
        
        # Lag buffer check
        if silence_duration < lag_buffer_minutes:
            return {
                'gradient': 5,  # Neutral during lag buffer
                'tier': 'lag_buffer',
                'silence_duration': silence_duration,
                'lag_buffer_active': True
            }
        
        # Determine tier and gradient
        if gdelt_count == 0 and rss_count == 0:
            return {
                'gradient': 10,
                'tier': 'total_blackout',
                'silence_duration': silence_duration,
                'lag_buffer_active': False
            }
        elif gdelt_count > 0 and rss_count == 0:
            return {
                'gradient': 8,
                'tier': 'tier2_only',  # Only international/independent news
                'silence_duration': silence_duration,
                'lag_buffer_active': False
            }
        elif gdelt_count > 0 and rss_count < 3:
            return {
                'gradient': 6,
                'tier': 'partial',
                'silence_duration': silence_duration,
                'lag_buffer_active': False
            }
        else:
            return {
                'gradient': 2,
                'tier': 'covered',
                'silence_duration': silence_duration,
                'lag_buffer_active': False
            }
    
    def analyze_post(
        self, 
        content: str, 
        gdelt_count: int = 0, 
        rss_count: int = 0,
        reblogs: int = 0
    ) -> Dict:
        """
        Complete schema-grounded analysis
        
        Returns comprehensive intelligence package
        """
        # Match entities with proximity
        entity_matches = self.match_entities(content)
        
        if not entity_matches:
            return {
                'matched': False,
                'entities': [],
                'velocity_anomaly': False,
                'silence_gradient': None,
                'priority': 'low'
            }
        
        # Get primary entity (highest confidence)
        primary_entity, primary_domain, primary_confidence = max(entity_matches, key=lambda x: x[2])
        
        # Calculate velocity Z-score
        velocity_zscore = self.calculate_velocity_zscore(primary_entity, reblogs + 1)
        
        # Calculate silence gradient
        silence_gradient = self.calculate_silence_gradient(primary_entity, gdelt_count, rss_count)
        
        # Determine priority
        velocity_threshold = self.schema.get('suppression_indicators', {}).get('velocity_anomaly', '').split('>')[-1].strip('σ')
        velocity_threshold = float(velocity_threshold) if velocity_threshold else 3.0
        
        velocity_anomaly = velocity_zscore > velocity_threshold
        
        if silence_gradient['gradient'] >= 8 and velocity_anomaly:
            priority = 'critical'
        elif silence_gradient['gradient'] >= 6 or velocity_anomaly:
            priority = 'high'
        else:
            priority = 'medium'
        
        return {
            'matched': True,
            'entities': entity_matches,
            'primary_entity': primary_entity,
            'primary_domain': primary_domain,
            'match_confidence': primary_confidence,
            'velocity_zscore': velocity_zscore,
            'velocity_anomaly': velocity_anomaly,
            'silence_gradient': silence_gradient,
            'priority': priority,
            'provenance': {
                'first_seen': self.silence_tracker[primary_entity].get('first_seen', datetime.now()).isoformat(),
                'silence_duration_minutes': silence_gradient['silence_duration']
            }
        }

# Global instance
schema_detector = SchemaGroundedDetector()
