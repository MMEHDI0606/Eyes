import React, { useEffect } from 'react';
import { View, Text, StyleSheet, Dimensions } from 'react-native';
import Animated, {
    useSharedValue,
    useAnimatedStyle,
    withRepeat,
    withTiming,
    Easing,
    withSequence,
} from 'react-native-reanimated';
import { Colors, Typography, Layout } from '@/constants/theme';
import { Ionicons } from '@expo/vector-icons';

const { width } = Dimensions.get('window');

interface BreakingTickerProps {
    suppressionDelta?: number; // Average suppression across feed
    liveCount?: number; // Number of posts being monitored
    invertedDiscoveries?: number; // Count of force-top posts
    shadowSignals?: number; // Count of shadow signal posts
}

export function BreakingTicker({
    suppressionDelta = 0,
    liveCount = 0,
    invertedDiscoveries = 0,
    shadowSignals = 0,
}: BreakingTickerProps) {
    const translateX = useSharedValue(width);
    const pulse = useSharedValue(0);

    // Scrolling marquee animation
    useEffect(() => {
        translateX.value = withRepeat(
            withTiming(-width * 2, {
                duration: 20000,
                easing: Easing.linear,
            }),
            -1,
            false
        );
    }, []);

    // Pulse animation for live indicator
    useEffect(() => {
        pulse.value = withRepeat(
            withSequence(
                withTiming(1, { duration: 1000 }),
                withTiming(0, { duration: 1000 })
            ),
            -1,
            false
        );
    }, []);

    const animatedMarqueeStyle = useAnimatedStyle(() => ({
        transform: [{ translateX: translateX.value }],
    }));

    const animatedPulseStyle = useAnimatedStyle(() => ({
        opacity: 0.3 + pulse.value * 0.7,
    }));

    const tickerText = [
        `SUPPRESSION DELTA: ${suppressionDelta.toFixed(1)}/10`,
        `LIVE MONITORING: ${liveCount} POSTS`,
        `INVERTED DISCOVERIES: ${invertedDiscoveries}`,
        `SHADOW SIGNALS: ${shadowSignals}`,
        `Z-SCORE ANOMALIES DETECTED`,
        `VITAL SIGNALS ACTIVE`,
    ].join('  ⚫  ');

    return (
        <View style={styles.container}>
            {/* Live Pulse Indicator */}
            <View style={styles.liveIndicator}>
                <Animated.View style={[styles.pulseDot, animatedPulseStyle]} />
                <Text style={styles.liveText}>LIVE</Text>
            </View>

            {/* Scrolling Marquee */}
            <View style={styles.marqueeContainer}>
                <Animated.View style={[styles.marquee, animatedMarqueeStyle]}>
                    <Text style={styles.marqueeText}>{tickerText}  ⚫  {tickerText}</Text>
                </Animated.View>
            </View>

            {/* Stats Bar */}
            <View style={styles.statsBar}>
                <View style={styles.statItem}>
                    <Ionicons name="shield-checkmark-outline" size={14} color={Colors.intelligence.accentLow} />
                    <Text style={styles.statValue}>{liveCount}</Text>
                </View>

                <View style={styles.statDivider} />

                <View style={styles.statItem}>
                    <Ionicons name="alert-circle-outline" size={14} color={Colors.intelligence.accentHigh} />
                    <Text style={styles.statValue}>{shadowSignals}</Text>
                </View>

                <View style={styles.statDivider} />

                <View style={styles.statItem}>
                    <Ionicons name="trending-up-outline" size={14} color={Colors.intelligence.accentWarning} />
                    <Text style={styles.statValue}>{invertedDiscoveries}</Text>
                </View>
            </View>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        backgroundColor: Colors.intelligence.surface,
        borderBottomWidth: 1,
        borderBottomColor: Colors.intelligence.glassBorder,
        overflow: 'hidden',
        backdropFilter: 'blur(20px)',
    },
    liveIndicator: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingHorizontal: Layout.spacing.md,
        paddingVertical: Layout.spacing.xs,
        gap: Layout.spacing.xs,
        backgroundColor: 'rgba(255, 49, 49, 0.1)',
        borderBottomWidth: 1,
        borderBottomColor: Colors.intelligence.glassBorder,
    },
    pulseDot: {
        width: 8,
        height: 8,
        borderRadius: 4,
        backgroundColor: Colors.intelligence.accentHigh,
    },
    liveText: {
        ...Typography.caption,
        color: Colors.intelligence.accentHigh,
        fontSize: 10,
    },
    marqueeContainer: {
        height: 32,
        justifyContent: 'center',
        backgroundColor: 'rgba(0, 0, 0, 0.4)',
    },
    marquee: {
        flexDirection: 'row',
        alignItems: 'center',
    },
    marqueeText: {
        ...Typography.mono,
        color: Colors.intelligence.text,
        fontSize: 11,
        letterSpacing: 0.5,
        textTransform: 'uppercase',
    },
    statsBar: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-around',
        paddingVertical: Layout.spacing.xs,
        paddingHorizontal: Layout.spacing.md,
        backgroundColor: 'rgba(0, 0, 0, 0.6)',
    },
    statItem: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 4,
    },
    statValue: {
        ...Typography.mono,
        color: Colors.intelligence.text,
        fontSize: 12,
        fontWeight: '600',
    },
    statDivider: {
        width: 1,
        height: 16,
        backgroundColor: Colors.intelligence.glassBorder,
    },
});
