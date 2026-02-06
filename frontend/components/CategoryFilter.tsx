import React from 'react';
import { FlatList, Text, TouchableOpacity, StyleSheet, View, useColorScheme } from 'react-native';
import { Colors } from '@/constants/theme';

const CATEGORIES = ["All", "Breaking", "Must See", "Trending", "Global", "Tech", "Fitness", "Sports", "Politics", "Business", "Science", "Entertainment", "Local"];

interface CategoryFilterProps {
    selectedCategory: string;
    onSelectCategory: (category: string) => void;
}

export function CategoryFilter({ selectedCategory, onSelectCategory }: CategoryFilterProps) {
    const colorScheme = useColorScheme();
    const isDark = colorScheme === 'dark';
    const theme = Colors[colorScheme ?? 'light'];

    return (
        <View style={styles.container}>
            <FlatList
                horizontal
                data={CATEGORIES}
                keyExtractor={(item) => item}
                showsHorizontalScrollIndicator={false}
                contentContainerStyle={styles.listContainer}
                renderItem={({ item }) => {
                    const isSelected = selectedCategory === item;
                    return (
                        <TouchableOpacity
                            style={[
                                styles.button,
                                {
                                    backgroundColor: isSelected ? (isDark ? '#fff' : '#000') : 'transparent',
                                    borderColor: isDark ? '#fff' : '#000',
                                }
                            ]}
                            onPress={() => onSelectCategory(item)}
                        >
                            <Text style={[
                                styles.text,
                                {
                                    color: isSelected ? (isDark ? '#000' : '#fff') : (isDark ? '#fff' : '#000'),
                                }
                            ]}>
                                {item}
                            </Text>
                        </TouchableOpacity>
                    );
                }}
            />
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        paddingVertical: 20,
        backgroundColor: 'transparent',
    },
    listContainer: {
        paddingHorizontal: 0,
        gap: 8,
    },
    button: {
        paddingHorizontal: 24, // Wider hit area
        paddingVertical: 12,
        borderRadius: 0, // Sharp corners
        borderWidth: 1.5,
        marginRight: -1, // Collapse borders for a grid feel? No, keep separated for buttons.
        marginLeft: 10,
    },
    text: {
        fontFamily: 'SpaceGrotesk',
        fontWeight: '600',
        fontSize: 14,
        letterSpacing: -0.5,
        textTransform: 'uppercase',
    },
});
