import React from 'react';
import { FlatList, Text, TouchableOpacity, StyleSheet, View, useColorScheme } from 'react-native';
import { Colors } from '@/constants/theme';
import { FlowGradient } from './FlowGradient';

const CATEGORIES = ["All", "Global", "Tech", "Fitness", "Sports", "Politics", "Business", "Science", "Entertainment", "Local"];

interface CategoryFilterProps {
    selectedCategory: string;
    onSelectCategory: (category: string) => void;
}

export function CategoryFilter({ selectedCategory, onSelectCategory }: CategoryFilterProps) {
    const colorScheme = useColorScheme();
    const theme = Colors[colorScheme ?? 'light'];

    return (
        <View style={styles.container}>
            <View style={StyleSheet.absoluteFill}>
                <FlowGradient height={70} />
            </View>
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
                                    backgroundColor: isSelected ? theme.tint : 'rgba(0,0,0,0.3)', // Glassy
                                    borderColor: isSelected ? theme.tint : 'rgba(255,255,255,0.3)',
                                }
                            ]}
                            onPress={() => onSelectCategory(item)}
                        >
                            <Text style={[
                                styles.text,
                                {
                                    color: '#fff',
                                    textShadowColor: 'rgba(0,0,0,0.5)',
                                    textShadowOffset: { width: 0, height: 1 },
                                    textShadowRadius: 3,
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
        paddingVertical: 12,
    },
    listContainer: {
        paddingHorizontal: 16,
    },
    button: {
        paddingHorizontal: 20,
        paddingVertical: 10,
        borderRadius: 4, // More squared/tech look
        borderWidth: 1,
        marginRight: 10,
    },
    text: {
        // ...Typography.caption, // Cant spread if Typography not imported in this scope, let's imply or import
        fontFamily: 'SpaceMono',
        fontWeight: '700',
        fontSize: 12,
        letterSpacing: 1,
        textTransform: 'uppercase',
    },
});
