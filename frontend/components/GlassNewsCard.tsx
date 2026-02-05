import React, { useEffect } from 'react';
import { View, Text, Image, StyleSheet, useColorScheme, Platform, Dimensions, Pressable } from 'react-native';
import { BlurView } from 'expo-blur';
import Animated, { FadeInDown, useAnimatedStyle, useSharedValue, withSpring, withTiming, withRepeat, withSequence, Easing, interpolateColor } from 'react-native-reanimated';
import * as Haptics from 'expo-haptics';
import { Typography, Colors } from '@/constants/theme';
import { LinearGradient } from 'expo-linear-gradient';

const { width } = Dimensions.get('window');

interface GlassNewsCardProps {
    post: {
        id: string;
        content: string;
        author_name: string;
        author_handle: string;
        avatar_url: string;
        created_at: string;
        category: string;
        sentiment?: string; // Optional field
        media_attachments: any[];
    };
    index: number;
}

export function GlassNewsCard({ post, index }: GlassNewsCardProps) {
    const colorScheme = useColorScheme();
    const isDark = colorScheme === 'dark';
    const theme = Colors[isDark ? 'dark' : 'light'];

    // Auto-detect if we should use the Neon accent
    const isTechOrCyber = ['Tech', 'Science', 'Crypto'].includes(post.category);
    const accentColor = isTechOrCyber ? theme.neonBlue : (theme.tint || '#007AFF');

    const cleanContent = post.content.replace(/<[^>]+>/g, '').trim();
    const hasMedia = post.media_attachments.length > 0;

    // Animation Values
    const scale = useSharedValue(1);
    const borderOpacity = useSharedValue(0.3);
    const glowIntensity = useSharedValue(0);

    // Pulse Effect for breaking news or high priority
    useEffect(() => {
        if (isTechOrCyber) {
            glowIntensity.value = withRepeat(
                withSequence(
                    withTiming(0.8, { duration: 2000, easing: Easing.inOut(Easing.ease) }),
                    withTiming(0.2, { duration: 2000, easing: Easing.inOut(Easing.ease) })
                ),
                -1,
                true
            );
        }
    }, [isTechOrCyber]);

    const animatedStyle = useAnimatedStyle(() => ({
        transform: [{ scale: scale.value }],
        borderColor: accentColor,
        borderWidth: 1,
        // Animating border color opacity is tricky in standard RN style without interpolateColor, 
        // using straight opacity on the border color string is easiest via style wrapper
        shadowColor: accentColor,
        shadowOpacity: glowIntensity.value,
        shadowRadius: 15,
    }));

    const onPressIn = () => {
        scale.value = withSpring(0.98);
        Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    };

    const onPressOut = () => {
        scale.value = withSpring(1);
    };

    return (
        <Animated.View
            entering={FadeInDown.delay(index * 80).springify().damping(14)}
            style={[styles.cardWrapper, Platform.OS === 'web' && { cursor: 'pointer' }]}
        >
            <Pressable
                onPressIn={onPressIn}
                onPressOut={onPressOut}
                onPress={() => Haptics.selectionAsync()}
                style={{ flex: 1 }}
            >
                <Animated.View style={[styles.innerContainer, animatedStyle, { backgroundColor: isDark ? '#000' : '#fff' }]}>

                    {/* Cinematic Background Image (if available) */}
                    {hasMedia ? (
                        <View style={StyleSheet.absoluteFill}>
                            <Image source={{ uri: post.media_attachments[0].url }} style={StyleSheet.absoluteFillObject} resizeMode="cover" />
                            <LinearGradient
                                colors={['rgba(0,0,0,0.1)', 'rgba(0,0,0,0.95)']}
                                style={StyleSheet.absoluteFillObject}
                                start={{ x: 0, y: 0 }}
                                end={{ x: 0, y: 1 }}
                            />
                        </View>
                    ) : (
                        <LinearGradient
                            colors={isDark ? ['#111', '#050505'] : ['#f5f5f5', '#fff']}
                            style={StyleSheet.absoluteFillObject}
                        />
                    )}

                    <BlurView
                        intensity={hasMedia ? 40 : 80}
                        tint={isDark ? 'dark' : 'light'}
                        style={styles.blurContainer}
                    >
                        {/* Header */}
                        <View style={styles.header}>
                            <View style={[styles.avatarContainer, { borderColor: accentColor }]}>
                                <Image source={{ uri: post.avatar_url }} style={styles.avatar} />
                            </View>
                            <View style={styles.headerText}>
                                <Text style={[styles.author, { color: hasMedia ? '#fff' : (isDark ? '#fff' : '#000') }]}>
                                    {post.author_name}
                                </Text>
                                <View style={styles.badgeRow}>
                                    {/* Category Badge */}
                                    <View style={[styles.badge, { borderColor: accentColor }]}>
                                        <Text style={[styles.badgeText, { color: accentColor }]}>{post.category.toUpperCase()}</Text>
                                    </View>

                                    {/* Sentiment Badge (if available) */}
                                    {post.sentiment && post.sentiment !== 'Neutral' && (
                                        <View style={[styles.badge, {
                                            borderColor: post.sentiment === 'Bullish' ? '#00FF9D' : '#FF0055',
                                            backgroundColor: post.sentiment === 'Bullish' ? 'rgba(0,255,157,0.1)' : 'rgba(255,0,85,0.1)'
                                        }]}>
                                            <Text style={[styles.badgeText, {
                                                color: post.sentiment === 'Bullish' ? '#00FF9D' : '#FF0055'
                                            }]}>
                                                {post.sentiment.toUpperCase()}
                                            </Text>
                                        </View>
                                    )}

                                    <Text style={[styles.handle, { color: hasMedia ? '#ccc' : '#888' }]}>{post.author_handle}</Text>
                                </View>
                            </View>
                        </View>

                        {/* Content Body */}
                        <Text style={[
                            styles.content,
                            {
                                color: hasMedia ? '#eee' : (isDark ? '#EEE' : '#111'),
                                textShadowColor: hasMedia ? 'rgba(0,0,0,0.5)' : 'transparent',
                                textShadowRadius: 4
                            }
                        ]} numberOfLines={6}>
                            {cleanContent}
                        </Text>

                        {/* Footer / Stats */}
                        <View style={styles.footer}>
                            <Text style={[styles.time, { color: hasMedia ? '#aaa' : '#888' }]}>
                                {new Date(post.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </Text>
                            {/* Decorative Cyber Line */}
                            <View style={[styles.cyberLine, { backgroundColor: accentColor }]} />
                        </View>

                    </BlurView>
                </Animated.View>
            </Pressable>
        </Animated.View>
    );
}

const styles = StyleSheet.create({
    cardWrapper: {
        marginBottom: 24, // More spacing
        marginHorizontal: 12,
        borderRadius: 24,
        shadowColor: "#000",
        shadowOffset: { width: 0, height: 12 }, // Deep shadow
        shadowOpacity: 0.5,
        shadowRadius: 16,
        elevation: 10,
    },
    innerContainer: {
        borderRadius: 24,
        overflow: 'hidden',
        flex: 1,
        borderWidth: 1,
        borderColor: 'rgba(255,255,255,0.1)'
    },
    blurContainer: {
        padding: 24,
        flex: 1,
        justifyContent: 'flex-end', // Push text to bottom if media exists
        minHeight: 200, // Ensure visual weight
    },
    header: {
        flexDirection: 'row',
        alignItems: 'center',
        marginBottom: 16,
    },
    avatarContainer: {
        width: 44,
        height: 44,
        borderRadius: 22,
        borderWidth: 0, // Clean look
        marginRight: 12,
        padding: 2,
        overflow: 'hidden',
        backgroundColor: 'rgba(0,0,0,0.3)'
    },
    avatar: {
        width: '100%',
        height: '100%',
        borderRadius: 20,
    },
    headerText: {
        flex: 1,
    },
    author: {
        fontFamily: 'SpaceGrotesk',
        fontSize: 18,
        fontWeight: '700',
        marginBottom: 4,
        letterSpacing: -0.5,
    },
    badgeRow: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 8,
    },
    badge: {
        paddingHorizontal: 8,
        paddingVertical: 2,
        borderRadius: 4,
        borderWidth: 1,
        backgroundColor: 'rgba(0,0,0,0.2)',
    },
    badgeText: {
        fontFamily: 'SpaceMono',
        fontSize: 9,
        fontWeight: '700',
        letterSpacing: 1,
    },
    handle: {
        fontFamily: 'SpaceMono',
        fontSize: 11,
    },
    content: {
        fontFamily: 'SpaceMono',
        fontSize: 15,
        lineHeight: 24,
        marginBottom: 20,
    },
    footer: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
    },
    time: {
        fontFamily: 'SpaceMono',
        fontSize: 10,
        textTransform: 'uppercase',
        letterSpacing: 1,
    },
    cyberLine: {
        height: 2,
        width: 40,
        borderRadius: 1,
    }
});
