"""
Post-First, Enrich-Later Background Queue
Handles asynchronous intelligence enrichment of posts after initial streaming
"""

import asyncio
from typing import Dict, Optional
from datetime import datetime
import json

class IntelligenceQueue:
    def __init__(self, censorship_detector, websocket_manager):
        self.detector = censorship_detector
        self.ws_manager = websocket_manager
        self.queue = asyncio.Queue()
        self.processing = False
        
    async def start(self):
        """Start the background enrichment worker"""
        self.processing = True
        asyncio.create_task(self._worker())
        print("[🧠 INTELLIGENCE QUEUE] Background enrichment worker started")
        
    async def stop(self):
        """Stop the background worker"""
        self.processing = False
        
    async def enqueue(self, post_data: Dict):
        """Add a post to the enrichment queue"""
        await self.queue.put(post_data)
        print(f"[📥 QUEUE] Post {post_data.get('id')} added to enrichment queue")
        
    async def _worker(self):
        """Background worker that processes the queue"""
        while self.processing:
            try:
                # Get post from queue
                post_data = await asyncio.wait_for(self.queue.get(), timeout=1.0)
                
                print(f"[🔬 ENRICHING] Post {post_data.get('id')}...")
                
                # Run full Gemini analysis
                analysis = await asyncio.get_event_loop().run_in_executor(
                    None,
                    self.detector.comprehensive_analysis,
                    post_data['content'],
                    post_data['entities'],
                    post_data.get('image_url'),
                    post_data.get('raw_status')
                )
                
                # Build updated post
                enriched_post = {
                    **post_data,
                    'status': 'enriched',  # Mark as fully analyzed
                    'suppression_metric': analysis.get('suppression_metric', 1),
                    'confidence': analysis.get('confidence', 0),
                    'verdict': analysis.get('verdict', 'unknown'),
                    'narrative': analysis.get('narrative', ''),
                    'analysis': analysis.get('analysis', ''),
                    'gdelt_count': analysis.get('gdelt_count', 0),
                    'rss_count': analysis.get('rss_count', 0),
                    'gdelt_coverage': analysis.get('gdelt_coverage', 'unknown'),
                    'rss_coverage': analysis.get('rss_coverage', 'unknown'),
                    'visual_verification': analysis.get('visual_verification'),
                    'shadow_signal': analysis.get('shadow_signal'),
                    'translation': analysis.get('translation'),
                    'original_language': analysis.get('original_language'),
                    'original_text': analysis.get('original_text'),
                    'vital_signal': analysis.get('vital_signal', False),
                    'guardrail_warning': analysis.get('guardrail_warning', False),
                    'z_score': analysis.get('z_score', 0),
                    'force_top': analysis.get('force_top', False),
                    'enriched_at': datetime.now().isoformat(),
                }
                
                # Emit POST_UPDATE to all connected clients
                await self.ws_manager.broadcast({
                    'type': 'POST_UPDATE',
                    'post': enriched_post
                })
                
                # Check if suppression was confirmed
                if enriched_post['suppression_metric'] >= 7 and not post_data.get('was_flagged'):
                    print(f"[🚨 SUPPRESSION ALERT] Post {post_data.get('id')} confirmed suppressed!")
                    await self.ws_manager.broadcast({
                        'type': 'SUPPRESSION_ALERT',
                        'post_id': post_data.get('id'),
                        'metric': enriched_post['suppression_metric']
                    })
                
                print(f"[✅ ENRICHED] Post {post_data.get('id')} - Suppression: {enriched_post['suppression_metric']}/10")
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"[❌ ENRICHMENT ERROR] {str(e)}")
                continue
