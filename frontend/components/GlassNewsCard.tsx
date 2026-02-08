import React, { useEffect, useState } from 'react';
import { View, Text, Image, StyleSheet, useColorScheme, Platform, Dimensions, Pressable, Linking, Modal, ActivityIndicator } from 'react-native';
import Animated, { FadeInDown, useAnimatedStyle, useSharedValue, withSpring, withTiming, withRepeat, withSequence, Easing } from 'react-native-reanimated';
import * as Haptics from 'expo-haptics';
import { Colors } from '@/constants/theme';
import { Config } from '@/constants/Config';
import { BlurView } from 'expo-blur'; // Ensure BlurView is imported for Modal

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
        priority?: string; // "Breaking", "Must See", "Standard"
        impact_score?: number;
        media_attachments: any[];
    };
    index: number;
}

// Helper to parse links and add space
const formatContent = (content: string) => {
    // 1. Add space before http if missing
    let formatted = content.replace(/([^ ])(http)/g, '$1 $2');
    // 2. Remove HTML tags
    formatted = formatted.replace(/<[^>]+>/g, '').trim();
    return formatted;
};

// Component helper for clickable links
const ContentWithLinks = ({ content }: { content: string }) => {
    const words = formatContent(content).split(' ');

    return (
        <Text style={styles.content}>
            {words.map((word, index) => {
                const isLink = word.startsWith('http') || word.startsWith('www');
                if (isLink) {
                    return (
                        <Text
                            key={index}
                            style={{ color: '#0A84FF', textDecorationLine: 'underline' }}
                            onPress={() => Linking.openURL(word)}
                        >
                            {word}{' '}
                        </Text>
                    );
                }
                return <Text key={index}>{word} </Text>;
            })}
        </Text>
    );
};

export function GlassNewsCard({ post, index }: GlassNewsCardProps) {
    const colorScheme = useColorScheme();
    const isDark = colorScheme === 'dark';
    const theme = Colors[isDark ? 'dark' : 'light'];

    // State for Deep Dive Modal
    const [modalVisible, setModalVisible] = useState(false);
    const [verifying, setVerifying] = useState(false);
    const [verificationResult, setVerificationResult] = useState<{ status: string, history: string } | null>(null);

    const hasMedia = post.media_attachments.length > 0;
    const isBreaking = post.priority === 'Breaking';
    const isMustSee = post.priority === 'Must See';

    // Impact Glow Calculation
    const impact = post.impact_score || 1;
    const glowIntensity = impact / 10;
    const glowColor = isBreaking ? '#FF3B30' : (impact >= 7 ? '#FFD60A' : theme.tint);

    // Animation Values
    const scale = useSharedValue(1);

    // Deep Dive Handler
    const handleDeepDive = async () => {
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
        setModalVisible(true);
        setVerifying(true);
        setVerificationResult(null);

        try {
            const response = await fetch(`${Config.API_BASE_URL}/api/intelligence/verify`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ content: post.content })
            });
            const data = await response.json();
            setVerificationResult(data);
        } catch (e) {
            setVerificationResult({ status: 'Error', history: 'Could not reach Intelligence Oracle.' });
        } finally {
            setVerifying(false);
        }
    };

    const onPressIn = () => {
        scale.value = withTiming(0.98, { duration: 100 });
    };

    const onPressOut = () => {
        scale.value = withTiming(1, { duration: 100 });
    };

    const animatedStyle = useAnimatedStyle(() => ({
        transform: [{ scale: scale.value }],
    }));

    return (
        <>
            <Animated.View
                entering={FadeInDown.delay(index * 100).springify().damping(12)}
                style={[
                    styles.cardWrapper,
                    Platform.OS === 'web' && { cursor: 'pointer' },
                    {
                        shadowColor: glowColor,
                        shadowOpacity: 0.1 + (glowIntensity * 0.4), // Dynamic Shadow
                        shadowRadius: 4 + (glowIntensity * 10),
                        borderColor: glowColor,
                        borderWidth: impact >= 8 ? 1 : 0 // Subtle border for high impact
                    }
                ]}
            >
                <Pressable
                    onPressIn={onPressIn}
                    onPressOut={onPressOut}
                    onPress={() => Haptics.selectionAsync()}
                    onLongPress={handleDeepDive} // Trigger Deep Dive
                    delayLongPress={800} // Slightly faster than default
                    style={{ flex: 1 }}
                >
                    <Animated.View style={[styles.innerContainer, animatedStyle]}>

                        {/* Minimal: Image FIRST */}
                        {hasMedia && (
                            <View style={styles.mediaContainer}>
                                <Image source={{ uri: post.media_attachments[0].url }} style={styles.mediaImage} resizeMode="cover" />
                            </View>
                        )}

                        {/* Content Body */}
                        <View style={styles.blurContainer}>
                            {/* Header: Priority Badges + Author */}
                            <View style={styles.header}>
                                <View style={styles.avatarContainer}>
                                    <Image source={{ uri: post.avatar_url }} style={styles.avatar} />
                                </View>
                                <View style={styles.headerText}>
                                    <View>
                                        <Text style={[styles.author, { color: isDark ? '#E5E5EA' : '#333' }]}>
                                            {post.author_name}
                                        </Text>
                                        <Text style={{ fontSize: 10, color: '#888' }}>@{post.author_handle}</Text>
                                    </View>

                                    <View style={styles.badgeRow}>
                                        {/* Priority Badge */}
                                        {(isBreaking || isMustSee) && (
                                            <View style={[styles.badge, {
                                                backgroundColor: isBreaking ? '#FF3B30' : '#FFD60A',
                                                borderWidth: 0
                                            }]}>
                                                <Text style={[styles.badgeText, {
                                                    color: isBreaking ? '#FFF' : '#000',
                                                    fontWeight: '800' // Extra bold for priority
                                                }]}>
                                                    {isBreaking ? 'BREAKING' : 'MUST SEE'}
                                                </Text>
                                            </View>
                                        )}
                                        {/* Impact Badge */}
                                        {impact >= 5 && (
                                            <View style={[styles.badge, { borderColor: glowColor }]}>
                                                <Text style={[styles.badgeText, { color: glowColor }]}>
                                                    IMPACT {impact}/10
                                                </Text>
                                            </View>
                                        )}

                                        {/* Category Badge */}
                                        <View style={[styles.badge, { borderColor: isDark ? '#fff' : '#000' }]}>
                                            <Text style={[styles.badgeText, { color: isDark ? '#A1A1A6' : '#555' }]}>{post.category}</Text>
                                        </View>
                                    </View>
                                </View>
                            </View>

                            {/* Content: Link-Enabled Typography */}
                            <ContentWithLinks content={post.content} />

                            {/* Footer */}
                            <View style={styles.footer}>
                                {post.sentiment && post.sentiment !== 'Neutral' && (
                                    <Text style={[styles.badgeText, {
                                        color: post.sentiment === 'Bullish' ? (isDark ? '#30D158' : '#009944') : '#FF453A'
                                    }]}>
                                        {post.sentiment} &rarr;
                                    </Text>
                                )}
                                <Text style={styles.time}>
                                    {new Date(post.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                </Text>
                            </View>
                        </View>
                    </Animated.View>
                </Pressable>
            </Animated.View>

            {/* Deep Dive Modal */}
            <Modal
                animationType="slide"
                transparent={true}
                visible={modalVisible}
                onRequestClose={() => setModalVisible(false)}
            >
                <BlurView intensity={90} tint="dark" style={styles.centeredView}>
                    <View style={styles.modalView}>
                        <Text style={styles.modalTitle}>Intelligence Deep Dive</Text>

                        {verifying ? (
                            <ActivityIndicator size="large" color="#fff" style={{ marginVertical: 20 }} />
                        ) : (
                            verificationResult && (
                                <View>
                                    <Text style={[styles.modalStatus, {
                                        color: verificationResult.status === 'Verified' ? '#30D158' :
                                            verificationResult.status === 'Debunked' ? '#FF453A' : '#FFD60A'
                                    }]}>
                                        {verificationResult.status.toUpperCase()}
                                    </Text>
                                    <Text style={styles.modalText}>{verificationResult.history}</Text>
                                </View>
                            )
                        )}

                        <Pressable
                            style={[styles.button, styles.buttonClose]}
                            onPress={() => setModalVisible(false)}
                        >
                            <Text style={styles.textStyle}>Close Intelligence</Text>
                        </Pressable>
                    </View>
                </BlurView>
            </Modal>
        </>
    );
}

const styles = StyleSheet.create({
    cardWrapper: {
        marginBottom: 12, // Reduced from 20
        marginHorizontal: 12, // Reduced from 16
        backgroundColor: '#1C1C1E',
        borderRadius: 12, // Reduced from 16
        shadowColor: "#000",
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.1,
        shadowRadius: 4,
        elevation: 3,
    },
    innerContainer: {
        borderRadius: 12,
        overflow: 'hidden',
        backgroundColor: 'transparent',
    },
    mediaContainer: {
        height: 120, // Reduced from 220 (~Halved)
        width: '100%',
        backgroundColor: '#2C2C2E',
    },
    mediaImage: {
        width: '100%',
        height: '100%',
    },
    blurContainer: {
        padding: 12, // Reduced from 20
    },
    header: {
        flexDirection: 'row',
        alignItems: 'center',
        marginBottom: 8, // Reduced from 16
    },
    avatarContainer: {
        width: 24, // Reduced from 36
        height: 24,
        borderRadius: 12,
        marginRight: 8,
        backgroundColor: '#3A3A3C',
    },
    avatar: {
        width: '100%',
        height: '100%',
        borderRadius: 12,
    },
    headerText: {
        flex: 1,
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    author: {
        fontFamily: 'SpaceGrotesk',
        fontSize: 12, // Reduced from 14
        fontWeight: '600',
        color: '#E5E5EA',
    },
    badgeRow: {
        flexDirection: 'column',
        alignItems: 'flex-end',
        gap: 2,
    },
    badge: {
        paddingHorizontal: 6, // Reduced form 10
        paddingVertical: 2, // Reduced from 4
        borderRadius: 4,
        borderWidth: 1,
        borderColor: '#3A3A3C',
    },
    badgeText: {
        fontFamily: 'SpaceMono',
        fontSize: 8, // Reduced from 10
        fontWeight: '600',
        color: '#A1A1A6',
        textTransform: 'uppercase',
    },
    content: {
        fontFamily: 'SpaceGrotesk',
        fontSize: 14, // Reduced from 18
        lineHeight: 20, // Reduced from 26
        fontWeight: '500',
        color: '#FFFFFF',
        marginBottom: 10, // Reduced from 16
    },
    footer: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginTop: 4,
        borderTopWidth: 1,
        borderTopColor: '#3A3A3C',
        paddingTop: 8,
    },
    time: {
        fontFamily: 'SpaceMono',
        fontSize: 10,
        color: '#8E8E93',
    },
    // ... Modal styles remain similar or can be compacted if needed, but card is priority
    centeredView: {
        flex: 1,
        justifyContent: 'center',
        alignItems: 'center',
    },
    modalView: {
        margin: 20,
        backgroundColor: '#000',
        borderRadius: 20,
        padding: 35,
        alignItems: 'center',
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.25,
        shadowRadius: 4,
        elevation: 5,
        borderWidth: 1,
        borderColor: '#333',
        width: '90%'
    },
    modalTitle: {
        fontSize: 20,
        fontWeight: 'bold',
        color: '#fff',
        marginBottom: 15,
        fontFamily: 'SpaceGrotesk'
    },
    modalStatus: {
        fontSize: 18,
        fontWeight: '800',
        marginBottom: 10,
        textAlign: 'center',
        fontFamily: 'SpaceMono'
    },
    modalText: {
        marginBottom: 20,
        textAlign: 'center',
        color: '#ccc',
        fontSize: 14,
        lineHeight: 20
    },
    button: {
        borderRadius: 20,
        padding: 10,
        elevation: 2,
        marginTop: 10,
        width: 160
    },
    buttonClose: {
        backgroundColor: '#333',
    },
    textStyle: {
        color: 'white',
        fontWeight: 'bold',
        textAlign: 'center',
        fontSize: 12
    },
});
