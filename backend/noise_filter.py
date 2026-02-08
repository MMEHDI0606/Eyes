"""
Noise Floor Purge - Zero Tolerance Filter
Drops mainstream slop BEFORE analysis
"""

import re

# NOISE KEYWORDS - Instant deletion
NOISE_KEYWORDS = {
    # Sports
    'sports': ['football', 'soccer', 'basketball', 'nfl', 'nba', 'mlb', 'premier league', 
               'champions league', 'world cup', 'olympics', 'fifa', 'goal', 'touchdown',
               'home run', 'playoff', 'championship', 'trophy', 'league table', 'transfer',
               'coach', 'player', 'team', 'match', 'game', 'score', 'win', 'defeat'],
    
    # Entertainment
    'entertainment': ['celebrity', 'kardashian', 'jenner', 'swift', 'netflix', 'disney',
                     'marvel', 'star wars', 'hollywood', 'oscars', 'grammy', 'emmy',
                     'red carpet', 'box office', 'streaming', 'tv show', 'reality tv',
                     'influencer', 'tiktok dance', 'youtube drama', 'podcast beef',
                     'album drop', 'concert', 'tour', 'premiere', 'trailer'],
    
    # Lifestyle
    'lifestyle': ['recipe', 'fashion', 'beauty', 'makeup', 'diet', 'workout',
                 'wellness', 'meditation', 'yoga', 'skincare', 'haircare',
                 'home decor', 'interior design', 'gardening', 'cooking tips',
                 'life hack', 'productivity hack', 'morning routine', 'aesthetic',
                 'outfit of the day', 'ootd', 'grwm', 'what i eat in a day'],
    
    # Consumer Tech Hype (NOT intelligence tech)
    'consumer_tech_slop': ['iphone', 'samsung galaxy', 'new phone', 'smartphone review',
                          'gaming console', 'ps5', 'xbox', 'nintendo', 'airpods',
                          'smartwatch', 'apple watch', 'tech unboxing', 'gadget review',
                          'best phone', 'camera comparison', 'battery life'],
    
    # Crypto Hype / Finance Gambling
    'crypto_noise': ['bitcoin to the moon', 'hodl', 'wen lambo', 'diamond hands',
                    'paper hands', 'crypto pump', 'altcoin season', 'nft drop',
                    'web3 is the future', 'gm', 'wagmi', 'ngmi', 'degen', 'shitcoin'],
    
    # Generic Social Media Noise
    'social_noise': ['good morning', 'good night', 'rise and grind', 'happy friday',
                    'weekend vibes', 'mood', 'same energy', 'no context', 'me rn',
                    'this u', 'ratio', 'W', 'L take', 'based', 'cringe', 'slay',
                    'ate and left no crumbs', 'main character energy']
}

# EXCEPTION KEYWORDS - Do NOT filter if these are present (override)
EXCEPTION_KEYWORDS = [
    # Political sports (e.g., Qatar World Cup human rights)
    'world cup corruption', 'fifa corruption', 'sports washing', 'olympic boycott',
    
    # War/conflict context
    'war', 'conflict', 'occupation', 'genocide', 'massacre', 'bombing', 'strike',
    'killed', 'death toll', 'casualties', 'refugees', 'displaced',
    
    # Schema domains (partial match)
    'sudan', 'gaza', 'palestine', 'congo', 'yemen', 'ukraine', 'epstein',
    'classified', 'leaked', 'whistleblower', 'suppressed', 'censored',
    'blackout', 'banned', 'shadowban', 'removed'
]

def is_noise(content: str) -> tuple[bool, str]:
    """
    Zero-tolerance noise filter
    
    Returns:
        (is_noise: bool, reason: str)
    """
    content_lower = content.lower()
    
    # Check for exceptions first
    for exception in EXCEPTION_KEYWORDS:
        if exception in content_lower:
            return (False, 'exception_override')  # Allow through
    
    # Check noise categories
    for category, keywords in NOISE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in content_lower:
                return (True, f'noise_{category}: {keyword}')
    
    return (False, 'clean')

def purge_noise(content: str) -> bool:
    """
    Returns True if post should be DELETED
    Returns False if post should continue to analysis
    """
    is_slop, reason = is_noise(content)
    
    if is_slop:
        print(f"[🗑️ PURGED] {reason}")
        return True
    
    return False
