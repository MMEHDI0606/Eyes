import { StyleSheet, TextInput, FlatList, ActivityIndicator, View, Text, TouchableOpacity } from 'react-native';
import { useState } from 'react';
import { GlassNewsCard } from '@/components/GlassNewsCard';
import { Colors } from '@/constants/theme';
import { useColorScheme } from 'react-native';
import { Config } from '@/constants/Config';
import { SafeAreaView } from 'react-native-safe-area-context';
import { IconSymbol } from '@/components/ui/icon-symbol';
import DateTimePicker from '@react-native-community/datetimepicker';
import { Platform } from 'react-native';
import { HulyLaser } from '@/components/HulyLaser';

export default function TabTwoScreen() {
  const [query, setQuery] = useState('');
  const [posts, setPosts] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const colorScheme = useColorScheme();
  const theme = Colors[colorScheme ?? 'light'];

  // Date State
  const [date, setDate] = useState(new Date());
  const [showPicker, setShowPicker] = useState(false);
  const [filterDate, setFilterDate] = useState<Date | null>(null);

  const searchPosts = async (searchQuery?: string) => {
    const q = searchQuery || query;
    if (!q.trim()) return;

    setLoading(true);
    setError(null);
    setPosts([]); // Clear previous
    try {
      const response = await fetch(`${Config.API_BASE_URL}/api/search?q=${encodeURIComponent(q)}`);
      if (!response.ok) {
        throw new Error('Search failed');
      }
      const data = await response.json();

      let results = data;
      if (filterDate) {
        const filterStr = filterDate.toISOString().split('T')[0];
        results = results.filter((p: any) => p.created_at.startsWith(filterStr));
      }

      setPosts(results);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  };

  const onChangeDate = (event: any, selectedDate?: Date) => {
    const currentDate = selectedDate || date;
    setShowPicker(Platform.OS === 'ios');
    setDate(currentDate);
    setFilterDate(currentDate);
  };

  /* Quick Select Flags */
  const QUICK_FLAGS = [
    { code: 'US', flag: '🇺🇸', name: 'USA' },
    { code: 'CA', flag: '🇨🇦', name: 'Canada' },
    { code: 'GB', flag: '🇬🇧', name: 'UK' },
    { code: 'PK', flag: '🇵🇰', name: 'Pakistan' },
    { code: 'IN', flag: '🇮🇳', name: 'India' },
    { code: 'SA', flag: '🇸🇦', name: 'KSA' },
    { code: 'JP', flag: '🇯🇵', name: 'Japan' },
  ];

  const handleFlagPress = (countryName: string) => {
    setQuery(countryName);
    searchPosts(countryName); // Pass query directly
  };

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: theme.background }]} edges={['top']}>
      <View style={styles.header}>
        <Text style={[styles.title, { color: theme.text }]}>SEARCH</Text>
        <HulyLaser style={{ marginTop: 5, width: '100%', height: 2 }} />
      </View>

      <View style={styles.searchContainer}>
        <TextInput
          style={[styles.input, { backgroundColor: theme.text + '10', color: theme.text }]}
          placeholder="Search country, topic, or #hashtag..."
          placeholderTextColor={theme.icon}
          value={query}
          onChangeText={setQuery}
          onSubmitEditing={() => searchPosts(query)}
          returnKeyType="search"
        />
        <TouchableOpacity onPress={() => searchPosts(query)} style={[styles.searchButton, { backgroundColor: theme.tint }]}>
          <IconSymbol name="magnifyingglass" size={24} color="white" />
        </TouchableOpacity>
      </View>

      {/* Quick Select Row */}
      <View style={styles.flagContainer}>
        <FlatList
          horizontal
          showsHorizontalScrollIndicator={false}
          data={QUICK_FLAGS}
          keyExtractor={item => item.code}
          renderItem={({ item }) => (
            <TouchableOpacity
              style={[styles.flagButton, { backgroundColor: theme.text + '05', borderColor: theme.border }]}
              onPress={() => handleFlagPress(item.name)}
            >
              <Text style={{ fontSize: 20 }}>{item.flag}</Text>
            </TouchableOpacity>
          )}
          contentContainerStyle={{ gap: 8, paddingHorizontal: 16 }}
        />
      </View>

      <View style={styles.filterContainer}>
        <TouchableOpacity onPress={() => setShowPicker(true)} style={[styles.dateButton, { backgroundColor: theme.text + '05', borderColor: theme.border }]}>
          <IconSymbol name="calendar" size={16} color={theme.tint} />
          <Text style={[styles.dateText, { color: theme.tint }]}>
            {filterDate ? filterDate.toDateString() : "Select Date"}
          </Text>
        </TouchableOpacity>
        {filterDate && (
          <TouchableOpacity onPress={() => setFilterDate(null)}>
            <Text style={styles.clearDate}>Clear</Text>
          </TouchableOpacity>
        )}
      </View>

      {showPicker && (
        <DateTimePicker
          testID="dateTimePicker"
          value={date}
          mode="date"
          display="default"
          onChange={onChangeDate}
        />
      )}

      {loading && <ActivityIndicator size="large" color={theme.tint} style={{ marginTop: 20 }} />}
      {error && <Text style={styles.errorText}>{error}</Text>}

      <FlatList
        data={posts}
        renderItem={({ item, index }) => (
          <GlassNewsCard post={item} index={index} />
        )}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        ListEmptyComponent={
          !loading && query ? (
            <View style={styles.emptyContainer}>
              <Text style={[styles.emptyText, { color: theme.icon }]}>No results found.</Text>
            </View>
          ) : null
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
    padding: 24,
    paddingBottom: 10,
  },
  title: {
    fontSize: 32,
    fontWeight: '900',
    fontFamily: 'SpaceGrotesk',
    letterSpacing: -1,
  },
  searchContainer: {
    flexDirection: 'row',
    padding: 16,
    paddingTop: 0,
    alignItems: 'center',
    gap: 12,
  },
  input: {
    flex: 1,
    height: 50,
    borderRadius: 12,
    paddingHorizontal: 16,
    fontFamily: 'SpaceGrotesk',
    fontSize: 16,
  },
  searchButton: {
    width: 50,
    height: 50,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  filterContainer: {
    flexDirection: 'row',
    paddingHorizontal: 16,
    alignItems: 'center',
    marginBottom: 20,
  },
  dateButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    borderWidth: 1,
  },
  dateText: {
    marginLeft: 8,
    fontFamily: 'SpaceMono',
    fontSize: 12,
  },
  clearDate: {
    marginLeft: 16,
    color: '#ff4444',
    fontFamily: 'SpaceMono',
    fontSize: 12,
  },
  listContent: {
    paddingBottom: 100,
  },
  errorText: {
    color: 'red',
    textAlign: 'center',
    marginTop: 20,
    fontFamily: 'SpaceMono',
  },
  emptyContainer: {
    padding: 40,
    alignItems: 'center',
  },
  emptyText: {
    fontFamily: 'SpaceMono',
    opacity: 0.5,
  },
  flagContainer: {
    height: 50,
    marginBottom: 10
  },
  flagButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 1,
  }
});
