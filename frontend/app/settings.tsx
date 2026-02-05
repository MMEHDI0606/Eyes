import React from 'react';
import { View, Text, StyleSheet, Switch, ScrollView, TouchableOpacity, useColorScheme } from 'react-native';
import { useRouter } from 'expo-router';
import { BlurView } from 'expo-blur';
import { Colors } from '@/constants/theme';
import { IconSymbol } from '@/components/ui/icon-symbol';

export default function SettingsScreen() {
    const router = useRouter();
    const colorScheme = useColorScheme();
    const theme = Colors[colorScheme ?? 'light'];
    const isDark = colorScheme === 'dark';

    const [isDenseMode, setIsDenseMode] = React.useState(false);
    const [autoTranslate, setAutoTranslate] = React.useState(true);

    return (
        <View style={[styles.container, { backgroundColor: theme.background }]}>
            {/* Header */}
            <View style={styles.header}>
                <TouchableOpacity onPress={() => router.back()} style={styles.closeButton}>
                    <IconSymbol name="xmark" size={24} color={theme.text} />
                </TouchableOpacity>
                <Text style={[styles.title, { color: theme.text }]}>Settings</Text>
            </View>

            <ScrollView contentContainerStyle={styles.content}>
                {/* Visual Section */}
                <SectionHeader title="VISUAL" color={theme.text} />
                <SettingItem
                    label="Dark Mode"
                    subLabel="Managed by System"
                    value={isDark}
                    disabled
                    theme={theme}
                />
                <SettingItem
                    label="Dense Layout"
                    subLabel="More content, less whitespace"
                    value={isDenseMode}
                    onValueChange={setIsDenseMode}
                    theme={theme}
                />

                <SettingItem
                    label="Reduce Motion"
                    subLabel="Disable parallax & heavy effects"
                    value={false} // Todo: Wire up to global context
                    onValueChange={() => { }}
                    theme={theme}
                />
                <SettingItem
                    label="High Contrast"
                    subLabel="Increase legibility"
                    value={false}
                    onValueChange={() => { }}
                    theme={theme}
                />

                {/* Intelligence Section */}
                <SectionHeader title="INTELLIGENCE" color={theme.text} />
                <SettingItem
                    label="Auto-Translate"
                    subLabel="Translate non-English posts"
                    value={autoTranslate}
                    onValueChange={setAutoTranslate}
                    theme={theme}
                />

                {/* About Section */}
                <View style={styles.aboutContainer}>
                    <IconSymbol name="eye.fill" size={40} color={theme.tint} style={{ marginBottom: 10 }} />
                    <Text style={[styles.aboutText, { color: theme.text }]}>EYES v1.0.0</Text>
                    <Text style={[styles.aboutSub, { color: theme.icon }]}>Intelligence Console</Text>
                </View>
            </ScrollView>
        </View>
    );
}

const SectionHeader = ({ title, color }: { title: string, color: string }) => (
    <Text style={[styles.sectionHeader, { color, opacity: 0.5 }]}>{title}</Text>
);

const SettingItem = ({ label, subLabel, value, onValueChange, disabled, theme }: any) => (
    <View style={[styles.itemContainer, { borderBottomColor: theme.icon + '20' }]}>
        <View style={{ flex: 1 }}>
            <Text style={[styles.itemLabel, { color: theme.text }]}>{label}</Text>
            {subLabel && <Text style={[styles.itemSub, { color: theme.icon }]}>{subLabel}</Text>}
        </View>
        <Switch
            value={value}
            onValueChange={onValueChange}
            disabled={disabled}
            trackColor={{ false: '#767577', true: theme.tint }}
            thumbColor={value ? '#fff' : '#f4f3f4'}
        />
    </View>
);

const styles = StyleSheet.create({
    container: {
        flex: 1,
    },
    header: {
        flexDirection: 'row',
        alignItems: 'center',
        padding: 20,
        paddingTop: 60, // Safe Area
    },
    closeButton: {
        padding: 10,
        marginRight: 15,
    },
    title: {
        fontSize: 32,
        fontFamily: 'SpaceMono', // or Editorial font
        fontWeight: 'bold',
    },
    content: {
        padding: 20,
    },
    sectionHeader: {
        fontSize: 12,
        fontWeight: '700',
        letterSpacing: 1.5,
        marginBottom: 15,
        marginTop: 20,
    },
    itemContainer: {
        flexDirection: 'row',
        alignItems: 'center',
        paddingVertical: 15,
        borderBottomWidth: 1,
    },
    itemLabel: {
        fontSize: 18,
        fontWeight: '500',
    },
    itemSub: {
        fontSize: 14,
        marginTop: 4,
    },
    aboutContainer: {
        alignItems: 'center',
        marginTop: 60,
    },
    aboutText: {
        fontSize: 16,
        fontWeight: 'bold',
    },
    aboutSub: {
        fontSize: 14,
    }
});
