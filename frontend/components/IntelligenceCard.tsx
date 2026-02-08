import React, { useState } from 'react';
import { View, Text, Pressable, Linking, StyleSheet } from 'react-native';
import Animated, {
    FadeInDown,
    useAnimatedStyle,
    useSharedValue,
    withSpring,
    withRepeat,
    withSequence,
    withTiming
} from 'react-native-reanimated';
import * as Haptics from 'expo-haptics';
import { Colors, Typography, Layout } from '@/constants/theme';
import { Ionicons } from '@expo/vector-icons';

interface IntelligencePost {
    id: string;
    content: string;
    author: string;
    created_at: string;
    url: string;
    reblogs_count: number;

    // Intelligence Metrics
    suppression_metric: number; // 1-10
    confidence: number;
    verdict: string;
    vital_signal?: boolean;
    force_top?: boolean;
    shadow_signal?: {
        is_shadow_signal: boolean;
        matched_hashtags: string[];
        reblogs: number;
    };

    // Translation
    original_language?: string;
    original_text?: string;
    translation?: {
        translated: string;
        preserved_tone: string;
    };

    // Coverage
    gdelt_count: number;
    rss_count: number;
    z_score: number;
    entities: string[];

    // Warning
    guardrail_warning?: boolean;
}

interface IntelligenceCardProps {
    post: IntelligencePost;
    index: number;
}

export function IntelligenceCard({ post, index }: IntelligenceCardProps) {
    const [showTranslation, setShowTranslation] = useState(false);
    const scale = useSharedValue(1);
    const borderGlow = useSharedValue(0);

    // Determine suppression color
    const getSuppressionColor = (metric: number) => {
        if (metric >= 9) return Colors.intelligence.suppression.critical;
        if (metric >= 7) return Colors.intelligence.suppression.high;
        if (metric >= 4) return Colors.intelligence.suppression.medium;
        return Colors.intelligence.suppression.low;
    };

    const suppressionColor = getSuppressionColor(post.suppression_metric);

    // Animate breaking alerts (Z-score > 4 or vital signal)
    const isBreaking = post.z_score > 4 || post.vital_signal || post.force_top;

    React.useEffect(() => {
        if (isBreaking) {
            borderGlow.value = withRepeat(
                withSequence(
                    withTiming(1, { duration: 1000 }),
                    withTiming(0, { duration: 1000 })
                ),
                -1,
                false
            );
        }
    }, [isBreaking]);

    const animatedBorderStyle = useAnimatedStyle(() => ({
        borderColor: isBreaking
            ? `rgba(255, 49, 49, ${0.3 + borderGlow.value * 0.5})`
            : Colors.intelligence.glassBorder,
        shadowColor: isBreaking ? Colors.intelligence.accentHigh : 'transparent',
        shadowOpacity: borderGlow.value * 0.8,
        shadowRadius: 12,
    }));

    const animatedScaleStyle = useAnimatedStyle(() => ({
        transform: [{ scale: scale.value }],
    }));

    const handlePress = () => {
        scale.value = withSpring(0.98, {}, () => {
            scale.value = withSpring(1);
        });
        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
        Linking.openURL(post.url);
    };

    const hasTranslation = post.original_language && post.original_language !== 'english';

    return (
        <Animated.View
            entering={FadeInDown.delay(index * 50).springify()}
            style={[styles.container, animatedScaleStyle]}
        >
            <Pressable onPress={handlePress}>
                <Animated.View style={[styles.card, animatedBorderStyle]}>
                    {/* Header: Badges */}
                    <View style={styles.header}>
                        {/* Shadow Signal Badge */}
                        {post.shadow_signal?.is_shadow_signal && (
                            <View style={[styles.badge, styles.shadowSignalBadge]}>
                                <Ionicons name="flame" size={12} color="#FFFFFF" />
                                <Text style={styles.badgeText}>SHADOW SIGNAL</Text>
                            </View>
                        )}

                        {/* Vital Signal Badge */}
                        {post.vital_signal && (
                            <View style={[styles.badge, styles.vitalSignalBadge]}>
                                <Ionicons name="alert-circle" size={12} color="#FFFFFF" />
                                <Text style={styles.badgeText}>VITAL SIGNAL</Text>
                            </View>
                        )}

                        {/* Guardrail Warning Badge */}
                        {post.guardrail_warning && (
                            <View style={[styles.badge, styles.guardrailBadge]}>
                                <Ionicons name="warning" size={12} color="#000000" />
                                <Text style={[styles.badgeText, { color: '#000000' }]}>GUARDRAIL WARNING</Text>
                            </View>
                        )}

                        {/* Suppression Metric Badge */}
                        <View style={[styles.badge, styles.suppressionBadge, { backgroundColor: suppressionColor }]}>
                            <Text style={styles.badgeText}>SUPPRESSION: {post.suppression_metric}/10</Text>
                        </View>
                    </View>

                    {/* Content */}
                    <View style={styles.body}>
                        {hasTranslation && showTranslation ? (
                            // Translation View: Side-by-side
                            <View style={styles.translationContainer}>
                                <View style={styles.translationColumn}>
                                    <View style={styles.translationHeader}>
                                        <Ionicons name="language-outline" size={14} color={Colors.intelligence.translation} />
                                        <Text style={styles.translationLabel}>{post.original_language?.toUpperCase()}</Text>
                                    </View>
                                    <Text style={styles.translationText}>{post.original_text}</Text>
                                </View>

                                <View style={styles.translationDivider} />

                                <View style={styles.translationColumn}>
                                    <View style={styles.translationHeader}>
                                        <Ionicons name="checkmark-circle-outline" size={14} color={Colors.intelligence.translation} />
                                        <Text style={styles.translationLabel}>ENGLISH ({post.translation?.preserved_tone})</Text>
                                    </View>
                                    <Text style={styles.translationText}>{post.translation?.translated}</Text>
                                </View>
                            </View>
                        ) : (
                            <Text style={styles.content} numberOfLines={hasTranslation ? 3 : 5}>
                                {post.content}
                            </Text>
                        )}
                    </View>

                    {/* Footer: Stats + Translation Toggle */}
                    <View style={styles.footer}>
                        <View style={styles.stats}>
                            <View style={styles.stat}>
                                <Ionicons name="trending-up" size={12} color={Colors.intelligence.accentLow} />
                                <Text style={styles.statText}>Z: {post.z_score.toFixed(1)}σ</Text>
                            </View>

                            <View style={styles.stat}>
                                <Ionicons name="newspaper-outline" size={12} color={Colors.intelligence.textTertiary} />
                                <Text style={styles.statText}>GDELT: {post.gdelt_count}</Text>
                            </View>

                            <View style={styles.stat}>
                                <Ionicons name="volume-high-outline" size={12} color={Colors.intelligence.textTertiary} />
                                <Text style={styles.statText}>RSS: {post.rss_count}</Text>
                            </View>

                            <View style={styles.stat}>
                                <Ionicons name="repeat-outline" size={12} color={Colors.intelligence.textTertiary} />
                                <Text style={styles.statText}>{post.reblogs_count}</Text>
                            </View>
                        </View>

                        {hasTranslation && (
                            <Pressable
                                style={styles.translationButton}
                                onPress={() => setShowTranslation(!showTranslation)}
                            >
                                <Ionicons
                                    name={showTranslation ? "close-circle-outline" : "language-outline"}
                                    size={16}
                                    color={Colors.intelligence.translation}
                                />
                                <Text style={styles.translationButtonText}>
                                    {showTranslation ? "HIDE" : "TRANSLATE"}
                                </Text>
                            </Pressable>
                        )}
                    </View>

                    {/* Entities */}
                    {post.entities && post.entities.length > 0 && (
                        <View style={styles.entities}>
                            {post.entities.slice(0, 5).map((entity, i) => (
                                <View key={i} style={styles.entityTag}>
                                    <Text style={styles.entityText}>{entity}</Text>
                                </View>
                            ))}
                        </View>
                    )}
                </Animated.View>
            </Pressable>
        </Animated.View>
    );
}

const styles = StyleSheet.create({
    container: {
        marginBottom: Layout.spacing.md,
    },
    card: {
        backgroundColor: Colors.intelligence.surface,
        borderRadius: Layout.radius.md,
        borderWidth: 1,
        borderColor: Colors.intelligence.glassBorder,
        padding: Layout.spacing.md,
        backdropFilter: 'blur(20px)',
    },
    header: {
        flexDirection: 'row',
        flexWrap: 'wrap',
        gap: Layout.spacing.xs,
        marginBottom: Layout.spacing.sm,
    },
    badge: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingHorizontal: Layout.spacing.sm,
        paddingVertical: 4,
        borderRadius: Layout.radius.sm,
        gap: 4,
    },
    shadowSignalBadge: {
        backgroundColor: Colors.intelligence.shadowSignal,
    },
    vitalSignalBadge: {
        backgroundColor: Colors.intelligence.vitalSignal,
    },
    guardrailBadge: {
        backgroundColor: Colors.intelligence.accentWarning,
    },
    suppressionBadge: {
        // backgroundColor set dynamically
    },
    badgeText: {
        ...Typography.caption,
        color: '#FFFFFF',
        fontSize: 9,
    },
    body: {
        marginBottom: Layout.spacing.sm,
    },
    content: {
        ...Typography.body,
        color: Colors.intelligence.text,
    },
    translationContainer: {
        flexDirection: 'row',
        gap: Layout.spacing.sm,
    },
    translationColumn: {
        flex: 1,
    },
    translationDivider: {
        width: 1,
        backgroundColor: Colors.intelligence.glassBorder,
    },
    translationHeader: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 4,
        marginBottom: Layout.spacing.xs,
    },
    translationLabel: {
        ...Typography.caption,
        color: Colors.intelligence.translation,
        fontSize: 9,
    },
    translationText: {
        ...Typography.mono,
        color: Colors.intelligence.textSecondary,
        fontSize: 11,
    },
    footer: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        borderTopWidth: 1,
        borderTopColor: Colors.intelligence.glassBorder,
        paddingTop: Layout.spacing.sm,
    },
    stats: {
        flexDirection: 'row',
        gap: Layout.spacing.md,
    },
    stat: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 4,
    },
    statText: {
        ...Typography.mono,
        color: Colors.intelligence.textTertiary,
        fontSize: 10,
    },
    translationButton: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 4,
        paddingHorizontal: Layout.spacing.sm,
        paddingVertical: 4,
        borderRadius: Layout.radius.sm,
        borderWidth: 1,
        borderColor: Colors.intelligence.translation,
    },
    translationButtonText: {
        ...Typography.caption,
        color: Colors.intelligence.translation,
        fontSize: 9,
    },
    entities: {
        flexDirection: 'row',
        flexWrap: 'wrap',
        gap: Layout.spacing.xs,
        marginTop: Layout.spacing.sm,
    },
    entityTag: {
        backgroundColor: 'rgba(0, 255, 65, 0.1)',
        borderWidth: 1,
        borderColor: Colors.intelligence.accentLow,
        paddingHorizontal: Layout.spacing.sm,
        paddingVertical: 2,
        borderRadius: Layout.radius.sm,
    },
    entityText: {
        ...Typography.mono,
        color: Colors.intelligence.accentLow,
        fontSize: 9,
    },
});
