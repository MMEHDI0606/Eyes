"""
Shadow-Signal Boost for Target Regions
Auto-ranks high-engagement posts from suppressed regions as 10/10 IMPACT
"""

import re

# TARGET REGIONS - Auto-boost if >20 reblogs
TARGET_REGIONS = {
    'pakistan': ['pakistan', 'karachi', 'lahore', 'islamabad', 'baloch', 'pashtun', 'imran khan'],
    'palestine': ['palestine', 'gaza', 'rafah', 'west bank', 'jenin', 'nablus', 'hebron', 
                 'occupied territories', 'palestinian', 'intifada'],
    'iran': ['iran', 'tehran', 'isfahan', 'mashhad', 'persian', 'iranian', 'ayatollah'],
    'sudan': ['sudan', 'khartoum', 'darfur', 'rsf', 'saf', 'sudanese'],
    'congo': ['congo', 'drc', 'kinshasa', 'goma', 'kivu', 'congolese', 'm23'],
    'yemen': ['yemen', 'sanaa', 'aden', 'houthi', 'yemeni'],
    'kashmir': ['kashmir', 'srinagar', 'jammu', 'kashmiri'],
    'myanmar': ['myanmar', 'burma', 'rohingya', 'rakhine', 'yangon'],
    'afghanistan': ['afghanistan', 'kabul', 'taliban', 'afghan'],
}

# REBLOGS THRESHOLD
SHADOW_SIGNAL_REBLOGS = 20

def check_shadow_signal_boost(content: str, reblogs: int) -> dict:
    """
    Check if post qualifies for Shadow-Signal Boost
    
    Criteria:
    - From target region (Pakistan, Palestine, Iran, Sudan, Congo, etc.)
    - ≥20 reblogs
    
    Returns:
        {
            'boosted': bool,
            'region': str,
            'impact_score': int,
            'apply_huly_laser': bool,
            'boost_reason': str
        }
    """
    content_lower = content.lower()
    
    # Check each target region
    for region, keywords in TARGET_REGIONS.items():
        for keyword in keywords:
            if keyword in content_lower:
                # Region matched
                if reblogs >= SHADOW_SIGNAL_REBLOGS:
                    # BOOST ACTIVATED
                    return {
                        'boosted': True,
                        'region': region.upper(),
                        'impact_score': 10,  # Auto-rank as 10/10
                        'apply_huly_laser': True,  # Red pulsing border
                        'boost_reason': f'{region.upper()} shadow signal: {reblogs} reblogs',
                        'velocity_override': True  # Bypass normal velocity checks
                    }
                else:
                    # Region match but low engagement
                    return {
                        'boosted': False,
                        'region': region.upper(),
                        'impact_score': 7,  # Still elevated
                        'apply_huly_laser': False,
                        'boost_reason': f'{region.upper()} signal: {reblogs} reblogs (below threshold)',
                        'velocity_override': False
                    }
    
    # No target region match
    return {
        'boosted': False,
        'region': None,
        'impact_score': None,  # Use normal scoring
        'apply_huly_laser': False,
        'boost_reason': None,
        'velocity_override': False
    }

def apply_shadow_boost(post_data: dict, analysis: dict) -> dict:
    """
    Apply Shadow-Signal Boost to post if qualified
    Modifies analysis in-place
    """
    content = post_data.get('content', '')
    reblogs = post_data.get('reblogs_count', 0)
    
    boost = check_shadow_signal_boost(content, reblogs)
    
    if boost['boosted']:
        print(f"[🔥 SHADOW-SIGNAL BOOST] {boost['region']}: {reblogs} reblogs → 10/10 IMPACT + HULY LASER")
        
        # Override analysis
        analysis['suppression_metric'] = 10
        analysis['priority'] = 'critical'
        analysis['force_top'] = True
        analysis['shadow_signal'] = {
            'is_shadow_signal': True,
            'reason': boost['boost_reason'],
            'region': boost['region']
        }
        analysis['ui_intensity'] = {
            'holographic_glitch': True,
            'huly_laser': True,
            'pulsing_border': True,
            'glow_color': '#FF0055'  # Critical red
        }
        analysis['vital_signal'] = True
        
        # Add boost metadata
        analysis['shadow_boost'] = boost
    
    elif boost['region']:
        # Region match but low engagement - still elevated
        print(f"[📍 REGION SIGNAL] {boost['region']}: {reblogs} reblogs → Elevated priority")
        analysis['shadow_boost'] = boost
    
    return analysis
