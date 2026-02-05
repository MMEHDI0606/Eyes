import React, { useEffect } from 'react';
import { StyleSheet, View, Dimensions, Platform } from 'react-native';
import { Canvas, Rect, Shader, Skia, vec } from '@shopify/react-native-skia';
import { useSharedValue, withRepeat, withTiming, Easing, useDerivedValue } from 'react-native-reanimated';

// Huly-style Laser Beam
// A horizontal beam of energy that pulses
const laserShaderSource = `
uniform float u_time;
uniform vec2 u_resolution;

vec4 main(vec2 pos) {
    vec2 uv = (pos * 2.0 - u_resolution.xy) / u_resolution.y;
    
    // Beam width varies
    float width = 0.05 + sin(u_time * 5.0) * 0.02; // Thicker beam
    
    // Intensity falls off from center Y
    float intensity = width / (abs(uv.y) + 0.001);
    
    // Add color gradient
    vec3 color = vec3(1.0, 0.2, 0.5) * intensity * 1.5; // Brightness boost
    
    // Add "scanline" movement along X
    float scan = sin(uv.x * 20.0 - u_time * 10.0);
    color *= (0.8 + 0.2 * scan);
    
    // Fade edges
    color *= smoothstep(1.5, 0.5, abs(uv.x));

    return vec4(color, intensity); // Use intensity as alpha for glow
}
`;

// Removed top-level effect creation
// const laserRuntimeEffect = Skia.RuntimeEffect.Make(laserShaderSource);

export const HulyLaser: React.FC<{ style?: any, width?: number }> = ({ style, width: w = Dimensions.get('window').width }) => {
    if (Platform.OS === 'web') {
        return <View style={[{ height: 50, width: w, backgroundColor: 'transparent' }, style]} />;
    }

    const time = useSharedValue(0);
    const h = 50; // Thin strip

    // Create effect inside component to avoid module-level crash if Skia is not ready
    const laserRuntimeEffect = React.useMemo(() => {
        return Skia.RuntimeEffect.Make(laserShaderSource);
    }, []);

    useEffect(() => {
        time.value = withRepeat(withTiming(100, { duration: 50000, easing: Easing.linear }), -1);
    }, []);

    const uniforms = useDerivedValue(() => {
        return {
            u_time: time.value,
            u_resolution: vec(w, h),
        };
    }, [time, w, h]);

    // If shader failed to compile or Skia issues, return fallback
    if (!laserRuntimeEffect) return <View style={{ height: h }} />;

    return (
        <View style={[styles.container, { width: w, height: h }, style]}>
            <Canvas style={{ flex: 1 }}>
                <Rect x={0} y={0} width={w} height={h}>
                    <Shader source={laserRuntimeEffect} uniforms={uniforms} />
                </Rect>
            </Canvas>
        </View>
    );
};

const styles = StyleSheet.create({
    container: {
        overflow: 'hidden',
    },
});
