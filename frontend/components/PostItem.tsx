import React from 'react';
import { View, Text, Image, StyleSheet, Linking, TouchableOpacity } from 'react-native';
import { useColorScheme } from 'react-native';

const Colors = {
    light: {
        background: '#ffffff',
        text: '#000000',
        subtext: '#666666',
        border: '#eeeeee',
        card: '#f8f9fa',
    },
    dark: {
        background: '#1a1a1a',
        text: '#ffffff',
        subtext: '#aaaaaa',
        border: '#333333',
        card: '#242424',
    },
};

interface PostProps {
    post: {
        id: string;
        content: string;
        author_name: string;
        author_handle: string;
        avatar_url: string;
        created_at: string;
        url?: string;
        media_attachments: any[];
    };
}

export function PostItem({ post }: PostProps) {
    const colorScheme = useColorScheme() ?? 'light';
    const theme = Colors[colorScheme as keyof typeof Colors];

    const cleanContent = post.content.replace(/<[^>]+>/g, ''); // Simple HTML strip

    return (
        <View style={[styles.container, { backgroundColor: theme.card, borderColor: theme.border }]}>
            <View style={styles.header}>
                <Image source={{ uri: post.avatar_url }} style={styles.avatar} />
                <View style={styles.headerText}>
                    <Text style={[styles.name, { color: theme.text }]}>{post.author_name}</Text>
                    <Text style={[styles.handle, { color: theme.subtext }]}>{post.author_handle}</Text>
                </View>
            </View>

            <Text style={[styles.content, { color: theme.text }]}>{cleanContent}</Text>

            {post.media_attachments.length > 0 && (
                <Image
                    source={{ uri: post.media_attachments[0].url }}
                    style={styles.media}
                    resizeMode="cover"
                />
            )}

            {/* Footer/Time */}
            <View style={styles.footer}>
                <Text style={[styles.time, { color: theme.subtext }]}>
                    {new Date(post.created_at).toLocaleString()}
                </Text>
            </View>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        padding: 15,
        marginVertical: 8,
        marginHorizontal: 16,
        borderRadius: 12,
        borderWidth: 1,
        shadowColor: '#000',
        shadowOffset: { width: 0, height: 2 },
        shadowOpacity: 0.1,
        shadowRadius: 4,
        elevation: 3,
    },
    header: {
        flexDirection: 'row',
        alignItems: 'center',
        marginBottom: 10,
    },
    avatar: {
        width: 40,
        height: 40,
        borderRadius: 20,
        marginRight: 10,
    },
    headerText: {
        flex: 1,
    },
    name: {
        fontWeight: 'bold',
        fontSize: 16,
    },
    handle: {
        fontSize: 14,
    },
    content: {
        fontSize: 15,
        lineHeight: 22,
        marginBottom: 10,
    },
    media: {
        width: '100%',
        height: 200,
        borderRadius: 8,
        marginBottom: 10,
    },
    footer: {
        flexDirection: 'row',
        justifyContent: 'flex-end',
    },
    time: {
        fontSize: 12,
    }
});
