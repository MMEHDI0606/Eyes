import React from 'react';
import { View, StyleSheet, Platform, Dimensions, Text } from 'react-native';
import Animated, { interpolate, Extrapolation, SharedValue, useAnimatedStyle } from 'react-native-reanimated';
import { Typography, Colors } from '@/constants/theme';
import { useColorScheme } from 'react-native';
import { HulyLaser } from './HulyLaser';

const { width } = Dimensions.get('window');
const HEADER_HEIGHT = 120; // Expanded height
const COLLAPSED_HEIGHT = 60;

interface KineticHeaderProps {
    scrollY: SharedValue<number>;
    children?: React.ReactNode;
}

export const KineticHeader: React.FC<KineticHeaderProps> = ({ scrollY, children }) => {
    const colorScheme = useColorScheme();
    const theme = Colors[colorScheme ?? 'light'];
    const isDark = colorScheme === 'dark';

    const containerStyle = useAnimatedStyle(() => {
        const height = interpolate(
            scrollY.value,
            [0, 100],
            [HEADER_HEIGHT, COLLAPSED_HEIGHT],
            Extrapolation.CLAMP
        );
        return { height };
    });

    const titleStyle = useAnimatedStyle(() => {
        const scale = interpolate(scrollY.value, [0, 100], [1, 0.6], Extrapolation.CLAMP);
        const translateY = interpolate(scrollY.value, [0, 100], [0, 10], Extrapolation.CLAMP);
        const opacity = interpolate(scrollY.value, [0, 50], [1, 0], Extrapolation.CLAMP); // Fade out big text
        return {
            // transform: [{ scale }, { translateY }], // Actually, let's just fade out the big one and fade in a small one?
            // Or keep it kinetic. User wants "Maikasui" style which often shrinks.
            transform: [{ scale }, { translateY }],
            opacity
        };
    });

    const smallTitleStyle = useAnimatedStyle(() => {
        const opacity = interpolate(scrollY.value, [80, 120], [0, 1], Extrapolation.CLAMP);
        return { opacity };
    });

    return (
        <Animated.View style={[styles.container, containerStyle, { backgroundColor: theme.background, borderBottomColor: isDark ? '#333' : '#eee' }]}>
            {children}

            {/* Big "Editorial" Title */}
            <Animated.View style={[styles.titleContainer, titleStyle]}>
                <Text style={[styles.bigText, { color: theme.text }]}>EYES</Text>
                <Text style={[styles.subtitle, { color: theme.icon }]}>INTELLIGENCE CONSOLE</Text>
            </Animated.View>

            {/* Collapsed Title (Appears when scrolled) */}
            <Animated.View style={[styles.collapsedTitleContainer, smallTitleStyle]}>
                <Text style={[styles.smallText, { color: theme.text }]}>EYES</Text>
            </Animated.View>

            {/* Subtle Laser at bottom */}
            <View style={styles.laserContainer}>
                <HulyLaser width={width} style={{ height: 20, opacity: 0.5 }} />
            </View>
        </Animated.View>
    );
};

const styles = StyleSheet.create({
    container: {
        width: '100%',
        justifyContent: 'flex-end',
        paddingBottom: 10,
        overflow: 'hidden',
        borderBottomWidth: 1,
        zIndex: 100,
    },
    titleContainer: {
        position: 'absolute',
        bottom: 30, // Adjust based on HEIGHT
        left: 20,
        width: '100%',
    },
    collapsedTitleContainer: {
        position: 'absolute',
        bottom: 15,
        left: 0,
        right: 0,
        alignItems: 'center',
    },
    bigText: {
        ...Typography.display,
        fontSize: 56, // Override for even bigger impact
        letterSpacing: -3,
        lineHeight: 60,
    },
    subtitle: {
        ...Typography.caption,
        marginTop: 4,
        marginLeft: 4,
    },
    smallText: {
        ...Typography.header2,
        letterSpacing: -1,
    },
    laserContainer: {
        position: 'absolute',
        bottom: -10, // Partially hidden
        left: 0,
        right: 0,
    }
});
