import { StyleSheet, ScrollView, View, Text, RefreshControl, Dimensions } from 'react-native';
import { useState, useEffect } from 'react';
import { SovereignColors, SovereignTypography, SovereignLayout } from '@/constants/theme';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Config } from '@/constants/Config';
import { SuppressionOrb } from '@/components/SuppressionOrb';
import { VerticalTicker } from '@/components/VerticalTicker';
import { KineticBackground } from '@/components/KineticBackground';
import { SovereignCard } from '@/components/SovereignCard';
import { BreakingTicker } from '@/components/BreakingTicker';
import { IntelligenceOverlay } from '@/components/IntelligenceOverlay';
import Animated, { FadeInDown } from 'react-native-reanimated';
import { NexusLoader } from '@/components/NexusLoader';

const { width } = Dimensions.get('window');
const isDesktop = width > 768;

export default function SovereignTerminal() {
    const [loading, setLoading] = useState(true);
    const [refreshing, setRefreshing] = useState(false);
    const [feed, setFeed] = useState<any[]>([]);
    const [stats, setStats] = useState({
        suppressionDelta: 0,
        liveCount: 0,
        invertedDiscoveries: 0,
        shadowSignals: 0,
    });
    const [error, setError] = useState<string | null>(null);
    const [overlayPost, setOverlayPost] = useState<{ id: string; content: string } | null>(null);

    // Ticker items
    const tickerItems = [
        'LIVE',
        'MONITORING',
        'SHADOW',
        'SIGNALS',
        'VITAL',
        'EVIDENCE',
        'Z-SCORE',
        'ANOMALY',
        'INVERTED',
        'DISCOVERY',
        'SUPPRESSION',
        'DETECTED',
    ];

    useEffect(() => {
        fetchUnfilteredFeed();
    }, []);

    const fetchUnfilteredFeed = async () => {
        try {
            setLoading(true);
            setError(null);

            const response = await fetch(`${Config.API_BASE_URL}/api/intelligence/unfiltered?limit=50`);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            const data = await response.json();

            setFeed(data.feed || []);

            const avgSuppression = data.feed?.length
                ? data.feed.reduce((sum: number, post: any) => sum + (post.suppression_metric || 0), 0) / data.feed.length
                : 0;

            setStats({
                suppressionDelta: avgSuppression,
                liveCount: data.count || 0,
                invertedDiscoveries: data.inverted_discoveries || 0,
                shadowSignals: data.shadow_signals || 0,
            });

        } catch (e: any) {
            console.error('Failed to fetch unfiltered feed:', e);
            setError(e.message || 'Failed to connect to Intelligence Terminal');

            // Demo data fallback
            setFeed([
                {
                    id: 'demo-1',
                    content: 'BREAKING: Gaza hospital strike documented, 50+ casualties confirmed. International media remains silent.',
                    author: 'Field Correspondent',
                    created_at: new Date().toISOString(),
                    url: 'https://mastodon.social/@demo',
                    reblogs_count: 350,
                    suppression_metric: 10,
                    confidence: 98,
                    verdict: 'shadow_signal',
                    vital_signal: true,
                    force_top: true,
                    shadow_signal: {
                        is_shadow_signal: true,
                        matched_hashtags: ['Gaza', 'Palestine'],
                        reblogs: 350,
                    },
                    original_language: 'arabic',
                    original_text: 'عاجل: توثيق قصف مستشفى غزة، تأكيد أكثر من 50 ضحية',
                    translation: {
                        translated: 'BREAKING: Gaza hospital strike documented, 50+ casualties confirmed',
                        preserved_tone: 'urgent',
                    },
                    gdelt_count: 0,
                    rss_count: 0,
                    z_score: 9.2,
                    entities: ['Gaza', 'hospital', 'Palestine', 'casualties'],
                },
            ]);

            setStats({
                suppressionDelta: 8.5,
                liveCount: 1,
                invertedDiscoveries: 1,
                shadowSignals: 1,
            });
        } finally {
            setLoading(false);
            setRefreshing(false);
        }
    };

    const onRefresh = () => {
        setRefreshing(true);
        fetchUnfilteredFeed();
    };

    const handleLongPress = (postId: string, content: string) => {
        setOverlayPost({ id: postId, content });
    };

    const handleCloseOverlay = () => {
        setOverlayPost(null);
    };

    if (loading && !refreshing) {
        return (
            <SafeAreaView style={styles.container} edges={['top']}>
                <View style={styles.loadingContainer}>
                    <NexusLoader />
                    <Text style={styles.loadingText}>INITIALIZING SOVEREIGN TERMINAL...</Text>
                </View>
            </SafeAreaView>
        );
    }

    return (
        <SafeAreaView style={styles.container} edges={['top']}>
            {/* Kinetic Background Text */}
            <KineticBackground text="SUPPRESSION" speed={30} />

            {/* Suppression Orb (Nexus Moon Core) */}
            <SuppressionOrb
                suppressionLevel={stats.suppressionDelta}
                size={300}
                isBackground
            />

            {/* Vertical Ticker (Left Edge) */}
            {isDesktop && <VerticalTicker items={tickerItems} speed={30} />}

            {/* Breaking Ticker */}
            <BreakingTicker
                suppressionDelta={stats.suppressionDelta}
                liveCount={stats.liveCount}
                invertedDiscoveries={stats.invertedDiscoveries}
                shadowSignals={stats.shadowSignals}
            />

            {/* Main Content */}
            <ScrollView
                style={[styles.scrollView, isDesktop && styles.scrollViewDesktop]}
                contentContainerStyle={styles.scrollContent}
                refreshControl={
                    <RefreshControl
                        refreshing={refreshing}
                        onRefresh={onRefresh}
                        tintColor={SovereignColors.orb.calm}
                    />
                }
            >
                {/* Header */}
                <View style={styles.header}>
                    <Text style={styles.title}>THE SOVEREIGN</Text>
                    <Text style={styles.subtitle}>
                        INTELLIGENCE TERMINAL • SHADOW SIGNAL DETECTION • WAR CORRESPONDENT AI
                    </Text>
                </View>

                {/* Error Banner */}
                {error && (
                    <Animated.View entering={FadeInDown} style={styles.errorBanner}>
                        <Text style={styles.errorText}>
                            ⚠ BACKEND OFFLINE: {error}
                        </Text>
                        <Text style={styles.errorSubtext}>
                            Displaying demo intelligence. Activate: python backend/main.py
                        </Text>
                    </Animated.View>
                )}

                {/* Feed Grid */}
                <View style={[styles.feedGrid, isDesktop && styles.feedGridMasonry]}>
                    {feed.length === 0 ? (
                        <View style={styles.emptyState}>
                            <Text style={styles.emptyText}>ZERO SUPPRESSION DETECTED</Text>
                            <Text style={styles.emptySubtext}>
                                System monitoring Mastodon for high-impact geopolitical signals
                            </Text>
                        </View>
                    ) : (
                        feed.map((post, index) => (
                            <SovereignCard
                                key={post.id}
                                post={post}
                                index={index}
                                onLongPress={handleLongPress}
                            />
                        ))
                    )}
                </View>

                {/* Footer Spacer */}
                <View style={{ height: 120 }} />
            </ScrollView>

            {/* Intelligence Overlay */}
            {overlayPost && (
                <IntelligenceOverlay
                    postId={overlayPost.id}
                    postContent={overlayPost.content}
                    onClose={handleCloseOverlay}
                />
            )}
        </SafeAreaView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: SovereignColors.deepSpace,
        position: 'relative',
    },
    loadingContainer: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
        backgroundColor: SovereignColors.deepSpace,
    },
    loadingText: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.secondary,
        marginTop: SovereignLayout.spacing.xl,
    },
    scrollView: {
        flex: 1,
        zIndex: 10,
    },
    scrollViewDesktop: {
        marginLeft: SovereignLayout.ticker.width,
    },
    scrollContent: {
        paddingBottom: SovereignLayout.spacing.massive,
    },
    header: {
        padding: SovereignLayout.spacing.xl,
        paddingTop: SovereignLayout.spacing.lg,
        alignItems: 'center', // Center content horizontally
        // Removed border and background to let orb shine through
        // borderBottomWidth: 0.5,
        // borderBottomColor: SovereignColors.glassBorderThin,
        // backgroundColor: 'rgba(2, 2, 2, 0.8)',
    },
    title: {
        ...SovereignTypography.headline,
        color: SovereignColors.text.primary,
        fontSize: 42,
        letterSpacing: -1.5,
    },
    subtitle: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.tertiary,
        marginTop: SovereignLayout.spacing.sm,
        fontSize: 9,
    },
    errorBanner: {
        margin: SovereignLayout.spacing.lg,
        padding: SovereignLayout.spacing.lg,
        backgroundColor: 'rgba(255, 214, 10, 0.05)',
        borderWidth: 0.5,
        borderColor: SovereignColors.orb.elevated,
        borderRadius: SovereignLayout.radius.md,
    },
    errorText: {
        ...SovereignTypography.metadata,
        color: SovereignColors.orb.elevated,
        fontSize: 10,
    },
    errorSubtext: {
        ...SovereignTypography.body,
        color: SovereignColors.text.tertiary,
        fontSize: 11,
        marginTop: SovereignLayout.spacing.xs,
    },
    feedGrid: {
        padding: SovereignLayout.spacing.lg,
    },
    feedGridMasonry: {
        // Future: Implement masonry layout
        // For now: single column
    },
    emptyState: {
        padding: SovereignLayout.spacing.massive,
        alignItems: 'center',
    },
    emptyText: {
        ...SovereignTypography.headline,
        color: SovereignColors.text.secondary,
        textAlign: 'center',
        fontSize: 32,
    },
    emptySubtext: {
        ...SovereignTypography.body,
        color: SovereignColors.text.tertiary,
        textAlign: 'center',
        marginTop: SovereignLayout.spacing.md,
    },
});
