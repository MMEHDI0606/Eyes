/**
 * EXPERIMENTAL THEME: The Sovereign Intelligence Terminal
 * Deep Space + Ultra-Frosted Glass + Industrial Precision
 */

import { Platform } from 'react-native';

// The Sovereign Color Palette
export const SovereignColors = {
  // Deep Space Background
  deepSpace: '#020202',
  deepSpaceRGB: '2, 2, 2',

  // Ultra-Frosted Glass
  glass: 'rgba(255, 255, 255, 0.03)',
  glassHover: 'rgba(255, 255, 255, 0.06)',
  glassBorder: 'rgba(255, 255, 255, 0.2)',
  glassBorderThin: 'rgba(255, 255, 255, 0.1)',

  // Suppression Orb States
  orb: {
    calm: '#0066FF',       // Blue - Low suppression
    elevated: '#FFD60A',   // Yellow - Medium
    critical: '#FF3131',   // Red - High suppression
  },

  // Holographic Effects
  holographic: {
    primary: '#00FFFF',    // Cyan
    secondary: '#FF00FF',  // Magenta
    tertiary: '#00FF00',   // Green
  },

  // Text Hierarchy
  text: {
    primary: '#FFFFFF',
    secondary: 'rgba(255, 255, 255, 0.85)',
    tertiary: 'rgba(255, 255, 255, 0.6)',
    ghost: 'rgba(255, 255, 255, 0.15)',  // Background kinetic text
  },

  // Intelligence Gradients
  gradient: {
    vital: 'linear-gradient(135deg, #FF0055 0%, #FF3131 100%)',
    shadow: 'linear-gradient(135deg, #FF3131 0%, #FF8C00 100%)',
    translation: 'linear-gradient(135deg, #00D9FF 0%, #0066FF 100%)',
  },
};

// Experimental Typography
export const SovereignTypography = {
  // Oversized Display Sans
  display: {
    fontSize: 72,
    fontWeight: '600' as const,
    letterSpacing: -3.0,
    lineHeight: 76,
    fontFamily: Platform.select({
      web: "'Inter', sans-serif",
      default: 'System',
    }),
  },

  // Headlines (Semi-Bold)
  headline: {
    fontSize: 48,
    fontWeight: '600' as const,
    letterSpacing: -2.0,
    lineHeight: 52,
    fontFamily: Platform.select({
      web: "'Inter', sans-serif",
      default: 'System',
    }),
  },

  // Monospace Inter for Meta-Data (+2px tracking)
  metadata: {
    fontSize: 11,
    fontWeight: '500' as const,
    letterSpacing: 2.0,
    lineHeight: 16,
    textTransform: 'uppercase' as const,
    fontFamily: Platform.select({
      web: "'IBM Plex Mono', monospace",
      default: 'Menlo',
    }),
  },

  // Industrial Body
  body: {
    fontSize: 16,
    fontWeight: '400' as const,
    letterSpacing: 0,
    lineHeight: 24,
    fontFamily: Platform.select({
      web: "'Inter', sans-serif",
      default: 'System',
    }),
  },

  // Kinetic Background (200px Outline)
  kinetic: {
    fontSize: 200,
    fontWeight: '900' as const,
    letterSpacing: -10.0,
    textTransform: 'uppercase' as const,
    fontFamily: Platform.select({
      web: "'Inter', sans-serif",
      default: 'System',
    }),
  },
};

// Experimental Effects
export const SovereignEffects = {
  // Backdrop Blur
  blur: {
    light: 'blur(10px) saturate(150%)',
    medium: 'blur(15px) saturate(180%)',
    heavy: 'blur(25px) saturate(200%)',
  },

  // 3D Perspective
  perspective: 1000,

  // Tilt Constraints
  tilt: {
    maxRotateX: 10,
    maxRotateY: 10,
  },

  // Glitch Animation
  glitch: {
    duration: 200,
    offset: 5,
    colors: ['#00FFFF', '#FF00FF', '#FFFFFF'],
  },

  // Liquid Cursor
  cursor: {
    size: 40,
    lagDuration: 200, // 0.2s
    glow: 20,
  },
};

// Experimental Layout
export const SovereignLayout = {
  // Spacing Scale
  spacing: {
    xs: 4,
    sm: 8,
    md: 16,
    lg: 24,
    xl: 40,
    xxl: 80,
    massive: 120,
  },

  // Border Radius
  radius: {
    sm: 8,
    md: 16,
    lg: 24,
    xl: 32,
  },

  // Grid
  masonry: {
    columns: {
      mobile: 1,
      tablet: 2,
      desktop: 3,
    },
    gap: 24,
  },

  // Ticker
  ticker: {
    width: 80,
    fontSize: 14,
    letterSpacing: 1.5,
  },
};

// Animation Timings
export const SovereignAnimations = {
  // Entry Stagger
  staggerDelay: 80, // ms per card

  // Durations
  duration: {
    fast: 200,
    normal: 400,
    slow: 600,
    deliberate: 800,
  },

  // Easing
  easing: {
    industrial: [0.65, 0, 0.35, 1], // Cubic bezier
    smooth: [0.25, 0.1, 0.25, 1],
  },

  // Orb Pulse
  orbPulse: {
    duration: 2000,
    scale: [1, 1.15, 1],
  },
};

// Mesh Gradient Noise (for background)
export const MeshGradientNoise = {
  colors: [
    'rgba(0, 102, 255, 0.05)',    // Blue
    'rgba(255, 49, 49, 0.05)',    // Red
    'rgba(255, 214, 10, 0.05)',   // Yellow
    'rgba(0, 255, 65, 0.05)',     // Green
  ],
  blur: 80,
  opacity: 0.3,
};

// Export legacy Colors for compatibility
export const Colors = {
  intelligence: {
    background: SovereignColors.deepSpace,
    surface: SovereignColors.glass,
    surfaceHover: SovereignColors.glassHover,
    text: SovereignColors.text.primary,
    textSecondary: SovereignColors.text.secondary,
    textTertiary: SovereignColors.text.tertiary,
    accentLow: '#00FF41',
    accentHigh: '#FF3131',
    accentWarning: '#FFD60A',
    glassBorder: SovereignColors.glassBorder,
    glassBorderHover: SovereignColors.glassBorderThin,
    glassGlow: 'rgba(0, 255, 65, 0.2)',
    suppression: {
      low: '#00FF41',
      medium: '#FFD60A',
      high: '#FF8C00',
      critical: '#FF3131',
    },
    shadowSignal: '#FF3131',
    shadowSignalGlow: 'rgba(255, 49, 49, 0.4)',
    vitalSignal: '#FF0055',
    vitalSignalGlow: 'rgba(255, 0, 85, 0.5)',
    translation: '#00D9FF',
    translationGlow: 'rgba(0, 217, 255, 0.3)',
  },
  dark: {
    text: '#FFFFFF',
    background: '#020202',
    tint: '#FFFFFF',
    icon: '#666666',
    tabIconDefault: '#444444',
    tabIconSelected: '#FFFFFF',
    neonBlue: '#00D9FF',
    neonPink: '#FF3131',
    glassBorder: 'rgba(255,255,255,0.1)',
    border: '#38383A',
  },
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

export const Typography = SovereignTypography;
export const Layout = SovereignLayout;
