import React, { useEffect } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Animated, {
    useSharedValue,
    useAnimatedStyle,
    withRepeat,
    withTiming,
    Easing,
} from 'react-native-reanimated';
import { SovereignColors, SovereignLayout, SovereignTypography } from '@/constants/theme';

interface VerticalTickerProps {
    items: string[];
    speed?: number; // pixels per second
}

export function VerticalTicker({ items, speed = 50 }: VerticalTickerProps) {
    const translateY = useSharedValue(0);

    useEffect(() => {
        // Calculate total height
        const itemHeight = 40; // Approximate height per item
        const totalHeight = items.length * itemHeight;

        // Duration based on speed
        const duration = (totalHeight / speed) * 1000;

        translateY.value = withRepeat(
            withTiming(-totalHeight, {
                duration,
                easing: Easing.linear,
            }),
            -1,
            false
        );
    }, [items, speed]);

    const animatedStyle = useAnimatedStyle(() => ({
        transform: [{ translateY: translateY.value }],
    }));

    // Duplicate items for seamless loop
    const duplicatedItems = [...items, ...items];

    return (
        <View style={styles.container}>
            <View style={styles.gradient} />

            <Animated.View style={[styles.ticker, animatedStyle]}>
                {duplicatedItems.map((item, index) => (
                    <View key={index} style={styles.item}>
                        <Text style={styles.text}>{item}</Text>
                    </View>
                ))}
            </Animated.View>

            <View style={[styles.gradient, styles.gradientBottom]} />
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        position: 'absolute',
        left: 0,
        top: 0,
        bottom: 0,
        width: SovereignLayout.ticker.width,
        backgroundColor: SovereignColors.glass,
        borderRightWidth: 1,
        borderRightColor: SovereignColors.glassBorderThin,
        overflow: 'hidden',
        zIndex: 100,
    },
    gradient: {
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        height: 100,
        background: `linear-gradient(180deg, ${SovereignColors.deepSpace} 0%, transparent 100%)`,
        zIndex: 10,
    },
    gradientBottom: {
        top: 'auto',
        bottom: 0,
        background: `linear-gradient(0deg, ${SovereignColors.deepSpace} 0%, transparent 100%)`,
    },
    ticker: {
        paddingVertical: 100,
    },
    item: {
        height: 40,
        justifyContent: 'center',
        paddingHorizontal: SovereignLayout.spacing.sm,
        borderBottomWidth: 1,
        borderBottomColor: SovereignColors.glassBorderThin,
    },
    text: {
        ...SovereignTypography.metadata,
        color: SovereignColors.text.secondary,
        fontSize: SovereignLayout.ticker.fontSize,
        letterSpacing: SovereignLayout.ticker.letterSpacing,
        writingDirection: 'ltr',
    },
});
