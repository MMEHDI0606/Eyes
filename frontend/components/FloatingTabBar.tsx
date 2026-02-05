import React from 'react';
import { View, StyleSheet, TouchableOpacity, Dimensions } from 'react-native';
import { BlurView } from 'expo-blur';
import { IconSymbol } from '@/components/ui/icon-symbol';
import { useColorScheme } from 'react-native';
import { Colors } from '@/constants/theme';
import Animated, { useAnimatedStyle, useSharedValue, withSpring, withTiming, FadeIn } from 'react-native-reanimated';
import { BottomTabBarProps } from '@react-navigation/bottom-tabs';

const { width } = Dimensions.get('window');

export function FloatingTabBar({ state, descriptors, navigation }: BottomTabBarProps) {
    const colorScheme = useColorScheme();
    const theme = Colors[colorScheme ?? 'light'];
    const isDark = colorScheme === 'dark';

    return (
        <View style={styles.container}>
            <BlurView
                intensity={80}
                tint={isDark ? 'dark' : 'light'}
                style={[styles.capsule, { borderColor: isDark ? 'rgba(255,255,255,0.15)' : 'rgba(0,0,0,0.1)' }]}
            >
                {state.routes.map((route, index) => {
                    const { options } = descriptors[route.key];
                    const isFocused = state.index === index;

                    const onPress = () => {
                        const event = navigation.emit({
                            type: 'tabPress',
                            target: route.key,
                            canPreventDefault: true,
                        });

                        if (!isFocused && !event.defaultPrevented) {
                            navigation.navigate(route.name);
                        }
                    };

                    // Enhanced Icon Mapping
                    let iconName = 'house.fill';
                    if (route.name === 'index') iconName = 'house.fill';
                    if (route.name === 'explore') iconName = 'magnifyingglass';
                    if (route.name === 'intelligence') iconName = 'bolt.fill'; // or 'sparkles'
                    if (route.name === 'saved') iconName = 'bookmark.fill';
                    if (route.name === 'profile') iconName = 'person.crop.circle';

                    // Use Neon tint for focused state
                    const activeColor = isDark ? theme.neonBlue : theme.tint;

                    return (
                        <TabItem
                            key={route.key}
                            isFocused={isFocused}
                            onPress={onPress}
                            iconName={iconName}
                            activeColor={activeColor}
                            inactiveColor={theme.tabIconDefault}
                        />
                    );
                })}
            </BlurView>
        </View>
    );
}

// Sub-component for individual tab animations
const TabItem = ({ isFocused, onPress, iconName, activeColor, inactiveColor }: any) => {
    const scale = useSharedValue(1);

    React.useEffect(() => {
        if (isFocused) {
            scale.value = withSpring(1.2);
        } else {
            scale.value = withSpring(1);
        }
    }, [isFocused]);

    const animatedStyle = useAnimatedStyle(() => {
        return {
            transform: [{ scale: scale.value }]
        };
    });

    return (
        <TouchableOpacity
            onPress={onPress}
            style={styles.tabButton}
            activeOpacity={0.7}
        >
            <Animated.View style={animatedStyle}>
                <IconSymbol
                    name={iconName}
                    size={28}
                    color={isFocused ? activeColor : inactiveColor}
                />
            </Animated.View>
            {isFocused && (
                <Animated.View
                    entering={FadeIn.duration(200)}
                    style={[styles.dot, { backgroundColor: activeColor }]}
                />
            )}
        </TouchableOpacity>
    );
};

const styles = StyleSheet.create({
    container: {
        position: 'absolute',
        bottom: 30,
        width: width,
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 1000,
    },
    capsule: {
        flexDirection: 'row',
        width: width * 0.85, // Wider for 5 tabs
        height: 65,
        borderRadius: 35,
        borderWidth: 1,
        overflow: 'hidden',
        alignItems: 'center',
        justifyContent: 'space-around',
        paddingHorizontal: 10,
        // Shadows
        shadowColor: "#000",
        shadowOffset: { width: 0, height: 10 },
        shadowOpacity: 0.25,
        shadowRadius: 10,
        elevation: 10,
    },
    tabButton: {
        flex: 1,
        alignItems: 'center',
        justifyContent: 'center',
        height: '100%',
    },
    dot: {
        width: 4,
        height: 4,
        borderRadius: 2,
        position: 'absolute',
        bottom: 12,
    }
});
