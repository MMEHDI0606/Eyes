/**
 * Below are the colors that are used in the app. The colors are defined in the light and dark mode.
 * There are many other ways to style your app. For example, [Nativewind](https://www.nativewind.dev/), [Tamagui](https://tamagui.dev/), [unistyles](https://reactnativeunistyles.vercel.app), etc.
 */

import { Platform } from 'react-native';

const tintColorLight = '#0a7ea4';
const tintColorDark = '#fff';

export const Colors = {
  light: {
    text: '#000000', // Absolute Black
    background: '#F4F4F0', // Warm Off-White (Paper)
    tint: '#000000',
    icon: '#000000',
    tabIconDefault: '#999999',
    tabIconSelected: '#000000',
    // Swiss Accents
    neonBlue: '#000000', // Replaced with Black
    neonPink: '#FF3B30', // International Orange (Warning)
    glassBorder: 'rgba(0,0,0,0.05)',
    border: '#E5E5EA', // Standard Light Border
  },
  dark: {
    text: '#FFFFFF',
    background: '#080808', // Soft Black
    tint: '#FFFFFF',
    icon: '#666666',
    tabIconDefault: '#444444',
    tabIconSelected: '#FFFFFF',
    // Swiss Accents
    neonBlue: '#FFFFFF',
    neonPink: '#FF453A', // Accessible Orange
    glassBorder: 'rgba(255,255,255,0.1)',
    border: '#38383A', // Standard Dark Border
  },
};

export const Fonts = Platform.select({
  ios: {
    sans: 'System',
    serif: 'Times New Roman',
    rounded: 'System',
    mono: 'Menlo',
  },
  default: {
    sans: 'sans-serif',
    serif: 'serif',
    rounded: 'sans-serif-rounded',
    mono: 'monospace',
  },
  web: {
    sans: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
    serif: "Georgia, 'Times New Roman', serif",
    rounded: "'SF Pro Rounded', 'Hiragino Maru Gothic ProN', Meiryo, 'MS PGothic', sans-serif",
    mono: "SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace",
  },
});

export const Typography = {
  // "Swiss Poster" Style: Massive, tight tracking, plain.
  display: {
    fontSize: 64,
    fontWeight: '800' as const,
    letterSpacing: -3.0,
    lineHeight: 64,
    fontFamily: 'SpaceGrotesk',
    textTransform: 'uppercase' as const,
  },
  header1: {
    fontSize: 36,
    fontWeight: '600' as const,
    letterSpacing: -1.5,
    lineHeight: 40,
    fontFamily: 'SpaceGrotesk',
  },
  header2: {
    fontSize: 24,
    fontWeight: '500' as const,
    letterSpacing: -0.5,
    lineHeight: 30,
    fontFamily: 'SpaceGrotesk',
  },
  // Mono for data/details - keep small and precise
  body: {
    fontSize: 14,
    fontWeight: '400' as const,
    lineHeight: 22,
    letterSpacing: 0,
    fontFamily: 'SpaceMono',
  },
  caption: {
    fontSize: 10,
    fontWeight: '500' as const,
    textTransform: 'uppercase' as const,
    letterSpacing: 1.5,
    color: '#666',
    fontFamily: 'SpaceMono',
  }
};

export const Layout = {
  spacing: {
    xs: 4,
    sm: 8,
    md: 16,
    lg: 24,
    xl: 40,
    xxl: 80, // Generous whitespace
  },
  radius: {
    sm: 8,
    md: 16,
    lg: 24,
    pill: 999,
  }
};
