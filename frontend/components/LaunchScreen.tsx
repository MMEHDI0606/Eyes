import React, { useEffect, useState } from 'react';
import { StyleSheet, View, Dimensions, Platform } from 'react-native';
import { Canvas, Rect, Path, Skia, Shader, vec, Mask, Group } from '@shopify/react-native-skia';
import Animated, { useSharedValue, withTiming, withDelay, runOnJS, Easing, useDerivedValue, interpolate } from 'react-native-reanimated';

const { width, height } = Dimensions.get('window');

// Fluid Gradient Shader
const fluidShader = `
uniform float u_time;
uniform vec2 u_resolution;

// Perlin-ish noise
float random (in vec2 _st) {
    return fract(sin(dot(_st.xy, vec2(12.9898,78.233))) * 43758.5453123);
}

// Simple Noise
float noise (in vec2 _st) {
    vec2 i = floor(_st);
    vec2 f = fract(_st);
    float a = random(i);
    float b = random(i + vec2(1.0, 0.0));
    float c = random(i + vec2(0.0, 1.0));
    float d = random(i + vec2(1.0, 1.0));
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(a, b, u.x) + (c - a)* u.y * (1.0 - u.x) + (d - b) * u.x * u.y;
}

void main() {
    vec2 st = gl_FragCoord.xy / u_resolution.xy;
    float t = u_time * 0.5;
    
    // Liquid distortion
    float n = noise(st * 3.0 + t);
    float n2 = noise(st * 6.0 - t * 0.5);
    
    vec3 color1 = vec3(0.1, 0.1, 0.15); // Dark Blue-Black
    vec3 color2 = vec3(0.5, 0.1, 0.8);  // Purple
    vec3 color3 = vec3(0.2, 0.8, 0.9);  // Cyan
    
    float mixVal = smoothstep(0.2, 0.8, n + n2 * 0.5);
    vec3 finalColor = mix(color1, color2, mixVal);
    finalColor = mix(finalColor, color3, pow(n, 3.0)); // Highlights
    
    gl_FragColor = vec4(finalColor, 1.0);
}
`;

interface LaunchScreenProps {
    onFinish: () => void;
}

export const LaunchScreen: React.FC<LaunchScreenProps> = ({ onFinish }) => {
    // 1. WEB FALLBACK (STABILITY FIRST)
    // Skia on Web requires async WASM loading which is causing crashes. 
    // We provide a safe, simple fallback to unblock the user.
    if (Platform.OS === 'web') {
        useEffect(() => {
            const timer = setTimeout(onFinish, 2500);
            return () => clearTimeout(timer);
        }, []);

        return (
            <View style={[styles.container, { backgroundColor: '#000', alignItems: 'center', justifyContent: 'center' }]}>
                <Animated.Text style={{ color: 'white', fontFamily: 'SpaceGrotesk', fontSize: 48, fontWeight: '900', letterSpacing: -2 }}>
                    EYES.
                </Animated.Text>
            </View>
        );
    }

    // 2. NATIVE SKIA IMPLEMENTATION
    const progress = useSharedValue(0);
    const opacity = useSharedValue(1);
    const time = useSharedValue(0);

    const cx = width / 2;
    const cy = height / 2;

    // Precise Eye Path Construction
    const eyePath = React.useMemo(() => {
        if (!Skia) return null;
        const path = Skia.Path.Make();
        const eyeWidth = width * 0.6;
        const eyeHeight = eyeWidth * 0.6;

        // Almond Shape (Sclera)
        path.moveTo(cx - eyeWidth / 2, cy);
        path.quadTo(cx, cy - eyeHeight, cx + eyeWidth / 2, cy); // Top lid
        path.quadTo(cx, cy + eyeHeight, cx - eyeWidth / 2, cy); // Bottom lid
        path.close();
        return path;
    }, [cx, cy]);

    // Center point for transform
    const center = React.useMemo(() => vec(cx, cy), [cx, cy]);

    useEffect(() => {
        // 1. Animate Shader Time
        const interval = setInterval(() => {
            time.value += 0.05;
        }, 16);

        // 2. Expand Eye after 1.5s
        progress.value = withDelay(1500, withTiming(1, { duration: 1000, easing: Easing.back(1) }));

        // 3. Fade out entire screen after 2.5s
        opacity.value = withDelay(2500, withTiming(0, { duration: 500 }, (finished) => {
            if (finished) runOnJS(onFinish)();
        }));

        return () => clearInterval(interval);
    }, []);

    const uniforms = useDerivedValue(() => {
        return {
            u_time: time.value,
            u_resolution: vec(width, height)
        };
    }, [time]);

    const scale = useDerivedValue(() => {
        return interpolate(progress.value, [0, 1], [1, 50]);
    });

    const eyeTransform = useDerivedValue(() => {
        return [{ scale: scale.value }];
    });

    const runtimeEffect = React.useMemo(() => {
        if (!Skia) return null;
        return Skia.RuntimeEffect.Make(fluidShader);
    }, []);

    if (!runtimeEffect || !eyePath) return null;

    return (
        <Animated.View style={[styles.container, { opacity }]}>
            <Canvas style={{ flex: 1 }}>
                <Mask
                    mode="luminance"
                    mask={
                        <Group>
                            <Rect x={0} y={0} width={width} height={height} color="black" />
                            <Group origin={center} transform={eyeTransform}>
                                <Path path={eyePath} color="white" />
                            </Group>
                        </Group>
                    }
                >
                    <Group>
                        <Rect x={0} y={0} width={width} height={height}>
                            <Shader source={runtimeEffect} uniforms={uniforms} />
                        </Rect>
                    </Group>
                </Mask>
            </Canvas>
        </Animated.View>
    );
};

const styles = StyleSheet.create({
    container: {
        ...StyleSheet.absoluteFillObject,
        zIndex: 99999,
        backgroundColor: 'black',
    }
});
