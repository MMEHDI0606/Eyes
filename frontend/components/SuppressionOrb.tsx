import React, { useEffect } from 'react';
import { View, StyleSheet } from 'react-native';
import Animated, {
    useSharedValue,
    useAnimatedStyle,
    withRepeat,
    withSequence,
    withTiming,
    interpolateColor,
    Easing,
} from 'react-native-reanimated';
import { Canvas, Circle, LinearGradient, vec, BlurMask } from '@shopify/react-native-skia';
import { SovereignColors, SovereignAnimations } from '@/constants/theme';

interface SuppressionOrbProps {
    /** Global suppression level (0-10) */
    suppressionLevel: number;
    /** Size of the orb */
    size?: number;
    /** Whether to show as background element */
    isBackground?: boolean;
}

export function SuppressionOrb({
    suppressionLevel = 5,
    size = 300,
    isBackground = true
}: SuppressionOrbProps) {
    const scale = useSharedValue(1);
    const rotation = useSharedValue(0);
    const colorProgress = useSharedValue(suppressionLevel / 10);

    // Pulse animation
    useEffect(() => {
        scale.value = withRepeat(
            withSequence(
                withTiming(1.15, {
                    duration: SovereignAnimations.orbPulse.duration / 2,
                    easing: Easing.inOut(Easing.ease),
                }),
                withTiming(1, {
                    duration: SovereignAnimations.orbPulse.duration / 2,
                    easing: Easing.inOut(Easing.ease),
                })
            ),
            -1,
            false
        );

        // Slow rotation
        rotation.value = withRepeat(
            withTiming(360, {
                duration: 20000,
                easing: Easing.linear,
            }),
            -1,
            false
        );
    }, []);

    // Update color based on suppression level
    useEffect(() => {
        colorProgress.value = withTiming(suppressionLevel / 10, {
            duration: 1000,
            easing: Easing.inOut(Easing.ease),
        });
    }, [suppressionLevel]);

    const animatedStyle = useAnimatedStyle(() => {
        // Interpolate color: Blue (calm) -> Yellow (elevated) -> Red (critical)
        const backgroundColor = interpolateColor(
            colorProgress.value,
            [0, 0.5, 1],
            [
                SovereignColors.orb.calm,
                SovereignColors.orb.elevated,
                SovereignColors.orb.critical,
            ]
        );

        return {
            transform: [
                { scale: scale.value },
                { rotate: `${rotation.value}deg` },
            ],
            backgroundColor,
            shadowColor: backgroundColor,
            shadowOpacity: 0.8,
            shadowRadius: 60,
        };
    });

    return (
        <View
            style={[
                styles.container,
                isBackground && styles.backgroundPosition,
                { width: size, height: size }
            ]}
            pointerEvents="none"
        >
            <Animated.View style={[styles.orb, animatedStyle, { width: size, height: size }]}>
                {/* Outer glow layers */}
                <View style={[styles.glowLayer, styles.glow1, { width: size, height: size }]} />
                <View style={[styles.glowLayer, styles.glow2, { width: size * 0.8, height: size * 0.8 }]} />
                <View style={[styles.glowLayer, styles.glow3, { width: size * 0.6, height: size * 0.6 }]} />

                {/* Core */}
                <View style={[styles.core, { width: size * 0.4, height: size * 0.4 }]} />
            </Animated.View>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        justifyContent: 'center',
        alignItems: 'center',
    },
    backgroundPosition: {
        position: 'absolute',
        top: '60%',  // Lowered for better centering
        left: '50%',
        transform: [{ translateX: -150 }, { translateY: -150 }], // Adjust if size changes, assuming 300px
        zIndex: 0,
        opacity: 0.4,
    },
    orb: {
        borderRadius: 9999,
        justifyContent: 'center',
        alignItems: 'center',
        overflow: 'hidden',
    },
    glowLayer: {
        position: 'absolute',
        borderRadius: 9999,
        backgroundColor: 'transparent',
    },
    glow1: {
        opacity: 0.3,
        shadowOpacity: 0.8,
        shadowRadius: 100,
    },
    glow2: {
        opacity: 0.5,
        shadowOpacity: 0.6,
        shadowRadius: 60,
    },
    glow3: {
        opacity: 0.7,
        shadowOpacity: 0.4,
        shadowRadius: 30,
    },
    core: {
        borderRadius: 9999,
        backgroundColor: 'rgba(255, 255, 255, 0.9)',
        shadowColor: '#FFFFFF',
        shadowOpacity: 1,
        shadowRadius: 40,
    },
});
