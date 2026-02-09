"""
Attention Displacement Ratio (ADR) - Detects weaponized noise
Identifies when mainstream noise spikes correlate with civic/political entity collapse
"""

from typing import Dict, List, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import numpy as np

class AttentionDisplacementDetector:
    """
    Detects political weaponization of noise
    
    Theory:
    If noise (sports, celebrity, entertainment) SPIKES while political/civic
    entities (legislation, war crimes, whistleblowers) COLLAPSE in coverage,
    the noise becomes SIGNAL (attention displacement tactic).
    
    ADR = (Noise_velocity / Political_velocity) * Temporal_correlation
    
    High ADR during political events = Suppression via distraction
    """
    
    def __init__(self):
        # Track noise velocity over time
        self.noise_velocity_window = defaultdict(list)  # timestamp -> count
        
        # Track political velocity over time
        self.political_velocity_window = defaultdict(list)
        
        # Noise categories (from noise_filter.p but NOT deleted)
        self.noise_keywords = {
            'sports', 'celebrity', 'entertainment', 'fashion', 'lifestyle'
        }
        
        # Political/civic categories
        self.political_keywords = {
            'legislation', 'bill', 'law', 'court', 'ruling', 'verdict',
            'whistleblower', 'leak', 'classified', 'scandal', 'corruption',
            'war crimes', 'human rights', 'geneva convention', 'tribunal',
            'investigation', 'subpoena', 'hearing', 'committee'
        }
        
        self.window_hours = 24  # Track last 24 hours
        
    def classify_content_type(self, content: str) -> str:
        """
        Classify as: noise, political, or neutral
        """
        content_lower = content.lower()
        
        for keyword in self.noise_keywords:
            if keyword in content_lower:
                return 'noise'
        
        for keyword in self.political_keywords:
            if keyword in content_lower:
                return 'political'
        
        return 'neutral'
    
    def update_velocity_windows(self, content: str):
        """
        Track noise vs political velocity over time
        """
        now = datetime.now()
        content_type = self.classify_content_type(content)
        
        if content_type == 'noise':
            self.noise_velocity_window[now].append(1)
        elif content_type == 'political':
            self.political_velocity_window[now].append(1)
        
        # Clean old data (beyond window)
        cutoff = now - timedelta(hours=self.window_hours)
        
        self.noise_velocity_window = defaultdict(
            list,
            {k: v for k, v in self.noise_velocity_window.items() if k > cutoff}
        )
        self.political_velocity_window = defaultdict(
            list,
            {k: v for k, v in self.political_velocity_window.items() if k > cutoff}
        )
    
    def calculate_adr(self) -> Dict:
        """
        Attention Displacement Ratio
        
        Formula:
        ADR = (Noise_velocity / Political_velocity) * Temporal_correlation
        
        Returns:
        {
            'adr': float,
            'noise_velocity': float,
            'political_velocity': float,
            'correlation': float,
            'displacement_detected': bool,
            'severity': str
        }
        """
        # Calculate velocities (posts per hour)
        noise_count = sum(len(posts) for posts in self.noise_velocity_window.values())
        political_count = sum(len(posts) for posts in self.political_velocity_window.values())
        
        noise_velocity = noise_count / self.window_hours if self.window_hours > 0 else 0
        political_velocity = political_count / self.window_hours if self.window_hours > 0 else 0
        
        # Prevent division by zero
        if political_velocity == 0:
            political_velocity = 0.1
        
        # Baseline ratio
        ratio = noise_velocity / political_velocity
        
        # Temporal correlation
        # Check if noise spikes correlate inversely with political drops
        correlation = self._calculate_inverse_correlation()
        
        # ADR = ratio boosted by negative correlation
        adr = ratio * (1.0 + abs(correlation) if correlation < 0 else 1.0)
        
        # Displacement detection
        # High ADR + negative correlation = attention displacement
        displacement_detected = adr > 5.0 and correlation < -0.3
        
        # Severity levels
        if adr > 10:
            severity = 'critical'  # Extreme noise flooding
        elif adr > 5:
            severity = 'high'  # Likely displacement
        elif adr > 2:
            severity = 'moderate'  # Some noise
        else:
            severity = 'low'
        
        return {
            'adr': adr,
            'noise_velocity': noise_velocity,
            'political_velocity': political_velocity,
            'correlation': correlation,
            'displacement_detected': displacement_detected,
            'severity': severity
        }
    
    def _calculate_inverse_correlation(self) -> float:
        """
        Calculate Pearson correlation between noise and political velocities
        
        Negative correlation = When noise goes up, politics goes down
        """
        # Get time-aligned samples
        all_timestamps = sorted(set(
            list(self.noise_velocity_window.keys()) +
            list(self.political_velocity_window.keys())
        ))
        
        if len(all_timestamps) < 3:
            return 0.0
        
        noise_series = []
        political_series = []
        
        for ts in all_timestamps:
            noise_series.append(len(self.noise_velocity_window.get(ts, [])))
            political_series.append(len(self.political_velocity_window.get(ts, [])))
        
        # Pearson correlation
        noise_arr = np.array(noise_series)
        political_arr = np.array(political_series)
        
        if np.std(noise_arr) == 0 or np.std(political_arr) == 0:
            return 0.0
        
        correlation = np.corrcoef(noise_arr, political_arr)[0, 1]
        
        return correlation if not np.isnan(correlation) else 0.0
    
    def should_escalate_noise(self, content: str, adr_data: Dict) -> Tuple[bool, str]:
        """
        Determine if "noise" content should be escalated to signal
        
        If ADR is high and content is noise, it's not garbage - it's a weapon
        
        Returns: (escalate: bool, reason: str)
        """
        content_type = self.classify_content_type(content)
        
        if content_type != 'noise':
            return (False, 'not_noise')
        
        if adr_data['displacement_detected']:
            return (True, f"attention_displacement: ADR={adr_data['adr']:.1f}, severity={adr_data['severity']}")
        
        return (False, 'normal_noise')

# Global instance
attention_detector = AttentionDisplacementDetector()
