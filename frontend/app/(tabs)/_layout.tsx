import React from 'react';
import { Platform, View, StyleSheet, useWindowDimensions } from 'react-native';
import { Tabs } from 'expo-router';
import { useColorScheme } from '@/hooks/use-color-scheme';
import { Colors } from '@/constants/theme';
import { FloatingTabBar } from '@/components/FloatingTabBar';
import Sidebar from '@/components/Sidebar';
import { IconSymbol } from '@/components/ui/icon-symbol';

export default function TabLayout() {
  const colorScheme = useColorScheme();
  const { width } = useWindowDimensions();
  // Simple breakpoint for desktop sidebar
  const isDesktop = width > 768;

  if (isDesktop) {
    return (
      <View style={styles.desktopContainer}>
        <Sidebar />
        {/* Render the specific tab route content manually or use a Stack?
                  Expo Router Tabs don't easily allow "sidebar + content" structure if we want to keep the file-based routing 
                  acting as "Tabs". 
                  
                  Actually, sticking to <Tabs> but hiding the tab bar and wrapping the whole layout is tricky.
                  
                  Better approach: Return <Tabs> but with a custom wrapper?
                  No, <Tabs> controls the rendering of the screen.
                  
                  We can wrap the Tabs in a View flex-row.
               */}
        <View style={styles.contentContainer}>
          <Tabs
            screenOptions={{
              headerShown: false,
              tabBarStyle: { display: 'none' }, // Hide default tab bar
            }}
          >
            <Tabs.Screen name="index" />
            <Tabs.Screen name="explore" />
          </Tabs>
        </View>
      </View>
    );
  }

  return (
    <Tabs
      tabBar={(props) => <FloatingTabBar {...props} />}
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: Colors[colorScheme ?? 'light'].tint,
      }}>
      {/* Intelligence (Unfiltered) - First Position */}
      <Tabs.Screen
        name="intelligence"
        options={{
          title: 'Unfiltered',
          tabBarIcon: ({ color }) => <IconSymbol size={24} name="bolt.fill" color={color} />,
        }}
      />
      <Tabs.Screen
        name="index"
        options={{
          title: 'Feed',
          tabBarIcon: ({ color }) => <IconSymbol size={24} name="house.fill" color={color} />,
        }}
      />
      <Tabs.Screen
        name="explore"
        options={{
          title: 'Explore',
          tabBarIcon: ({ color }) => <IconSymbol size={24} name="magnifyingglass" color={color} />,
        }}
      />
      <Tabs.Screen
        name="saved"
        options={{
          title: 'Saved',
          tabBarIcon: ({ color }) => <IconSymbol size={24} name="bookmark.fill" color={color} />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: 'Profile',
          tabBarIcon: ({ color }) => <IconSymbol size={24} name="person.crop.circle" color={color} />,
        }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  desktopContainer: {
    flex: 1,
    flexDirection: 'row',
  },
  contentContainer: {
    flex: 1,
    // Add max-width container for the actual feed if we want 'centered' layout? 
    // Or full width. Reference site 'nippori' is full width grid.
  }
});
