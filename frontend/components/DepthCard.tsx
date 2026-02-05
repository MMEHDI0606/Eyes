import React, { useEffect } from 'react';
import { StyleSheet, View, Text, Platform } from 'react-native';
import { Canvas, Rect, Shader, Skia, vec } from '@shopify/react-native-skia';
import Animated, { useSharedValue, useDerivedValue, withRepeat, withTiming, Easing } from 'react-native-reanimated';

// Fake Depth Map Shader:
// Displaces texture coordinates based on a "depth" map (simulated via noise)
// and mouse/scroll position (simulated via time/gyro).
const depthShaderSource = `
uniform float u_time;
uniform vec2 u_resolution;
uniform vec2 u_pointer; // Animated pointer for simulated tilt

// Simplex 2D noise
vec3 permute(vec3 x) { return mod(((x*34.0)+1.0)*x, 289.0); }

float snoise(vec2 v){
  const vec4 C = vec4(0.211324865405187, 0.366025403784439,
           -0.577350269189626, 0.024390243902439);
  vec2 i  = floor(v + dot(v, C.yy) );
  vec2 x0 = v -   i + dot(i, C.xx);
  vec2 i1;
  i1 = (x0.x > x0.y) ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
  vec4 x12 = x0.xyxy + C.xxzz;
  x12.xy -= i1;
  i = mod(i, 289.0);
  vec3 p = permute( permute( i.y + vec3(0.0, i1.y, 1.0 ))
  + i.x + vec3(0.0, i1.x, 1.0 ));
  vec3 m = max(0.5 - vec3(dot(x0,x0), dot(x12.xy,x12.xy), dot(x12.zw,x12.zw)), 0.0);
  m = m*m ;
  m = m*m ;
  vec3 x = 2.0 * fract(p * C.www) - 1.0;
  vec3 h = abs(x) - 0.5;
  vec3 ox = floor(x + 0.5);
  vec3 a0 = x - ox;
  m *= 1.79284291400159 - 0.85373472095314 * ( a0*a0 + h*h );
  vec3 g;
  g.x  = a0.x  * x0.x  + h.x  * x0.y;
  g.yz = a0.yz * x12.xz + h.yz * x12.yw;
  return 130.0 * dot(m, g);
}

vec4 main(vec2 pos) {
    vec2 uv = pos / u_resolution.xy;
    
    // Simulate depth map from noise
    float depth = snoise(uv * 3.0 + u_time * 0.1); 
    
    // Calculate parallax offset
    // In a real app, u_pointer would be Gyroscope data
    vec2 offset = (u_pointer - 0.5) * depth * 0.1;
    
    // "Texture" is actually just a generated pattern here for demo
    vec2 p = uv + offset;
    
    vec3 color = vec3(0.1, 0.1, 0.15); // Dark background
    
    // Add grid lines (simulated architecture)
    float grid = step(0.98, fract(p.x * 10.0)) + step(0.98, fract(p.y * 10.0));
    color += vec3(grid * 0.2);
    
    // Add glowing orbs (data points)
    float orb = 0.01 / length(p - vec2(0.5, 0.5) + vec2(sin(u_time), cos(u_time))*0.2);
    color += vec3(0.0, 0.5, 1.0) * orb;

    return vec4(color, 1.0);
}
`;

// const depthRuntimeEffect = Skia.RuntimeEffect.Make(depthShaderSource);

export const DepthCard: React.FC<{ style?: any }> = ({ style }) => {
    if (Platform.OS === 'web') {
        return (
            <View style={[styles.card, style, { backgroundColor: '#000', justifyContent: 'center', alignItems: 'center' }]}>
                <Text style={styles.title}>FEATURED</Text>
            </View>
        );
    }

    const time = useSharedValue(0);
    const w = 300;
    const h = 200;

    const depthRuntimeEffect = React.useMemo(() => Skia.RuntimeEffect.Make(depthShaderSource), []);

    useEffect(() => {
        time.value = withRepeat(withTiming(100, { duration: 100000, easing: Easing.linear }), -1);
    }, []);

    const uniforms = useDerivedValue(() => {
        // Simulate mouse movement with sine waves
        const t = time.value;
        const pointerX = 0.5 + Math.sin(t) * 0.3;
        const pointerY = 0.5 + Math.cos(t * 1.3) * 0.3;

        return {
            u_time: t,
            u_resolution: vec(w, h),
            u_pointer: vec(pointerX, pointerY)
        };
    }, [time]);

    if (!depthRuntimeEffect) return <View style={[styles.card, style]} />;

    return (
        <View style={[styles.card, style]}>
            <Canvas style={{ flex: 1 }}>
                <Rect x={0} y={0} width={w} height={h}>
                    <Shader source={depthRuntimeEffect} uniforms={uniforms} />
                </Rect>
            </Canvas>
            <View style={styles.overlay}>
                <Animated.Text style={styles.title}>FEATURED</Animated.Text>
            </View>
        </View>
    );
};

const styles = StyleSheet.create({
    card: {
        width: 300,
        height: 200,
        borderRadius: 20,
        overflow: 'hidden',
        backgroundColor: '#000',
    },
    overlay: {
        ...StyleSheet.absoluteFillObject,
        justifyContent: 'center',
        alignItems: 'center',
    },
    title: {
        color: 'white',
        fontSize: 32,
        fontWeight: '900',
        letterSpacing: 6,
        textShadowColor: 'rgba(0,0,0,0.75)',
        textShadowOffset: { width: 0, height: 2 },
        textShadowRadius: 10,
        fontVariant: ['small-caps'], // Make it look fancier
    }
});
