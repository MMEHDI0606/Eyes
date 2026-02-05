import { StyleSheet, FlatList, View, Text } from 'react-native';
import { useState, useCallback } from 'react';
import { useFocusEffect } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { GlassNewsCard } from '@/components/GlassNewsCard';
import { Colors } from '@/constants/theme';
import { useColorScheme } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

export default function SavedScreen() {
    const [savedPosts, setSavedPosts] = useState<any[]>([]);
    const colorScheme = useColorScheme();
    const theme = Colors[colorScheme ?? 'light'];

    const loadSavedPosts = useCallback(async () => {
        try {
            const keys = await AsyncStorage.getAllKeys();
            const savedKeys = keys.filter(k => k.startsWith('saved_post_'));
            const posts = await AsyncStorage.multiGet(savedKeys);
            const parsedPosts = posts.map(([_, value]) => value ? JSON.parse(value) : null).filter(Boolean);
            setSavedPosts(parsedPosts.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()));
        } catch (e) {
            console.error('Failed to load saved posts', e);
        }
    }, []);

    useFocusEffect(
        useCallback(() => {
            loadSavedPosts();
        }, [loadSavedPosts])
    );

    return (
        <SafeAreaView style={[styles.container, { backgroundColor: theme.background }]} edges={['top']}>
            <Text style={[styles.header, { color: theme.text }]}>SAVED</Text>
            <FlatList
                data={savedPosts}
                keyExtractor={(item) => item.id}
                renderItem={({ item, index }) => <GlassNewsCard post={item} index={index} />}
                contentContainerStyle={{ paddingBottom: 100 }}
                ListEmptyComponent={
                    <View style={styles.emptyContainer}>
                        <Text style={[styles.emptyText, { color: theme.icon }]}>No saved stories yet.</Text>
                    </View>
                }
            />
        </SafeAreaView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
    },
    header: {
        fontSize: 32,
        fontFamily: 'SpaceGrotesk',
        fontWeight: '900',
        padding: 24,
        letterSpacing: -1,
    },
    emptyContainer: {
        padding: 40,
        alignItems: 'center',
    },
    emptyText: {
        fontFamily: 'SpaceMono',
        fontSize: 14,
        opacity: 0.6,
    }
});
