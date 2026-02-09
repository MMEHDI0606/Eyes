"""
Event Lifecycle State Machine - Prevents truth-to-latency collapse
Distinguishes genuine suppression from normal verification lag
"""

from enum import Enum
from typing import Dict, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass

class EventState(Enum):
    """
    Event lifecycle states
    
    EMERGENT: Just detected on Mastodon, no verification yet
    UNVERIFIED: No mainstream coverage, but within expected lag window
    LATENCY_GAP: Beyond normal lag, but not conclusive
    CONFIRMED: Mainstream verification arrived
    SUPPRESSED: Beyond maximum lag window with zero coverage
    NORMALIZED: Initially looked suppressed, but eventually covered
    """
    EMERGENT = "emergent"
    UNVERIFIED = "unverified"
    LATENCY_GAP = "latency_gap"
    CONFIRMED = "confirmed"
    SUPPRESSED = "suppressed"
    NORMALIZED = "normalized"

@dataclass
class EventLifecycle:
    """
    Tracks an event through its verification lifecycle
    """
    entity: str
    first_seen: datetime
    last_updated: datetime
    state: EventState
    gdelt_count: int = 0
    rss_count: int = 0
    sanitized_count: int = 0
    social_velocity: float = 0
    
    # Temporal thresholds (hours)
    EMERGENT_WINDOW = 2           # 0-2h: Brand new
    UNVERIFIED_WINDOW = 6         # 2-6h: Normal verification lag
    LATENCY_GAP_WINDOW = 24       # 6-24h: Suspicious but not conclusive
    SUPPRESSION_THRESHOLD = 48    # >48h: Likely suppressed
    
    def get_age_hours(self) -> float:
        """Hours since first detection"""
        return (datetime.now() - self.first_seen).total_seconds() / 3600
    
    def update_state(self, gdelt_count: int, rss_count: int, sanitized_count: int):
        """
        Update event state based on coverage and time
        """
        self.last_updated = datetime.now()
        old_state = self.state
        age = self.get_age_hours()
        
        # Update counts
        self.gdelt_count = gdelt_count
        self.rss_count = rss_count
        self.sanitized_count = sanitized_count
        
        total_coverage = gdelt_count + rss_count + sanitized_count
        
        # State transitions
        if total_coverage > 0:
            # Coverage detected
            if old_state in [EventState.LATENCY_GAP, EventState.SUPPRESSED]:
                self.state = EventState.NORMALIZED  # Late coverage
            else:
                self.state = EventState.CONFIRMED
        else:
            # No coverage - depends on age
            if age < self.EMERGENT_WINDOW:
                self.state = EventState.EMERGENT
            elif age < self.UNVERIFIED_WINDOW:
                self.state = EventState.UNVERIFIED
            elif age < self.LATENCY_GAP_WINDOW:
                self.state = EventState.LATENCY_GAP
            else:
                # Beyond 24h with zero coverage
                self.state = EventState.SUPPRESSED
    
    def get_suppression_confidence_modifier(self) -> float:
        """
        Temporal decay function for suppression confidence
        
        Returns modifier (0-1):
        - EMERGENT: 0.0 (too early to judge)
        - UNVERIFIED: 0.3 (normal lag)
        - LATENCY_GAP: 0.6 (suspicious)
        - SUPPRESSED: 1.0 (highly confident)
        - CONFIRMED: 0.0 (covered)
        - NORMALIZED: 0.5 (was late, now covered)
        """
        state_modifiers = {
            EventState.EMERGENT: 0.0,
            EventState.UNVERIFIED: 0.3,
            EventState.LATENCY_GAP: 0.6,
            EventState.SUPPRESSED: 1.0,
            EventState.CONFIRMED: 0.0,
            EventState.NORMALIZED: 0.5  # Penalize late coverage
        }
        
        return state_modifiers.get(self.state, 0.5)
    
    def get_expected_lag_window(self) -> str:
        """
        Get expected verification window based on event timing
        """
        weekday = self.first_seen.weekday()  # 0=Monday, 6=Sunday
        hour = self.first_seen.hour
        
        # Weekend events have longer lag
        if weekday >= 5:  # Saturday or Sunday
            return "weekend_lag (24-60h expected)"
        
        # After-hours events (6PM - 6AM)
        if hour >= 18 or hour <= 6:
            return "after_hours_lag (6-12h expected)"
        
        # Business hours
        return "normal_lag (2-6h expected)"


class EventLifecycleManager:
    """
    Manages event lifecycles and prevents false suppression flags
    """
    
    def __init__(self):
        # Track all events
        self.events: Dict[str, EventLifecycle] = {}
    
    def register_event(
        self, 
        entity: str, 
        gdelt_count: int = 0, 
        rss_count: int = 0,
        sanitized_count: int = 0,
        social_velocity: float = 0
    ) -> EventLifecycle:
        """
        Register new event or update existing
        """
        now = datetime.now()
        
        if entity not in self.events:
            # New event
            event = EventLifecycle(
                entity=entity,
                first_seen=now,
                last_updated=now,
                state=EventState.EMERGENT,
                gdelt_count=gdelt_count,
                rss_count=rss_count,
                sanitized_count=sanitized_count,
                social_velocity=social_velocity
            )
            self.events[entity] = event
        else:
            # Existing event - update
            event = self.events[entity]
            event.social_velocity = social_velocity
        
        # Update state based on current coverage
        event.update_state(gdelt_count, rss_count, sanitized_count)
        
        return event
    
    def get_temporal_adjusted_confidence(
        self, 
        entity: str,
        base_suppression_confidence: float
    ) -> Dict:
        """
        Apply temporal decay to prevent false positives
        
        Returns:
        {
            'adjusted_confidence': 0-100,
            'state': EventState,
            'age_hours': float,
            'modifier': float,
            'explanation': str
        }
        """
        if entity not in self.events:
            return {
                'adjusted_confidence': base_suppression_confidence,
                'state': None,
                'age_hours': 0,
                'modifier': 1.0,
                'explanation': 'No lifecycle data'
            }
        
        event = self.events[entity]
        modifier = event.get_suppression_confidence_modifier()
        adjusted = base_suppression_confidence * modifier
        
        explanation = self._get_state_explanation(event)
        
        return {
            'adjusted_confidence': adjusted,
            'state': event.state.value,
            'age_hours': event.get_age_hours(),
            'modifier': modifier,
            'explanation': explanation,
            'expected_lag': event.get_expected_lag_window()
        }
    
    def _get_state_explanation(self, event: EventLifecycle) -> str:
        """
        Human-readable state explanation
        """
        age = event.get_age_hours()
        
        explanations = {
            EventState.EMERGENT: f"Event detected {age:.1f}h ago. Too early to assess suppression.",
            EventState.UNVERIFIED: f"No verification after {age:.1f}h. Normal lag window.",
            EventState.LATENCY_GAP: f"No verification after {age:.1f}h. Suspicious but not conclusive.",
            EventState.SUPPRESSED: f"No verification after {age:.1f}h. High confidence suppression.",
            EventState.CONFIRMED: f"Verified after {age:.1f}h. Not suppressed.",
            EventState.NORMALIZED: f"Late verification after {age:.1f}h. Initially suppressed, now covered."
        }
        
        return explanations.get(event.state, "Unknown state")
    
    def cleanup_old_events(self, max_age_hours: int = 168):
        """
        Remove events older than max_age (default: 1 week)
        """
        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        
        self.events = {
            entity: lifecycle
            for entity, lifecycle in self.events.items()
            if lifecycle.first_seen > cutoff
        }

# Global instance
lifecycle_manager = EventLifecycleManager()
