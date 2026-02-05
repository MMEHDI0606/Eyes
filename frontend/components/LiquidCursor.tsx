import React, { useEffect } from 'react';
import { StyleSheet, View, Platform, useWindowDimensions } from 'react-native';
import Animated, {
    useSharedValue,
    useAnimatedStyle,
    withSpring,
    useDerivedValue,
    interpolate
} from 'react-native-reanimated';
import { Canvas, Circle, vec, Group, Paint, BlurMask } from "@shopify/react-native-skia";

/**
 * A trailing cursor effect.
 * Needs to listen to global pointer events, which is tricky in React Native Web without a global listener overlay.
 */
export const LiquidCursor = () => {
    if (Platform.OS !== 'web') return null;

    const { width, height } = useWindowDimensions();

    // Mouse Positions
    // We can't easily subscribe to window.mousemove inside a component without attaching listeners to window.
    // In RN Web, we can do this in useEffect.

    const mouseX = useSharedValue(-100);
    const mouseY = useSharedValue(-100);

    // Spring values for the 'trail'
    const trailX = useSharedValue(-100);
    const trailY = useSharedValue(-100);

    useEffect(() => {
        const handler = (e: MouseEvent) => {
            mouseX.value = e.clientX;
            mouseY.value = e.clientY;

            // Move trail with spring
            trailX.value = withSpring(e.clientX, { damping: 20, stiffness: 150 });
            trailY.value = withSpring(e.clientY, { damping: 20, stiffness: 150 });
        };

        // Attach to DOM body for global tracking
        document.body.addEventListener('mousemove', handler);
        return () => document.body.removeEventListener('mousemove', handler);
    }, []);

    const cursorStyle = useAnimatedStyle(() => {
        return {
            transform: [{ translateX: mouseX.value }, { translateY: mouseY.value }]
        };
    });

    const rCursor = useAnimatedStyle(() => ({
        transform: [{ translateX: trailX.value - 25 }, { translateY: trailY.value - 25 }],
    }));

    return (
        <View style={styles.overlay} pointerEvents="none">
            {/* Main Dot */}
            <Animated.View style={[styles.cursor, cursorStyle]} />

            {/* Liquid Trail (Skia) - optional, high perf cost? 
                Let's use a simple View with blur for now for speed.
            */}
            <Animated.View style={[styles.trail, rCursor]} />
        </View>
    );
};

const styles = StyleSheet.create({
    overlay: {
        ...StyleSheet.absoluteFillObject,
        zIndex: 9999, // On top of everything
        elevation: 9999,
        pointerEvents: 'none', // Pass through clicks
    },
    cursor: {
        width: 12,
        height: 12,
        borderRadius: 6,
        backgroundColor: 'rgba(255, 255, 255, 0.9)',
        position: 'absolute',
        top: -6,
        left: -6,
    },
    trail: {
        width: 50,
        height: 50,
        borderRadius: 25,
        backgroundColor: 'rgba(0, 122, 255, 0.3)', // Tint color
        position: 'absolute',
        filter: 'blur(10px)', // Web CSS filter
    }
});
