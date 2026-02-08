"""
Schema-Grounded Comprehensive Analysis
Integrates schema detection, silence gradient, epistemic enrichment, and provenance tracking
"""

from datetime import datetime
from typing import Dict, Optional
from schema_detector import schema_detector
from epistemic_enrichment import epistemic_analysis
from censorship_detector import censorship_detector

# Import Suppression-Only modules
from noise_filter import purge_noise
from suppression_gateway import suppression_gateway, crisis_classifier
from shadow_boost import apply_shadow_boost

def schema_comprehensive_analysis(
    content: str,
    raw_status: dict,
    image_url: Optional[str] = None
) -> Optional[Dict]:
    """
    SUPPRESSION-ONLY Pipeline
    
    Filters:
    1. Noise Floor Purge (immediate deletion)
    2. Suppression-Only Gateway (schema match OR suppression >8)
    3. Crisis Signal Classification (fixed Tech hallucination)
    4. Shadow-Signal Boost (target regions with ≥20 reblogs)
    
    Returns:
        None if filtered out
        Dict with intelligence package if allowed through
    """
    
    # FILTER 1: NOISE FLOOR PURGE
    if purge_noise(content):
        # DELETED - mainstream slop
        return None
    
    reblogs = raw_status.get('reblogs_count', 0)
    
    # Extract entities
    legacy_entities = censorship_detector.process_post(content)
    
    # Run schema-grounded analysis
    schema_analysis = schema_detector.analyze_post(
        content=content,
        gdelt_count=0,  # Will be populated after GDELT query
        rss_count=0,    # Will be populated after RSS query
        reblogs=reblogs
    )
    
    # FILTER 2: SUPPRESSION-ONLY GATEWAY
    # Calculate preliminary suppression metric for gateway check
    preliminary_suppression = 0
    if schema_analysis['matched']:
        preliminary_suppression = schema_analysis['silence_gradient']['gradient']
    
    gateway_check = suppression_gateway.should_allow(content, preliminary_suppression)
    
    if not gateway_check[0]:
        # REJECTED - not in schema, not suppressed
        print(f"[🚫 GATEWAY REJECT] {gateway_check[1]}")
        return None
    
    print(f"[✅ GATEWAY PASS] {gateway_check[1]}")
    
    # Post passed gateway - proceed with full analysis
    
    # If no schema match but high suppression, use legacy system
    if not schema_analysis['matched']:
        # Use crisis classifier instead of broken AI classifier
        classification = crisis_classifier.classify(content)
        
        return {
            'suppression_metric': preliminary_suppression,
            'confidence': 50,
            'verdict': 'high_suppression_no_schema',
            'category': classification['category'],
            'subcategory': classification['subcategory'],
            'impact_score': classification['impact_score'],
            'is_crisis': classification['is_crisis'],
            'sentiment': classification['sentiment'],
            'schema_matched': False,
            'entities': legacy_entities,
            'gdelt_count': 0,
            'rss_count': 0,
            'reblogs_count': reblogs,
            'content': content,
        }
    
    # Schema match detected - full pipeline
    print(f"[📋 SCHEMA MATCH] Domain: {schema_analysis['primary_domain']} | Entity: {schema_analysis['primary_entity']}")
    
    # Use crisis classifier for categorization
    classification = crisis_classifier.classify(content)
    
    # Query GDELT and RSS for actual counts
    gdelt_count = 0
    rss_count = 0
    
    try:
        # Check GDELT coverage
        gdelt_result = censorship_detector.query_gdelt(schema_analysis['primary_entity'])
        gdelt_count = len(gdelt_result.get('articles', []))
        
        # Check RSS coverage
        google_news_count = censorship_detector.query_google_news(schema_analysis['primary_entity'])
        rss_count = google_news_count
        
    except Exception as e:
        print(f"[⚠️ COVERAGE QUERY ERROR] {e}")
    
    # Recalculate silence gradient with real counts
    schema_analysis = schema_detector.analyze_post(
        content=content,
        gdelt_count=gdelt_count,
        rss_count=rss_count,
        reblogs=reblogs
    )
    
    silence_gradient = schema_analysis['silence_gradient']
    
    # Run epistemic enrichment (Senior Intelligence Auditor)
    epistemic_result = epistemic_analysis(
        content=content,
        entities=[e[0] for e in schema_analysis['entities']],
        domain=schema_analysis['primary_domain'],
        gdelt_count=gdelt_count,
        rss_count=rss_count,
        silence_gradient=silence_gradient
    )
    
    # Map silence gradient to suppression metric (0-10 scale)
    suppression_metric = silence_gradient['gradient']
    
    # Map epistemic confidence to overall confidence
    confidence = epistemic_result.get('confidence_level', 50)
    
    # Determine verdict
    if silence_gradient['tier'] == 'total_blackout' and schema_analysis['velocity_anomaly']:
        verdict = 'critical_suppression'
    elif silence_gradient['tier'] in ['total_blackout', 'tier2_only']:
        verdict = 'likely_suppressed'
    elif silence_gradient['tier'] == 'lag_buffer':
        verdict = 'monitoring'
    else:
        verdict = 'covered'
    
    # Build enriched intelligence package
    intel_package = {
        # Core Metrics
        'suppression_metric': suppression_metric,
        'confidence': confidence,
        'verdict': verdict,
        
        # Classification (Crisis Classifier)
        'category': classification['category'],
        'subcategory': classification['subcategory'],
        'impact_score': classification['impact_score'],
        'is_crisis': classification['is_crisis'],
        'sentiment': classification['sentiment'],
        
        # Schema Data
        'schema_matched': True,
        'primary_domain': schema_analysis['primary_domain'],
        'primary_entity': schema_analysis['primary_entity'],
        'match_confidence': schema_analysis['match_confidence'],
        'priority': schema_analysis['priority'],
        
        # Velocity & Anomaly
        'velocity_zscore': schema_analysis.get('velocity_zscore', 0),
        'velocity_anomaly': schema_analysis['velocity_anomaly'],
        
        # Silence Gradient
        'silence_gradient': {
            'value': silence_gradient['gradient'],
            'tier': silence_gradient['tier'],
            'silence_duration_minutes': silence_gradient['silence_duration'],
            'lag_buffer_active': silence_gradient['lag_buffer_active']
        },
        
        # Epistemic Analysis
        'narrative_delta': epistemic_result.get('narrative_delta', {}),
        'verifiable_facts': epistemic_result.get('verifiable_facts', []),
        'suppression_hypothesis': epistemic_result.get('suppression_hypothesis', []),
        'uncertainty_markers': epistemic_result.get('uncertainty_markers', []),
        'recommended_action': epistemic_result.get('recommended_action', 'monitor'),
        
        # Provenance
        'provenance': {
            'first_seen': schema_analysis['provenance']['first_seen'],
            'source_instance': 'mastodon.social',
            'silence_duration': f"{silence_gradient['silence_duration']:.0f} minutes"
        },
        
        # Coverage Data
        'gdelt_count': gdelt_count,
        'rss_count': rss_count,
        'gdelt_coverage': 'present' if gdelt_count > 0 else 'absent',
        'rss_coverage': 'present' if rss_count > 0 else 'absent',
        
        # Entities
        'entities': [e[0] for e in schema_analysis['entities']],
        'entity_details': schema_analysis['entities'],
        
        # Legacy fields
        'narrative': epistemic_result.get('narrative_delta', {}).get('explanation', ''),
        'analysis': f"Schema: {schema_analysis['primary_domain']} | Silence: {silence_gradient['tier']} | Z-score: {schema_analysis.get('velocity_zscore', 0):.1f}σ",
        
        # Signal Indicators
        'shadow_signal': {
            'is_shadow_signal': silence_gradient['gradient'] >= 8 and schema_analysis['velocity_anomaly'],
            'reason': 'High suppression + velocity anomaly'
        },
        'vital_signal': len(epistemic_result.get('verifiable_facts', [])) > 0,
        'force_top': schema_analysis['priority'] == 'critical',
        'z_score': schema_analysis.get('velocity_zscore', 0),
        
        # UI Intensity Mapping
        'ui_intensity': {
            'holographic_glitch': schema_analysis['priority'] in ['critical', 'high'],
            'huly_laser': suppression_metric >= 7,
            'pulsing_border': silence_gradient['tier'] == 'total_blackout',
            'glow_color': get_intensity_color(suppression_metric)
        },
        
        # Visual Verification
        'visual_verification': None,
        'image_url': image_url,
        
        # Translation
        'translation': None,
        'original_language': None,
        'original_text': None,
        
        # Guardrail Warning
        'guardrail_warning': False,
        
        # Reblogs
        'reblogs_count': reblogs,
    }
    
    # FILTER 4: SHADOW-SIGNAL BOOST
    # Apply target region boost if qualified
    intel_package = apply_shadow_boost(raw_status, intel_package)
    
    return intel_package

def get_intensity_color(suppression_metric: int) -> str:
    """Map suppression metric to UI glow color"""
    if suppression_metric >= 9:
        return '#FF0055'  # Critical red
    elif suppression_metric >= 7:
        return '#FF3131'  # Alert red
    elif suppression_metric >= 5:
        return '#FFD60A'  # Warning yellow
    else:
        return '#00FF41'  # Safe green
