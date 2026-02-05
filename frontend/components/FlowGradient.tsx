import React, { useEffect } from 'react';
import { StyleSheet, View, Dimensions, Platform, Text } from 'react-native';
import { Canvas, Rect, Shader, Skia, vec } from '@shopify/react-native-skia';
import { useSharedValue, withRepeat, withTiming, Easing, useDerivedValue } from 'react-native-reanimated';

const { width, height } = Dimensions.get('window');

// Shader Logic: Perlin-noise like flow
// Based on common "lava lamp" or "flow" shader patterns
// Creating a smooth, liquid-like gradient
const flowShaderSource = `
uniform float u_time;
uniform vec2 u_resolution;

vec3 palette( float t ) {
    vec3 a = vec3(0.5, 0.5, 0.5);
    vec3 b = vec3(0.5, 0.5, 0.5);
    vec3 c = vec3(1.0, 1.0, 1.0);
    vec3 d = vec3(0.263,0.416,0.557);

    return a + b*cos( 6.28318*(c*t+d) );
}

float hash( vec2 p ) {
	return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);
}

// Simple noise
float noise( in vec2 p ) {
    vec2 i = floor( p );
    vec2 f = fract( p );
	vec2 u = f*f*(3.0-2.0*f);
    return mix( mix( hash( i + vec2(0.0,0.0) ), 
                     hash( i + vec2(1.0,0.0) ), u.x),
                mix( hash( i + vec2(0.0,1.0) ), 
                     hash( i + vec2(1.0,1.0) ), u.x), u.y);
}

vec4 main(vec2 pos) {
    vec2 uv = (pos * 2.0 - u_resolution.xy) / u_resolution.y;
    vec2 uv0 = uv;
    vec3 finalColor = vec3(0.0);
    
    uv = uv * 2.0; // Zoom
    
    float n = noise(uv + u_time * 0.1);
    
    // Create flow lines
    for (float i = 0.0; i < 3.0; i++) {
        uv = fract(uv * 1.5) - 0.5;

        float d = length(uv) * exp(-length(uv0));

        vec3 col = palette(length(uv0) + i*.4 + u_time*.4);

        d = sin(d*8. + u_time)/8.;
        d = abs(d);

        d = pow(0.01 / d, 1.2);

        finalColor += col * d;
    }
        
    return vec4(finalColor, 1.0);
}
`;

// const flowRuntimeEffect = Skia.RuntimeEffect.Make(flowShaderSource);

interface FlowGradientProps {
    width?: number;
    height?: number;
    style?: any;
}

export const FlowGradient: React.FC<FlowGradientProps> = ({ width: w = width, height: h = 200, style }) => {
    // WEB FALLBACK: Skia on web requires specific setup (WASM). 
    // For this hackathon, we fallback to a simple gradient or solid color on web to prevent crashes.
    if (Platform.OS === 'web') {
        return (
            <View style={[styles.container, { width: w, height: h, backgroundColor: '#2a2a4a', alignItems: 'center', justifyContent: 'center' }, style]}>
                {/* Simple fallback visual */}
                <View style={{ width: '100%', height: '100%', opacity: 0.3, backgroundColor: '#000' }} />
            </View>
        );
    }

    const time = useSharedValue(0);
    const speed = useSharedValue(0.2); // Start slow

    const flowRuntimeEffect = React.useMemo(() => {
        return Skia.RuntimeEffect.Make(flowShaderSource);
    }, []);

    useEffect(() => {
        // Continuous loop but we vary the speed
        const interval = setInterval(() => {
            time.value += speed.value;
        }, 16); // ~60fps
        return () => clearInterval(interval);
    }, []);

    // Expose a function to "poke" the animation
    useEffect(() => {
        // Simulate interaction boost
        // When user clicks category, we can't easily pass a prop without Context or simpler logic.
        // For now, let's just make it VERY slow by default so it's not annoying.
        speed.value = 0.05;
    }, []);

    const uniforms = useDerivedValue(() => {
        return {
            u_time: time.value * 0.1, // Scale down time
            u_resolution: vec(w, h),
        };
    }, [time, w, h]);

    if (!flowRuntimeEffect) {
        return <View style={[styles.fallback, { width: w, height: h }]} />;
    }

    return (
        <View style={[styles.container, { width: w, height: h }, style]}>
            <Canvas style={{ flex: 1 }}>
                <Rect x={0} y={0} width={w} height={h}>
                    <Shader source={flowRuntimeEffect} uniforms={uniforms} />
                </Rect>
            </Canvas>
        </View>
    );
};

const styles = StyleSheet.create({
    container: {
        overflow: 'hidden',
    },
    fallback: {
        backgroundColor: '#1a1a1a',
    }
});
