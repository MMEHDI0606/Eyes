import React, { useEffect } from 'react';
import { StyleSheet, View, Platform, ActivityIndicator } from 'react-native';
import { Canvas, Circle, Group, Mask, Skia, Shader, vec } from '@shopify/react-native-skia';
import { useSharedValue, withRepeat, withTiming, Easing, useDerivedValue } from 'react-native-reanimated';

// Glowing Moon / Orb Shader
const moonShaderSource = `
uniform float u_time;
uniform vec2 u_center;
uniform float u_radius;

float hash( vec2 p ) {
	return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);
}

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
    float dist = distance(pos, u_center);
    
    // If outside radius, discard (handled by Circle masking usually, but good for safety)
    // if (dist > u_radius) { discard; }
    
    vec2 uv = (pos - u_center) / u_radius;
    
    // Rotate UVs
    float angle = u_time * 0.5;
    mat2 rot = mat2(cos(angle), -sin(angle), sin(angle), cos(angle));
    uv = rot * uv;
    
    // 3D Sphere mapping approximation
    float r = length(uv);
    float f = (1.0 - sqrt(1.0 - r*r)) / r;
    vec2 uv_sphere = uv * f;

    float n = noise(uv_sphere * 5.0 + u_time * 0.2);
    
    vec3 color = vec3(0.9, 0.9, 1.0); // Base moon white
    color = mix(color, vec3(0.5, 0.0, 1.0), n); // Mix with Purple
    
    // Rim lighting
    float rim = 1.0 - sqrt(1.0 - r*r);
    color += vec3(0.5, 0.8, 1.0) * pow(rim, 3.0);

    return vec4(color, 1.0);
}
`;

// const moonRuntimeEffect = Skia.RuntimeEffect.Make(moonShaderSource);

export const NexusLoader: React.FC = () => {
    if (Platform.OS === 'web') {
        return <ActivityIndicator size="large" color="#800080" />;
    }

    const time = useSharedValue(0);
    const size = 100;
    const r = size / 2;

    const moonRuntimeEffect = React.useMemo(() => Skia.RuntimeEffect.Make(moonShaderSource), []);

    useEffect(() => {
        time.value = withRepeat(withTiming(100, { duration: 50000, easing: Easing.linear }), -1);
    }, []);

    const uniforms = useDerivedValue(() => {
        return {
            u_time: time.value,
            u_center: vec(r, r),
            u_radius: r,
        };
    }, [time, r]);

    if (!moonRuntimeEffect) return <View style={{ width: size, height: size, backgroundColor: 'white', borderRadius: r }} />;

    return (
        <View style={{ width: size, height: size }}>
            <Canvas style={{ flex: 1 }}>
                <Circle cx={r} cy={r} r={r}>
                    <Shader source={moonRuntimeEffect} uniforms={uniforms} />
                </Circle>
            </Canvas>
        </View>
    );
};
