import { StyleSheet, ScrollView, View, Text, ActivityIndicator, RefreshControl } from 'react-native';
import { useState, useEffect } from 'react';
import { Colors, Typography, Layout } from '@/constants/theme';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Config } from '@/constants/Config';
import { BreakingTicker } from '@/components/BreakingTicker';
import { IntelligenceCard } from '@/components/IntelligenceCard';
import Animated, { FadeInDown } from 'react-native-reanimated';
import { NexusLoader } from '@/components/NexusLoader';

export default function UnfilteredScreen() {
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

            // Extract feed
            setFeed(data.feed || []);

            // Calculate stats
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

            // Show mock data for demo purposes
            setFeed([
                {
                    id: 'mock-1',
                    content: 'Breaking: Gaza hospital strike, 50+ casualties reported, international silence continues',
                    author: 'Field Reporter',
                    created_at: new Date().toISOString(),
                    url: 'https://mastodon.social/@demo',
                    reblogs_count: 250,
                    suppression_metric: 10,
                    confidence: 95,
                    verdict: 'shadow_signal',
                    vital_signal: true,
                    force_top: true,
                    shadow_signal: {
                        is_shadow_signal: true,
                        matched_hashtags: ['Gaza', 'Palestine'],
                        reblogs: 250,
                    },
                    original_language: 'arabic',
                    original_text: 'عاجل: قصف على مستشفى غزة، أكثر من 50 ضحية',
                    translation: {
                        translated: 'Breaking: Gaza hospital strike, over 50 casualties',
                        preserved_tone: 'urgent',
                    },
                    gdelt_count: 0,
                    rss_count: 0,
                    z_score: 8.5,
                    entities: ['Gaza', 'hospital', 'Palestine', 'casualties'],
                },
            ]);

            setStats({
                suppressionDelta: 7.5,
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

    if (loading && !refreshing) {
        return (
            <SafeAreaView style={styles.container} edges={['top']}>
                <View style={styles.loadingContainer}>
                    <NexusLoader />
                    <Text style={styles.loadingText}>Analyzing Shadow Signals...</Text>
                </View>
            </SafeAreaView>
        );
    }

    return (
        <SafeAreaView style={styles.container} edges={['top']}>
            {/* Breaking Ticker - Fox News Style */}
            <BreakingTicker
                suppressionDelta={stats.suppressionDelta}
                liveCount={stats.liveCount}
                invertedDiscoveries={stats.invertedDiscoveries}
                shadowSignals={stats.shadowSignals}
            />

            {/* Feed */}
            <ScrollView
                style={styles.scrollView}
                contentContainerStyle={styles.scrollContent}
                refreshControl={
                    <RefreshControl
                        refreshing={refreshing}
                        onRefresh={onRefresh}
                        tintColor={Colors.intelligence.accentLow}
                    />
                }
            >
                {/* Header */}
                <View style={styles.header}>
                    <Text style={styles.title}>UNFILTERED INTELLIGENCE</Text>
                    <Text style={styles.subtitle}>
                        SHADOW SIGNAL DETECTION • SUPPRESSION MONITORING • WAR CORRESPONDENT AI
                    </Text>
                </View>

                {/* Error State */}
                {error && (
                    <Animated.View entering={FadeInDown} style={styles.errorBanner}>
                        <Text style={styles.errorText}>
                            ⚠️ Backend Connection Failed: {error}
                        </Text>
                        <Text style={styles.errorSubtext}>
                            Showing demo data. Start backend: python backend/main.py
                        </Text>
                    </Animated.View>
                )}

                {/* Feed Grid */}
                <View style={styles.feedGrid}>
                    {feed.length === 0 ? (
                        <View style={styles.emptyState}>
                            <Text style={styles.emptyText}>No suppressed content detected</Text>
                            <Text style={styles.emptySubtext}>
                                The system is monitoring Mastodon for high-impact geopolitical news
                            </Text>
                        </View>
                    ) : (
                        feed.map((post, index) => (
                            <IntelligenceCard key={post.id} post={post} index={index} />
                        ))
                    )}
                </View>

                {/* Footer Spacer */}
                <View style={{ height: 100 }} />
            </ScrollView>
        </SafeAreaView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: Colors.intelligence.background,
    },
    loadingContainer: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
        backgroundColor: Colors.intelligence.background,
    },
    loadingText: {
        ...Typography.mono,
        color: Colors.intelligence.textSecondary,
        marginTop: Layout.spacing.lg,
    },
    scrollView: {
        flex: 1,
    },
    scrollContent: {
        paddingBottom: Layout.spacing.xxl,
    },
    header: {
        padding: Layout.spacing.lg,
        paddingTop: Layout.spacing.md,
        borderBottomWidth: 1,
        borderBottomColor: Colors.intelligence.glassBorder,
    },
    title: {
        ...Typography.header,
        color: Colors.intelligence.text,
        fontSize: 32,
    },
    subtitle: {
        ...Typography.caption,
        color: Colors.intelligence.textTertiary,
        marginTop: Layout.spacing.xs,
    },
    errorBanner: {
        margin: Layout.spacing.md,
        padding: Layout.spacing.md,
        backgroundColor: 'rgba(255, 214, 10, 0.1)',
        borderWidth: 1,
        borderColor: Colors.intelligence.accentWarning,
        borderRadius: Layout.radius.md,
    },
    errorText: {
        ...Typography.mono,
        color: Colors.intelligence.accentWarning,
        fontSize: 12,
    },
    errorSubtext: {
        ...Typography.mono,
        color: Colors.intelligence.textTertiary,
        fontSize: 10,
        marginTop: Layout.spacing.xs,
    },
    feedGrid: {
        padding: Layout.spacing.md,
    },
    emptyState: {
        padding: Layout.spacing.xxl,
        alignItems: 'center',
    },
    emptyText: {
        ...Typography.title,
        color: Colors.intelligence.textSecondary,
        textAlign: 'center',
    },
    emptySubtext: {
        ...Typography.body,
        color: Colors.intelligence.textTertiary,
        textAlign: 'center',
        marginTop: Layout.spacing.sm,
    },
});
