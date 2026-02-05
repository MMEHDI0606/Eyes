import React, { useEffect } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Svg, { Circle, Path, Defs, LinearGradient, Stop, G } from 'react-native-svg';
import Animated, { useSharedValue, useAnimatedProps, withTiming, withSequence, withDelay } from 'react-native-reanimated';

const AnimatedPath = Animated.createAnimatedComponent(Path);

interface BiasMeterProps {
    score: number; // -10 (Left) to +10 (Right)
    confidence?: string;
}

export function BiasMeter({ score, confidence = "High" }: BiasMeterProps) {
    // Normalize score to 0-1 range for the gauge
    const normalizedScore = (score + 10) / 20; // 0 (Left), 0.5 (Neutral), 1 (Right)

    const rotation = useSharedValue(-90); // Start at left

    useEffect(() => {
        // Animate needle to position
        // Map normalized score (0-1) to degrees (-90 to 90)
        const targetRotation = (normalizedScore * 180) - 90;

        rotation.value = withSequence(
            withDelay(500, withTiming(targetRotation + 10, { duration: 800 })), // Overshoot
            withTiming(targetRotation, { duration: 300 }) // Settle
        );
    }, [score]);

    // Calculate needle tip path
    // Center is (100, 100). Radius 80.

    const animatedProps = useAnimatedProps(() => {
        const angleRad = (rotation.value * Math.PI) / 180;
        const x = 100 + 70 * Math.sin(angleRad); // rotated +90 visually so sin/cos flipped
        const y = 100 - 70 * Math.cos(angleRad);

        return {
            d: `M 100 100 L ${x} ${y}`
        };
    });

    return (
        <View style={styles.container}>
            <Text style={styles.label}>NARRATIVE BIAS METER</Text>
            <Svg height="120" width="200" viewBox="0 0 200 120">
                <Defs>
                    <LinearGradient id="grad" x1="0" y1="0" x2="1" y2="0">
                        <Stop offset="0" stopColor="#007AFF" stopOpacity="1" /> {/* Left */}
                        <Stop offset="0.5" stopColor="#800080" stopOpacity="1" /> {/* Center */}
                        <Stop offset="1" stopColor="#ff3b30" stopOpacity="1" /> {/* Right */}
                    </LinearGradient>
                </Defs>

                {/* Arc Background */}
                <Path
                    d="M 20 100 A 80 80 0 0 1 180 100"
                    stroke="url(#grad)"
                    strokeWidth="15"
                    fill="none"
                    strokeLinecap="round"
                />

                {/* Needle */}
                <AnimatedPath
                    animatedProps={animatedProps}
                    stroke="white"
                    strokeWidth="4"
                    strokeLinecap="round"
                />

                {/* Pivot */}
                <Circle cx="100" cy="100" r="6" fill="white" />

                {/* Labels */}
                <G>
                    <Text style={{ position: 'absolute', left: 10, top: 100, fontSize: 10, color: '#007AFF' }}>LEFT</Text>
                </G>
            </Svg>

            <View style={styles.scoreContainer}>
                <Text style={styles.scoreText}>
                    {score === 0 ? "NEUTRAL" : score < 0 ? `LEFT LEAN (${Math.abs(score)})` : `RIGHT LEAN (${score})`}
                </Text>
                <Text style={styles.confidence}>Confidence: {confidence}</Text>
            </View>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: 'rgba(0,0,0,0.5)', // Glassy
        borderRadius: 20,
        padding: 15,
        marginVertical: 10,
        borderWidth: 1,
        borderColor: 'rgba(255,255,255,0.1)',
    },
    label: {
        color: '#aaa',
        fontSize: 10,
        fontWeight: 'bold',
        letterSpacing: 2,
        marginBottom: 5,
    },
    scoreContainer: {
        alignItems: 'center',
        marginTop: -10,
    },
    scoreText: {
        color: '#fff',
        fontSize: 16,
        fontWeight: '800',
        textTransform: 'uppercase',
    },
    confidence: {
        color: '#666',
        fontSize: 10,
        marginTop: 2,
    }
});
