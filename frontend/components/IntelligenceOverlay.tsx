import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, Pressable, ActivityIndicator, ScrollView, Dimensions } from 'react-native';
import { BlurView } from 'expo-blur';
import Animated, {
    useSharedValue,
    useAnimatedStyle,
    withSpring,
    withTiming,
    Easing,
    FadeIn,
    FadeOut,
} from 'react-native-reanimated';
import { Ionicons } from '@expo/vector-icons';
import { SovereignColors, SovereignTypography, SovereignLayout } from '@/constants/theme';
import { Config } from '@/constants/Config';
import * as Haptics from 'expo-haptics';

const { height } = Dimensions.get('window');

interface IntelligenceOverlayProps {
    postId: string;
    postContent: string;
    onClose: () => void;
}

interface DeepContext {
    history: string;
    context: string;
    the_lies: string;
    sources: string[];
}

export function IntelligenceOverlay({ postId, postContent, onClose }: IntelligenceOverlayProps) {
    const [loading, setLoading] = useState(true);
    const [context, setContext] = useState<DeepContext | null>(null);
    const [error, setError] = useState<string | null>(null);

    const scale = useSharedValue(0.8);
    const translateY = useSharedValue(100);

    useEffect(() => {
        // Entry animation
        scale.value = withSpring(1, { damping: 15, stiffness: 150 });
        translateY.value = withTiming(0, { duration: 600, easing: Easing.out(Easing.exp) });

        // Fetch deep context
        fetchDeepContext();

        // Haptic feedback
        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    }, []);

    const fetchDeepContext = async () => {
        try {
            setLoading(true);
            setError(null);

            const response = await fetch(`${Config.API_BASE_URL}/api/context/${postId}`);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            const data = await response.json();
            setContext(data.deep_context);

        } catch (e: any) {
            console.error('Failed to fetch deep context:', e);
            setError(e.message || 'Failed to load intelligence');
        } finally {
            setLoading(false);
        }
    };

    const handleClose = () => {
        scale.value = withSpring(0.8);
        translateY.value = withTiming(100, { duration: 300 });
        setTimeout(onClose, 300);
    };

    const animatedStyle = useAnimatedStyle(() => ({
        transform: [
            { scale: scale.value },
            { translateY: translateY.value },
        ],
    }));

    return (
        <Animated.View
            entering={FadeIn.duration(400)}
            exiting={FadeOut.duration(300)}
            style={styles.container}
        >
            {/* Awwwards-Tier 3D Blur Background */}
            <BlurView intensity={80} style={StyleSheet.absoluteFill}>
                <View style={styles.overlay} />
            </BlurView>

            {/* Close Button */}
            <Pressable style={styles.closeButton} onPress={handleClose}>
                <Ionicons name="close" size={28} color={SovereignColors.text.primary} />
            </Pressable>

            {/* Intelligence Card */}
            <Animated.View style={[styles.card, animatedStyle]}>
                <BlurView intensity={40} style={styles.cardBlur}>
                    <View style={styles.cardContent}>
                        {/* Header */}
                        <View style={styles.header}>
                            <View style={styles.titleRow}>
                                <Ionicons name="eye" size={20} color={SovereignColors.orb.calm} />
                                <Text style={styles.title}>DEEP INTELLIGENCE</Text>
                            </View>
                            <Text style={styles.subtitle}>OSINT HISTORIAN • ELITE ANALYSIS</Text>
                        </View>

                        {/* Post Excerpt */}
                        <View style={styles.excerptBox}>
                            <Text style={styles.excerptLabel}>ANALYZING:</Text>
                            <Text style={styles.excerpt} numberOfLines={3}>{postContent}</Text>
                        </View>

                        {/* Content */}
                        <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
                            {loading ? (
                                <View style={styles.loadingContainer}>
                                    <ActivityIndicator size="large" color={SovereignColors.orb.calm} />
                                    <Text style={styles.loadingText}>Analyzing geopolitical context...</Text>
                                </View>
                            ) : error ? (
                                <View style={styles.errorContainer}>
                                    <Ionicons name="warning" size={32} color={SovereignColors.orb.elevated} />
                                    <Text style={styles.errorText}>Intelligence Unavailable</Text>
                                    <Text style={styles.errorSubtext}>{error}</Text>
                                </View>
                            ) : context ? (
                                <View style={styles.contextContainer}>
                                    {/* History */}
                                    <View style={styles.section}>
                                        <View style={styles.sectionHeader}>
                                            <Ionicons name="time-outline" size={16} color={SovereignColors.orb.calm} />
                                            <Text style={styles.sectionTitle}>HISTORICAL BACKGROUND</Text>
                                        </View>
                                        <Text style={styles.sectionText}>{context.history}</Text>
                                    </View>

                                    {/* Context */}
                                    <View style={styles.section}>
                                        <View style={styles.sectionHeader}>
                                            <Ionicons name="shield-checkmark-outline" size={16} color={SovereignColors.orb.critical} />
                                            <Text style={styles.sectionTitle}>POWER DYNAMICS</Text>
                                        </View>
                                        <Text style={styles.sectionText}>{context.context}</Text>
                                    </View>

                                    {/* The Lies */}
                                    <View style={[styles.section, styles.liesSection]}>
                                        <View style={styles.sectionHeader}>
                                            <Ionicons name="warning-outline" size={16} color={SovereignColors.orb.elevated} />
                                            <Text style={styles.sectionTitle}>NARRATIVE CONTRAST</Text>
                                        </View>
                                        <Text style={styles.sectionText}>{context.the_lies}</Text>
                                    </View>

                                    {/* Sources */}
                                    {context.sources && context.sources.length > 0 && (
                                        <View style={styles.section}>
                                            <View style={styles.sectionHeader}>
                                                <Ionicons name="newspaper-outline" size={16} color={SovereignColors.text.secondary} />
                                                <Text style={styles.sectionTitle}>INDEPENDENT SOURCES</Text>
                                            </View>
                                            {context.sources.map((source, index) => (
                                                <Text key={index} style={styles.sourceItem}>• {source}</Text>
                                            ))}
                                        </View>
                                    )}
                                </View>
                            ) : null}
                        </ScrollView>
                    </View>
                </BlurView>
            </Animated.View>
        </Animated.View>
    );
}

const styles = StyleSheet.create({
    container: {
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        zIndex: 9999,
        justifyContent: 'center',
        alignItems: 'center',
        padding: SovereignLayout.spacing.lg,
    },
    overlay: {
        flex: 1,
        backgroundColor: 'rgba(0, 0, 0, 0.85)',
    },
    closeButton: {
        position: 'absolute',
        top: 60,
        right: 20,
        width: 48,
        height: 48,
        borderRadius: 24,
        backgroundColor: SovereignColors.glass,
        justifyContent: 'center',
        alignItems: 'center',
        borderWidth: 1,
        borderColor: SovereignColors.glassBorder,
        zIndex: 10000,
    },
    card: {
        width: '100%',
        maxWidth: 600,
        maxHeight: height * 0.8,
        borderRadius: SovereignLayout.radius.xl,
        overflow: 'hidden',
        borderWidth: 1,
        borderColor: SovereignColors.glassBorder,
    },
    cardBlur: {
        flex: 1,
    },
    cardContent: {
        flex: 1,
        padding: SovereignLayout.spacing.xl,
    },
    header: {
        marginBottom: SovereignLayout.spacing.lg,
    },
    titleRow: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: SovereignLayout.spacing.sm,
        marginBottom: SovereignLayout.spacing.xs,
    },
    title: {
        ...SovereignTypography.headline,
        fontSize: 24,
        color: SovereignColors.text.primary,
    },
    subtitle: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.tertiary,
        fontSize: 9,
    },
    excerptBox: {
        padding: SovereignLayout.spacing.md,
        backgroundColor: 'rgba(0, 102, 255, 0.1)',
        borderRadius: SovereignLayout.radius.md,
        borderWidth: 0.5,
        borderColor: SovereignColors.orb.calm,
        marginBottom: SovereignLayout.spacing.lg,
    },
    excerptLabel: {
        ...SovereignTypography.metadata,
        color: SovereignColors.orb.calm,
        fontSize: 8,
        marginBottom: SovereignLayout.spacing.xs,
    },
    excerpt: {
        ...SovereignTypography.body,
        color: SovereignColors.text.secondary,
        fontSize: 12,
    },
    scrollView: {
        flex: 1,
    },
    loadingContainer: {
        paddingVertical: SovereignLayout.spacing.massive,
        alignItems: 'center',
    },
    loadingText: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.secondary,
        marginTop: SovereignLayout.spacing.md,
    },
    errorContainer: {
        paddingVertical: SovereignLayout.spacing.massive,
        alignItems: 'center',
    },
    errorText: {
        ...SovereignTypography.title,
        color: SovereignColors.text.primary,
        marginTop: SovereignLayout.spacing.md,
    },
    errorSubtext: {
        ...SovereignTypography.body,
        color: SovereignColors.text.tertiary,
        textAlign: 'center',
        marginTop: SovereignLayout.spacing.sm,
    },
    contextContainer: {
        gap: SovereignLayout.spacing.xl,
    },
    section: {
        gap: SovereignLayout.spacing.md,
    },
    liesSection: {
        padding: SovereignLayout.spacing.md,
        backgroundColor: 'rgba(255, 214, 10, 0.05)',
        borderRadius: SovereignLayout.radius.md,
        borderWidth: 0.5,
        borderColor: SovereignColors.orb.elevated,
    },
    sectionHeader: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: SovereignLayout.spacing.xs,
    },
    sectionTitle: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.secondary,
        fontSize: 10,
    },
    sectionText: {
        ...SovereignTypography.body,
        color: SovereignColors.text.primary,
        lineHeight: 22,
        fontSize: 14,
    },
    sourceItem: {
        ...SovereignTypography.body,
        color: SovereignColors.text.secondary,
        fontSize: 13,
        marginLeft: SovereignLayout.spacing.sm,
    },
});
