/**
 * Below are the colors that are used in the app. The colors are defined in the light and dark mode.
 * There are many other ways to style your app. For example, [Nativewind](https://www.nativewind.dev/), [Tamagui](https://tamagui.dev/), [unistyles](https://reactnativeunistyles.vercel.app), etc.
 */

import { Platform } from 'react-native';

const tintColorLight = '#0a7ea4';
const tintColorDark = '#fff';

export const Colors = {
  light: {
    text: '#11181C',
    background: '#fff',
    tint: tintColorLight,
    icon: '#687076',
    tabIconDefault: '#687076',
    tabIconSelected: tintColorLight,
    // Cyber Accents
    neonBlue: '#007AFF', // Toned down for light mode
    neonPink: '#FF2D55',
    glassBorder: 'rgba(0,0,0,0.1)',
  },
  dark: {
    text: '#ECEDEE',
    background: '#050505', // Deep Obsidian
    tint: '#00F0FF', // Cyber Cyan
    icon: '#9BA1A6',
    tabIconDefault: '#9BA1A6',
    tabIconSelected: '#00F0FF',
    // Cyber Accents
    neonBlue: '#00F0FF',
    neonPink: '#FF003C',
    glassBorder: 'rgba(255,255,255,0.15)',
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
  // "Studio" Style: Huge, bold, Grotesk headers
  display: {
    fontSize: 56,
    fontWeight: '700' as const,
    letterSpacing: -2,
    lineHeight: 60,
    fontFamily: 'SpaceGrotesk',
  },
  header1: {
    fontSize: 32,
    fontWeight: '700' as const,
    letterSpacing: -1,
    lineHeight: 36,
    fontFamily: 'SpaceGrotesk',
  },
  header2: {
    fontSize: 24,
    fontWeight: '700' as const,
    letterSpacing: -0.5,
    lineHeight: 28,
    fontFamily: 'SpaceGrotesk',
  },
  // Mono for data/details (Library feel)
  body: {
    fontSize: 16, // Larger body text
    fontWeight: '400' as const,
    lineHeight: 26,
    letterSpacing: 0.2, // Airier
    fontFamily: 'SpaceMono',
  },
  caption: {
    fontSize: 12,
    fontWeight: '400' as const,
    textTransform: 'uppercase' as const,
    letterSpacing: 1.0,
    color: '#888',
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
