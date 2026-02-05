import { StyleSheet, View, Text, Image, ScrollView, TouchableOpacity, useWindowDimensions } from 'react-native';
import { useColorScheme } from 'react-native';
import { Colors } from '@/constants/theme';
import { SafeAreaView } from 'react-native-safe-area-context';
import { IconSymbol } from '@/components/ui/icon-symbol';
import { BlurView } from 'expo-blur';
import { useState } from 'react';
import { useNavigation, useRouter } from 'expo-router';

export default function ProfileScreen() {
    const colorScheme = useColorScheme();
    const theme = Colors[colorScheme ?? 'light'];
    const router = useRouter();

    // Mock Profile Data
    const user = {
        name: "Journalist One",
        handle: "@reporter_alpha",
        role: "Lead Editor",
        avatar: "https://i.pravatar.cc/150?u=a042581f4e29026704d",
        stats: {
            reads: 124,
            saved: 42,
            time: "12h"
        }
    };

    return (
        <SafeAreaView style={[styles.container, { backgroundColor: theme.background }]} edges={['top']}>
            <ScrollView contentContainerStyle={styles.scrollContent}>

                {/* Header / Avatar */}
                <View style={styles.header}>
                    <View style={styles.avatarContainer}>
                        <Image source={{ uri: user.avatar }} style={styles.avatar} />
                        <View style={styles.statusBadge} />
                    </View>
                    <Text style={[styles.name, { color: theme.text }]}>{user.name}</Text>
                    <Text style={[styles.handle, { color: theme.icon }]}>{user.handle}</Text>
                    <View style={[styles.roleBadge, { borderColor: theme.tint }]}>
                        <Text style={[styles.roleText, { color: theme.tint }]}>{user.role}</Text>
                    </View>
                </View>

                {/* Stats Grid */}
                <View style={styles.statsRow}>
                    <BlurView intensity={20} tint={colorScheme === 'dark' ? 'light' : 'dark'} style={styles.statCard}>
                        <Text style={[styles.statValue, { color: theme.text }]}>{user.stats.reads}</Text>
                        <Text style={[styles.statLabel, { color: theme.icon }]}>Reads</Text>
                    </BlurView>
                    <BlurView intensity={20} tint={colorScheme === 'dark' ? 'light' : 'dark'} style={styles.statCard}>
                        <Text style={[styles.statValue, { color: theme.text }]}>{user.stats.saved}</Text>
                        <Text style={[styles.statLabel, { color: theme.icon }]}>Saved</Text>
                    </BlurView>
                    <BlurView intensity={20} tint={colorScheme === 'dark' ? 'light' : 'dark'} style={styles.statCard}>
                        <Text style={[styles.statValue, { color: theme.text }]}>{user.stats.time}</Text>
                        <Text style={[styles.statLabel, { color: theme.icon }]}>Read Time</Text>
                    </BlurView>
                </View>

                {/* Settings / Actions */}
                <View style={styles.section}>
                    <Text style={[styles.sectionTitle, { color: theme.icon }]}>PREFERENCES</Text>

                    <TouchableOpacity style={[styles.row, { borderBottomColor: theme.icon + '20' }]}>
                        <View style={styles.rowLeft}>
                            <IconSymbol name="gear" size={20} color={theme.text} />
                            <Text style={[styles.rowLabel, { color: theme.text }]}>General Settings</Text>
                        </View>
                        <IconSymbol name="chevron.right" size={16} color={theme.icon} />
                    </TouchableOpacity>

                    <TouchableOpacity style={[styles.row, { borderBottomColor: theme.icon + '20' }]}>
                        <View style={styles.rowLeft}>
                            <IconSymbol name="bell" size={20} color={theme.text} />
                            <Text style={[styles.rowLabel, { color: theme.text }]}>Notifications</Text>
                        </View>
                        <IconSymbol name="chevron.right" size={16} color={theme.icon} />
                    </TouchableOpacity>

                    <TouchableOpacity style={[styles.row, { borderBottomColor: theme.icon + '20' }]}>
                        <View style={styles.rowLeft}>
                            <IconSymbol name="moon" size={20} color={theme.text} />
                            <Text style={[styles.rowLabel, { color: theme.text }]}>Appearance</Text>
                        </View>
                        <Text style={{ color: theme.icon, marginRight: 8 }}>System</Text>
                        <IconSymbol name="chevron.right" size={16} color={theme.icon} />
                    </TouchableOpacity>
                </View>

                <View style={styles.section}>
                    <Text style={[styles.sectionTitle, { color: theme.icon }]}>DATA</Text>
                    <TouchableOpacity style={[styles.row, { borderBottomColor: theme.icon + '20' }]}>
                        <View style={styles.rowLeft}>
                            <IconSymbol name="icloud.and.arrow.down" size={20} color={theme.text} />
                            <Text style={[styles.rowLabel, { color: theme.text }]}>Sync Sources</Text>
                        </View>
                        <IconSymbol name="chevron.right" size={16} color={theme.icon} />
                    </TouchableOpacity>
                </View>

                <TouchableOpacity style={styles.logoutButton}>
                    <Text style={styles.logoutText}>Log Out</Text>
                </TouchableOpacity>

            </ScrollView>
        </SafeAreaView>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
    },
    scrollContent: {
        paddingBottom: 100,
    },
    header: {
        alignItems: 'center',
        paddingVertical: 40,
    },
    avatarContainer: {
        marginBottom: 16,
        position: 'relative',
    },
    avatar: {
        width: 100,
        height: 100,
        borderRadius: 50,
    },
    statusBadge: {
        width: 20,
        height: 20,
        borderRadius: 10,
        backgroundColor: '#4ade80', // Green
        position: 'absolute',
        bottom: 0,
        right: 0,
        borderWidth: 3,
        borderColor: '#000',
    },
    name: {
        fontFamily: 'SpaceGrotesk',
        fontSize: 24,
        fontWeight: '700',
        marginBottom: 4,
    },
    handle: {
        fontFamily: 'SpaceMono',
        fontSize: 14,
        marginBottom: 12,
    },
    roleBadge: {
        borderWidth: 1,
        paddingHorizontal: 12,
        paddingVertical: 4,
        borderRadius: 20,
    },
    roleText: {
        fontFamily: 'SpaceMono',
        fontSize: 10,
        textTransform: 'uppercase',
    },
    statsRow: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        paddingHorizontal: 20,
        marginBottom: 40,
    },
    statCard: {
        flex: 1,
        marginHorizontal: 4,
        padding: 16,
        borderRadius: 16,
        alignItems: 'center',
        overflow: 'hidden',
    },
    statValue: {
        fontFamily: 'SpaceGrotesk',
        fontSize: 20,
        fontWeight: 'bold',
        marginBottom: 4,
    },
    statLabel: {
        fontFamily: 'SpaceMono',
        fontSize: 10,
        textTransform: 'uppercase',
    },
    section: {
        paddingHorizontal: 20,
        marginBottom: 32,
    },
    sectionTitle: {
        fontFamily: 'SpaceMono',
        fontSize: 12,
        marginBottom: 16,
        letterSpacing: 1,
    },
    row: {
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        paddingVertical: 16,
        borderBottomWidth: 1,
    },
    rowLeft: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 12,
    },
    rowLabel: {
        fontFamily: 'SpaceGrotesk',
        fontSize: 16,
    },
    logoutButton: {
        marginHorizontal: 20,
        padding: 16,
        backgroundColor: '#fee2e2',
        borderRadius: 12,
        alignItems: 'center',
    },
    logoutText: {
        color: '#ef4444',
        fontFamily: 'SpaceMono',
        fontWeight: 'bold',
    }

});
