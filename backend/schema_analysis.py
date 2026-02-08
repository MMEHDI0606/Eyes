"""
Schema-Grounded Comprehensive Analysis
Integrates schema detection, silence gradient, epistemic enrichment, and provenance tracking
"""

from datetime import datetime
from typing import Dict, Optional
from schema_detector import schema_detector
from epistemic_enrichment import epistemic_analysis
from censorship_detector import censorship_detector

def schema_comprehensive_analysis(
    content: str,
    raw_status: dict,
    image_url: Optional[str] = None
) -> Dict:
    """
    Complete schema-grounded intelligence analysis
    
    Returns enriched intelligence package with:
    - Schema entity matching
    - Velocity Z-score
    - Silence Gradient (not binary suppression)
    - Epistemic analysis with confidence levels
    - Provenance tracking
    - UI intensity mapping
    """
    
    reblogs = raw_status.get('reblogs_count', 0)
    
    # Extract entities (keep legacy for compatibility)
    legacy_entities = censorship_detector.process_post(content)
    
    # Run schema-grounded analysis (PRIORITY SYSTEM)
    schema_analysis = schema_detector.analyze_post(
        content=content,
        gdelt_count=0,  # Will be populated after GDELT query
        rss_count=0,    # Will be populated after RSS query
        reblogs=reblogs
    )
    
    # If no schema match, fall back to legacy system
    if not schema_analysis['matched']:
        # Use legacy comprehensive_analysis
        return censorship_detector.comprehensive_analysis(
            content,
            legacy_entities,
            image_url,
            raw_status
        )
    
    # Schema match detected - proceed with schema-grounded workflow
    print(f"[📋 SCHEMA MATCH] Domain: {schema_analysis['primary_domain']} | Entity: {schema_analysis['primary_entity']}")
    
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
        'entity_details': schema_analysis['entities'],  # Full details with domains and confidence
        
        # Legacy fields (for UI compatibility)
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
        
        # Visual Verification (if image present)
        'visual_verification': None,  # Would call Gemini Vision if image_url provided
        'image_url': image_url,
        
        # Translation (if non-English)
        'translation': None,
        'original_language': None,
        'original_text': None,
        
        # Guardrail Warning
        'guardrail_warning': False,
    }
    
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
