import React, { useEffect } from 'react';
import { View, Text, StyleSheet, Dimensions, Platform } from 'react-native';
import Animated, {
    useSharedValue,
    useAnimatedStyle,
    withRepeat,
    withTiming,
    Easing,
} from 'react-native-reanimated';
import { SovereignColors, SovereignTypography } from '@/constants/theme';

const { width } = Dimensions.get('window');

interface KineticBackgroundProps {
    text?: string;
    speed?: number; // duration in seconds
}

export function KineticBackground({
    text = 'SUPPRESSION',
    speed = 30
}: KineticBackgroundProps) {
    const translateX = useSharedValue(width);

    useEffect(() => {
        translateX.value = withRepeat(
            withTiming(-width * 2, {
                duration: speed * 1000,
                easing: Easing.linear,
            }),
            -1,
            false
        );
    }, [speed]);

    const animatedStyle = useAnimatedStyle(() => ({
        transform: [{ translateX: translateX.value }],
    }));

    return (
        <View style={styles.container} pointerEvents="none">
            <Animated.View style={[styles.textContainer, animatedStyle]}>
                <Text style={styles.text}>{text}</Text>
                <Text style={styles.text}>{text}</Text>
                <Text style={styles.text}>{text}</Text>
            </Animated.View>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        position: 'absolute',
        top: '30%',
        left: 0,
        right: 0,
        height: 250,
        justifyContent: 'center',
        overflow: 'hidden',
        opacity: 0.05,
        zIndex: -1,
    },
    textContainer: {
        flexDirection: 'row',
        gap: 100,
    },
    text: {
        ...SovereignTypography.kinetic,
        color: SovereignColors.text.ghost,
        textShadowColor: 'rgba(255, 255, 255, 0.1)',
        textShadowOffset: { width: 0, height: 0 },
        textShadowRadius: 20,
        // Web-only: stroke effect
        ...(Platform.OS === 'web' && {
            WebkitTextStroke: '2px rgba(255, 255, 255, 0.15)',
            WebkitTextFillColor: 'transparent',
        }),
    },
});
