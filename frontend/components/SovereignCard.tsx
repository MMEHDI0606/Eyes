import React, { useState } from 'react';
import { View, Text, Pressable, Linking, StyleSheet, Platform } from 'react-native';
import Animated, {
    FadeInDown,
    useAnimatedStyle,
    useSharedValue,
    withSpring,
    withSequence,
    withTiming,
    interpolate,
} from 'react-native-reanimated';
import * as Haptics from 'expo-haptics';
import { SovereignColors, SovereignTypography, SovereignLayout, SovereignEffects } from '@/constants/theme';
import { Ionicons } from '@expo/vector-icons';

interface SovereignCardProps {
    post: any;
    index: number;
    onLongPress?: (postId: string, content: string) => void;
}

export function SovereignCard({ post, index, onLongPress }: SovereignCardProps) {
    const [showTranslation, setShowTranslation] = useState(false);
    const [isHovered, setIsHovered] = useState(false);
    const [suppressionConfirmed, setSuppressionConfirmed] = useState(false);

    const scale = useSharedValue(1);
    const rotateX = useSharedValue(0);
    const rotateY = useSharedValue(0);
    const glitchOffset = useSharedValue(0);
    const laserGlow = useSharedValue(0);  // Huly Laser animation

    const getSuppressionColor = (metric: number) => {
        if (metric >= 9) return SovereignColors.orb.critical;
        if (metric >= 7) return SovereignColors.orb.elevated;
        if (metric >= 4) return '#FFD60A';
        return '#00FF41';
    };

    const suppressionColor = getSuppressionColor(post.suppression_metric);
    const isVital = post.vital_signal || post.force_top || post.z_score > 4;

    // Holographic Glitch Animation
    const triggerGlitch = () => {
        glitchOffset.value = withSequence(
            withTiming(SovereignEffects.glitch.offset, { duration: 50 }),
            withTiming(-SovereignEffects.glitch.offset, { duration: 50 }),
            withTiming(0, { duration: 50 })
        );
    };

    const handlePress = () => {
        scale.value = withSpring(0.95, {}, () => {
            scale.value = withSpring(1);
        });
        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
        Linking.openURL(post.url);
    };

    const handlePressIn = () => {
        if (isVital) {
            triggerGlitch();
        }
        setIsHovered(true);
    };

    const handlePressOut = () => {
        setIsHovered(false);
    };

    const handleLongPress = () => {
        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
        if (onLongPress) {
            onLongPress(post.id, post.content);
        }
    };

    // Huly Laser Suppression Alert
    const triggerSuppressionAlert = () => {
        setSuppressionConfirmed(true);
        laserGlow.value = withSequence(
            withTiming(1, { duration: 200 }),
            withTiming(0.6, { duration: 400 }),
            withTiming(1, { duration: 200 }),
            withTiming(0, { duration: 400 })
        );
    };

    // Listen for suppression confirmation (simulated for now)
    React.useEffect(() => {
        if (post.suppression_metric >= 7 && !suppressionConfirmed) {
            // Delay to simulate post-enrichment confirmation
            const timer = setTimeout(triggerSuppressionAlert, 2000);
            return () => clearTimeout(timer);
        }
    }, [post.suppression_metric]);

    // 3D Tilt Animation
    const animatedCardStyle = useAnimatedStyle(() => ({
        transform: [
            { scale: scale.value },
            { perspective: SovereignEffects.perspective },
            { rotateX: `${rotateX.value}deg` },
            { rotateY: `${rotateY.value}deg` },
        ],
    }));

    // Glitch Animation
    const animatedGlitchStyle = useAnimatedStyle(() => ({
        transform: [
            { translateX: glitchOffset.value },
        ],
    }));

    // Huly Laser Border Animation
    const animatedLaserStyle = useAnimatedStyle(() => ({
        borderColor: interpolate(
            laserGlow.value,
            [0, 1],
            [0, 1]
        ) > 0.5 ? SovereignColors.orb.critical : SovereignColors.glassBorderThin,
        borderWidth: interpolate(
            laserGlow.value,
            [0, 1],
            [0.5, 2]
        ),
        shadowOpacity: laserGlow.value,
        shadowRadius: interpolate(
            laserGlow.value,
            [0, 1],
            [0, 20]
        ),
        shadowColor: SovereignColors.orb.critical,
    }));

    const hasTranslation = post.original_language && post.original_language !== 'english';

    return (
        <Animated.View
            entering={FadeInDown.delay(index * 80).springify()}
            style={[styles.container, animatedCardStyle]}
        >
            <Pressable
                onPress={handlePress}
                onPressIn={handlePressIn}
                onPressOut={handlePressOut}
                onLongPress={handleLongPress}
                delayLongPress={500}
            >
                <Animated.View style={[
                    styles.card,
                    isVital && styles.vitalCard,
                    isHovered && styles.cardHovered,
                    animatedLaserStyle,
                ]}>
                    {/* Holographic Glow Overlay (Vital Signals) */}
                    {isVital && isHovered && (
                        <View style={styles.holographicGlow} />
                    )}

                    {/* Header: Badges */}
                    <Animated.View style={[styles.header, animatedGlitchStyle]}>
                        {post.shadow_signal?.is_shadow_signal && (
                            <View style={[styles.badge, styles.shadowBadge]}>
                                <Ionicons name="flame" size={10} color="#FFFFFF" />
                                <Text style={styles.badgeText}>SHADOW</Text>
                            </View>
                        )}

                        {post.vital_signal && (
                            <View style={[styles.badge, styles.vitalBadge]}>
                                <Ionicons name="alert-circle" size={10} color="#FFFFFF" />
                                <Text style={styles.badgeText}>VITAL</Text>
                            </View>
                        )}

                        <View style={[styles.badge, styles.suppressionBadge, { backgroundColor: suppressionColor }]}>
                            <Text style={styles.badgeText}>{post.suppression_metric}/10</Text>
                        </View>
                    </Animated.View>

                    {/* Content */}
                    <View style={styles.body}>
                        {hasTranslation && showTranslation ? (
                            <View style={styles.translationGrid}>
                                <View style={styles.translationCol}>
                                    <Text style={styles.transLabel}>{post.original_language?.toUpperCase()}</Text>
                                    <Text style={styles.transText}>{post.original_text}</Text>
                                </View>

                                <View style={styles.divider} />

                                <View style={styles.translationCol}>
                                    <Text style={styles.transLabel}>EN • {post.translation?.preserved_tone}</Text>
                                    <Text style={styles.transText}>{post.translation?.translated}</Text>
                                </View>
                            </View>
                        ) : (
                            <Text style={styles.content} numberOfLines={hasTranslation ? 4 : 6}>
                                {post.content}
                            </Text>
                        )}
                    </View>

                    {/* Footer */}
                    <View style={styles.footer}>
                        <View style={styles.stats}>
                            <View style={styles.stat}>
                                <Text style={styles.statValue}>Z:{post.z_score?.toFixed(1) || 0}σ</Text>
                            </View>

                            <View style={styles.stat}>
                                <Text style={styles.statValue}>G:{post.gdelt_count || 0}</Text>
                            </View>

                            <View style={styles.stat}>
                                <Text style={styles.statValue}>R:{post.reblogs_count || 0}</Text>
                            </View>
                        </View>

                        {hasTranslation && (
                            <Pressable
                                style={styles.transButton}
                                onPress={() => setShowTranslation(!showTranslation)}
                            >
                                <Ionicons
                                    name={showTranslation ? "close" : "language-outline"}
                                    size={12}
                                    color={SovereignColors.text.secondary}
                                />
                            </Pressable>
                        )}
                    </View>

                    {/* Provenance */}
                    {post.provenance && (
                        <View style={styles.provenance}>
                            <Ionicons name="time-outline" size={8} color={SovereignColors.text.tertiary} />
                            <Text style={styles.provenanceText}>
                                {post.provenance.source_instance} • {post.provenance.silence_duration}
                            </Text>
                        </View>
                    )}
                </Animated.View>
            </Pressable>
        </Animated.View>
    );
}

const styles = StyleSheet.create({
    container: {
        marginBottom: SovereignLayout.spacing.lg,
    },
    card: {
        backgroundColor: SovereignColors.glass,
        borderRadius: SovereignLayout.radius.lg,
        borderWidth: 0.5,
        borderColor: SovereignColors.glassBorderThin,
        padding: SovereignLayout.spacing.lg,
        overflow: 'hidden',
        ...(Platform.OS === 'web' && {
            backdropFilter: 'blur(15px) saturate(180%)',
        }),
    },
    cardHovered: {
        borderColor: SovereignColors.glassBorder,
        backgroundColor: SovereignColors.glassHover,
    },
    vitalCard: {
        borderColor: 'rgba(255, 0, 85, 0.5)',
        borderWidth: 1,
    },
    holographicGlow: {
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        background: 'linear-gradient(135deg, rgba(0,255,255,0.1) 0%, rgba(255,0,255,0.1) 100%)',
        opacity: 0.6,
        pointerEvents: 'none',
    },
    header: {
        flexDirection: 'row',
        flexWrap: 'wrap',
        gap: SovereignLayout.spacing.xs,
        marginBottom: SovereignLayout.spacing.md,
    },
    badge: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingHorizontal: SovereignLayout.spacing.sm,
        paddingVertical: 4,
        borderRadius: SovereignLayout.radius.sm,
        gap: 4,
    },
    shadowBadge: {
        backgroundColor: '#FF3131',
    },
    vitalBadge: {
        backgroundColor: '#FF0055',
    },
    suppressionBadge: {
        // backgroundColor set dynamically
    },
    badgeText: {
        ...SovereignTypography.metadata,
        color: '#FFFFFF',
        fontSize: 8,
    },
    body: {
        marginBottom: SovereignLayout.spacing.md,
    },
    content: {
        ...SovereignTypography.body,
        color: SovereignColors.text.primary,
        fontSize: 15,
    },
    translationGrid: {
        flexDirection: 'row',
        gap: SovereignLayout.spacing.md,
    },
    translationCol: {
        flex: 1,
    },
    divider: {
        width: 1,
        backgroundColor: SovereignColors.glassBorderThin,
    },
    transLabel: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.tertiary,
        fontSize: 8,
        marginBottom: SovereignLayout.spacing.xs,
    },
    transText: {
        ...SovereignTypography.body,
        color: SovereignColors.text.secondary,
        fontSize: 12,
    },
    footer: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        paddingTop: SovereignLayout.spacing.sm,
        borderTopWidth: 0.5,
        borderTopColor: SovereignColors.glassBorderThin,
    },
    stats: {
        flexDirection: 'row',
        gap: SovereignLayout.spacing.md,
    },
    stat: {
        flexDirection: 'row',
        alignItems: 'center',
    },
    statValue: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.tertiary,
        fontSize: 9,
    },
    transButton: {
        padding: SovereignLayout.spacing.xs,
        borderRadius: SovereignLayout.radius.sm,
        borderWidth: 0.5,
        borderColor: SovereignColors.glassBorderThin,
    },
    provenance: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 4,
        marginTop: SovereignLayout.spacing.xs,
        paddingTop: SovereignLayout.spacing.xs,
        borderTopWidth: 0.5,
        borderTopColor: SovereignColors.glassBorderThin,
    },
    provenanceText: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.tertiary,
        fontSize: 8,
    },
});
