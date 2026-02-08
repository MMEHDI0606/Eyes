import { StyleSheet, FlatList, ActivityIndicator, View, RefreshControl, Text, useWindowDimensions } from 'react-native';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { GlassNewsCard } from '@/components/GlassNewsCard';
import { CategoryFilter } from '@/components/CategoryFilter';
import { Config } from '@/constants/Config';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useColorScheme } from 'react-native';
import { Colors } from '@/constants/theme';
import Animated, { useSharedValue, useAnimatedScrollHandler } from 'react-native-reanimated';
import { KineticHeader } from '@/components/KineticHeader';

export default function TabOneScreen() {
  const [posts, setPosts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [isLive, setIsLive] = useState(false);

  // WebSocket Logic
  useEffect(() => {
    let ws: WebSocket;
    let reconnectTimeout: ReturnType<typeof setTimeout>;

    const connect = () => {
      const wsUrl = Config.API_BASE_URL.replace('http', 'ws') + '/ws/live-news';
      console.log(`Connecting to WS: ${wsUrl}`);
      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        setIsLive(true);
        console.log('WS Connected');
      };

      ws.onmessage = (e) => {
        try {
          const message = JSON.parse(e.data);
          if (message.type === 'new_post') {
            // LayoutAnimation.configureNext(LayoutAnimation.Presets.easeInEaseOut); // Requires import and setup on Android
            // For now, let's just prepend. Reanimated enters automatically if configured.
            setPosts(prev => [message.data, ...prev]);
          }
        } catch (err) {
          console.error('WS Parse Error', err);
        }
      };

      ws.onclose = () => {
        setIsLive(false);
        console.log('WS Disconnected, reconnecting in 5s...');
        reconnectTimeout = setTimeout(connect, 5000);
      };

      ws.onerror = (e) => {
        console.warn('WS Error', e);
      };
    };

    connect();

    return () => {
      if (ws) ws.close();
      clearTimeout(reconnectTimeout);
    };
  }, []);

  const colorScheme = useColorScheme();
  const theme = Colors[colorScheme ?? 'light'];

  // Layout Logic
  const { width } = useWindowDimensions();
  const isDesktop = width > 768;
  const numColumns = isDesktop ? 3 : 1;

  // Kinetic Scroll Value
  const scrollY = useSharedValue(0);
  const scrollHandler = useAnimatedScrollHandler((event) => {
    scrollY.value = event.contentOffset.y;
  });

  /* Infinite Scroll Logic */
  const [nextMaxId, setNextMaxId] = useState<string | null>(null);
  const [isLoadingMore, setIsLoadingMore] = useState(false);

  const fetchPosts = useCallback(async (isRefresh = false) => {
    if (loading && !isRefresh) return;

    try {
      if (isRefresh) {
        setLoading(true);
        setError(null);
      }

      const url = `${Config.API_BASE_URL}/api/feed?limit=40`;
      console.log(`Fetching: ${url}`);

      const response = await fetch(url);
      if (!response.ok) throw new Error(`Fetch failed: ${response.status}`);

      const data = await response.json();

      // Priority Mapping
      const priorityWeights: Record<string, number> = {
        'Breaking': 3,
        'Must See': 2,
        'Standard': 1
      };

      // Sort: High Priority -> Newer Date
      const sortedData = data.sort((a: any, b: any) => {
        const priorityA = priorityWeights[a.priority] || 1;
        const priorityB = priorityWeights[b.priority] || 1;

        if (priorityA !== priorityB) {
          return priorityB - priorityA; // Descending Priority
        }

        // If priority match, sort by date desc
        return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      });

      setPosts(sortedData);

      // Determine next cursor (last id)
      if (sortedData.length > 0) {
        setNextMaxId(sortedData[sortedData.length - 1].id); // Note: Pagination might be tricky with client-side sort
      }

    } catch (err: any) {
      setError(err.message || 'Error fetching feed');
      console.error(err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  const loadMore = useCallback(async () => {
    if (isLoadingMore || !nextMaxId) return;

    try {
      setIsLoadingMore(true);
      const url = `${Config.API_BASE_URL}/api/feed?limit=40&max_id=${nextMaxId}`;
      console.log(`Loading more: ${url}`);

      const response = await fetch(url);
      if (!response.ok) throw new Error("Failed to load more");

      const newData = await response.json();

      if (newData.length > 0) {
        setPosts(prev => [...prev, ...newData]);
        setNextMaxId(newData[newData.length - 1].id);
      } else {
        setNextMaxId(null); // End of feed
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoadingMore(false);
    }
  }, [nextMaxId, isLoadingMore]);

  useEffect(() => {
    fetchPosts(true);
  }, []);

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    fetchPosts(true);
  }, [fetchPosts]);

  const filteredPosts = useMemo(() => {
    if (selectedCategory === "All") return posts;
    if (selectedCategory === "Breaking") return posts.filter(post => post.priority === "Breaking");
    if (selectedCategory === "Must See") return posts.filter(post => post.priority === "Must See");

    return posts.filter(post => post.category === selectedCategory);
  }, [posts, selectedCategory]);

  if (loading) {
    return (
      <View style={[styles.center, { backgroundColor: theme.background }]}>
        <ActivityIndicator size="large" color={theme.tint} />
        <Text style={{ color: theme.text, marginTop: 20, opacity: 0.5 }}>
          Connecting to {Config.API_BASE_URL}...
        </Text>
      </View>
    );
  }

  if (error) {
    return (
      <View style={[styles.center, { backgroundColor: theme.background, padding: 20 }]}>
        <Text style={[styles.errorText, { color: 'red', textAlign: 'center', marginBottom: 10 }]}>Error: {error}</Text>
        <Text style={[styles.retryText, { color: theme.tint, fontSize: 18 }]} onPress={() => fetchPosts(true)}>Tap to retry</Text>
      </View>
    );
  }

  return (
    <SafeAreaView style={[styles.container, { backgroundColor: theme.background }]} edges={['top']}>
      {/* Hide KineticHeader on Desktop for now or adapt it? 
          On Desktop, scrolling usually doesn't collapse headers the same way.
          Let's keep it but maybe it won't be as prominent if width is wide.
      */}
      <KineticHeader scrollY={scrollY}>
        {isLive && (
          <View style={{
            position: 'absolute',
            right: 20,
            top: 20,
            flexDirection: 'row',
            alignItems: 'center',
            backgroundColor: 'rgba(0,0,0,0.6)',
            paddingHorizontal: 8,
            paddingVertical: 4,
            borderRadius: 12
          }}>
            <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: '#30D158', marginRight: 6 }} />
            <Text style={{ color: '#fff', fontSize: 10, fontWeight: '700' }}>LIVE</Text>
          </View>
        )}
      </KineticHeader>

      <Animated.FlatList
        key={numColumns} // Force re-render when columns change
        data={filteredPosts}
        numColumns={numColumns}
        columnWrapperStyle={isDesktop ? styles.row : undefined}
        renderItem={({ item, index }) => (
          <View style={{ flex: 1 / numColumns, maxWidth: isDesktop ? '33%' : '100%', padding: isDesktop ? 8 : 0 }}>
            <GlassNewsCard post={item} index={index} />
          </View>
        )}
        keyExtractor={(item) => item.id}
        onScroll={scrollHandler}
        scrollEventThrottle={16}
        onEndReached={loadMore}
        onEndReachedThreshold={0.5}
        ListFooterComponent={
          isLoadingMore ? (
            <View style={{ padding: 20 }}>
              <ActivityIndicator size="small" color={theme.tint} />
            </View>
          ) : null
        }
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={theme.tint} />
        }
        contentContainerStyle={styles.listContent}
        ListHeaderComponent={
          <CategoryFilter
            selectedCategory={selectedCategory}
            onSelectCategory={setSelectedCategory}
          />
        }
        ListEmptyComponent={
          !loading ? (
            <View style={styles.center}>
              <Text style={[styles.emptyText, { color: theme.text }]}>No posts in {selectedCategory}</Text>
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
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 20,
  },
  listContent: {
    paddingBottom: 20,
    paddingTop: 10,
  },
  errorText: {
    color: 'red',
    marginBottom: 10,
  },
  retryText: {
    color: '#007AFF', // Blue
  },
  emptyText: {
    fontSize: 16,
    marginTop: 20,
  },
  row: {
    justifyContent: 'flex-start',
    paddingHorizontal: 8,
  }
});
