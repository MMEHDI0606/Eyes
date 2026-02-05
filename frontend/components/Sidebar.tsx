import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Platform } from 'react-native';
import { useRouter, usePathname } from 'expo-router';
import { BlurView } from 'expo-blur';
import { Colors, Typography } from '@/constants/theme';
import { IconSymbol } from '@/components/ui/icon-symbol';
import Animated, { useAnimatedStyle, withSpring, useSharedValue, withTiming } from 'react-native-reanimated';
import { useColorScheme } from '@/hooks/use-color-scheme';

const SIDEBAR_WIDTH = 280;

export default function Sidebar() {
    const colorScheme = useColorScheme();
    const theme = Colors[colorScheme ?? 'light'];
    const router = useRouter();
    const pathname = usePathname();

    const navItems = [
        { name: 'feed', icon: 'house.fill', route: '/' },
        { name: 'explore', icon: 'magnifyingglass', route: '/explore' },
        { name: 'intelligence', icon: 'waveform.path.ecg', route: '/intelligence' },
        { name: 'saved', icon: 'bookmark.fill', route: '/saved' },
    ];

    return (
        <View style={[styles.container, { backgroundColor: theme.background, borderRightColor: theme.border }]}>
            {/* Logo Area */}
            <View style={styles.logoContainer}>
                <Text style={[styles.logoText, { color: theme.text }]}>EYES.</Text>
                <Text style={[styles.versionText, { color: theme.icon }]}>V1.0.0</Text>
            </View>

            {/* Navigation */}
            <View style={styles.navContainer}>
                {navItems.map((item) => {
                    const isActive = pathname === item.route || (item.route !== '/' && pathname.startsWith(item.route));
                    return (
                        <NavItem
                            key={item.name}
                            item={item}
                            isActive={isActive}
                            theme={theme}
                            onPress={() => router.push(item.route)}
                        />
                    );
                })}
            </View>

            {/* Bottom Actions */}
            <View style={styles.footer}>
                <TouchableOpacity onPress={() => router.push('/settings')} style={styles.settingsButton}>
                    <IconSymbol name="gear" size={20} color={theme.icon} />
                    <Text style={[styles.footerText, { color: theme.icon }]}>Settings</Text>
                </TouchableOpacity>
            </View>
        </View>
    );
}

const NavItem = ({ item, isActive, theme, onPress }: any) => {
    const hover = useSharedValue(0);

    const animatedStyle = useAnimatedStyle(() => {
        return {
            backgroundColor: isActive ? theme.surface : withTiming(hover.value ? theme.icon + '20' : 'transparent'),
            transform: [{ scale: withSpring(isActive ? 1.02 : hover.value ? 1.01 : 1) }]
        };
    });

    return (
        <TouchableOpacity
            onPress={onPress}
            activeOpacity={0.8}
            onHoverIn={() => (hover.value = 1)}
            onHoverOut={() => (hover.value = 0)}
            style={{ marginBottom: 8 }}
        >
            <Animated.View style={[styles.navItem, animatedStyle]}>
                <IconSymbol
                    name={item.icon}
                    size={20}
                    color={isActive ? theme.tint : theme.icon}
                />
                <Text style={[
                    styles.navText,
                    { color: isActive ? theme.text : theme.icon, fontWeight: isActive ? '700' : '400' }
                ]}>
                    {item.name.toUpperCase()}
                </Text>
                {isActive && <View style={[styles.activeIndicator, { backgroundColor: theme.tint }]} />}
            </Animated.View>
        </TouchableOpacity>
    );
};

const styles = StyleSheet.create({
    container: {
        width: SIDEBAR_WIDTH,
        height: '100%',
        padding: 32,
        borderRightWidth: 1,
        // On web, this will be fixed left
    },
    logoContainer: {
        marginBottom: 60,
    },
    logoText: {
        fontFamily: 'SpaceGrotesk',
        fontSize: 42,
        fontWeight: '900',
        letterSpacing: -2,
    },
    versionText: {
        fontFamily: 'SpaceMono',
        fontSize: 10,
        marginTop: 4,
        letterSpacing: 2,
    },
    navContainer: {
        flex: 1,
    },
    navItem: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingVertical: 14,
        paddingHorizontal: 16,
        borderRadius: 12,
        overflow: 'hidden',
    },
    navText: {
        fontFamily: 'SpaceMono',
        fontSize: 14,
        marginLeft: 16,
        letterSpacing: 1,
    },
    activeIndicator: {
        position: 'absolute',
        left: 0,
        width: 3,
        height: '60%',
        borderRadius: 2,
    },
    footer: {
        borderTopWidth: 1,
        borderTopColor: '#33333330', // subtle
        paddingTop: 24,
    },
    settingsButton: {
        flexDirection: 'row',
        alignItems: 'center',
    },
    footerText: {
        fontFamily: 'SpaceMono',
        fontSize: 14,
        marginLeft: 12,
    }
});
