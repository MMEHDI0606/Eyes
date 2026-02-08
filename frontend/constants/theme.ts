/**
 * Below are the colors that are used in the app. The colors are defined in the light and dark mode.
 * There are many other ways to style your app. For example, [Nativewind](https://www.nativewind.dev/), [Tamagui](https://tamagui.dev/), [unistyles](https://reactnativeunistyles.vercel.app), etc.
 */

import { Platform } from 'react-native';

// Cyber-Brutalist / Glassmorphic Intelligence Terminal Theme

export const Colors = {
  // Nippori Minimalist + Cyber-Brutalist
  intelligence: {
    // Base
    background: '#000000', // Pure black
    surface: 'rgba(20, 20, 20, 0.8)', // Glassmorphic surface
    surfaceHover: 'rgba(30, 30, 30, 0.9)',

    // Text
    text: '#FFFFFF', // Pure white
    textSecondary: 'rgba(255, 255, 255, 0.7)',
    textTertiary: 'rgba(255, 255, 255, 0.5)',

    // Accents
    accentLow: '#00FF41', // Matrix green (low suppression)
    accentHigh: '#FF3131', // Alert red (high suppression)
    accentWarning: '#FFD60A', // Warning yellow

    // Glassmorphic borders
    glassBorder: 'rgba(255, 255, 255, 0.1)',
    glassBorderHover: 'rgba(255, 255, 255, 0.2)',
    glassGlow: 'rgba(0, 255, 65, 0.2)',

    // Suppression gradient (1-10)
    suppression: {
      low: '#00FF41',      // 1-3: Covered
      medium: '#FFD60A',   // 4-6: Partial
      high: '#FF8C00',     // 7-8: Minimal
      critical: '#FF3131', // 9-10: Suppressed
    },

    // Shadow Signal
    shadowSignal: '#FF3131',
    shadowSignalGlow: 'rgba(255, 49, 49, 0.4)',

    // Vital Signal
    vitalSignal: '#FF0055',
    vitalSignalGlow: 'rgba(255, 0, 85, 0.5)',

    // Translation
    translation: '#00D9FF',
    translationGlow: 'rgba(0, 217, 255, 0.3)',
  },

  // Legacy support
  light: {
    text: '#000000',
    background: '#FFFFFF',
    tint: '#000000',
    icon: '#000000',
    tabIconDefault: '#999999',
    tabIconSelected: '#000000',
    neonBlue: '#00D9FF',
    neonPink: '#FF3131',
    glassBorder: 'rgba(0,0,0,0.1)',
    border: '#E5E5EA',
  },
  dark: {
    text: '#FFFFFF',
    background: '#000000',
    tint: '#FFFFFF',
    icon: '#666666',
    tabIconDefault: '#444444',
    tabIconSelected: '#FFFFFF',
    neonBlue: '#00D9FF',
    neonPink: '#FF3131',
    glassBorder: 'rgba(255,255,255,0.1)',
    border: '#38383A',
  },
};

export const Fonts = Platform.select({
  ios: {
    mono: 'Menlo',
    sans: 'Inter',
  },
  default: {
    mono: 'monospace',
    sans: 'sans-serif',
  },
  web: {
    mono: "'IBM Plex Mono', 'Menlo', 'Monaco', 'Consolas', 'Liberation Mono', monospace",
    sans: "'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
  },
});

export const Typography = {
  // Intelligence Terminal Typography
  header: {
    fontSize: 48,
    fontWeight: '700' as const,
    letterSpacing: -2.0,
    lineHeight: 52,
    fontFamily: Fonts?.mono || 'monospace',
    textTransform: 'uppercase' as const,
  },
  title: {
    fontSize: 24,
    fontWeight: '600' as const,
    letterSpacing: -0.5,
    lineHeight: 30,
    fontFamily: Fonts?.mono || 'monospace',
  },
  subtitle: {
    fontSize: 16,
    fontWeight: '500' as const,
    letterSpacing: 0,
    lineHeight: 22,
    fontFamily: Fonts?.mono || 'monospace',
  },
  body: {
    fontSize: 14,
    fontWeight: '400' as const,
    lineHeight: 20,
    letterSpacing: 0,
    fontFamily: Fonts?.sans || 'sans-serif',
  },
  caption: {
    fontSize: 11,
    fontWeight: '500' as const,
    textTransform: 'uppercase' as const,
    letterSpacing: 1.0,
    fontFamily: Fonts?.mono || 'monospace',
  },
  mono: {
    fontSize: 12,
    fontWeight: '400' as const,
    lineHeight: 18,
    letterSpacing: 0,
    fontFamily: Fonts?.mono || 'monospace',
  },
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
