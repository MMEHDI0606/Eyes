import { Platform } from 'react-native';

export const color = {
  background: '#020202',
  text: '#FFFFFF',
  secondary: 'rgba(255, 255, 255, 0.85)',
  tertiary: 'rgba(255, 255, 255, 0.6)',
  link: '#00D9FF',
  line: 'rgba(255, 255, 255, 0.2)',
  panel: '#0B0E11',
  ok: '#5BE49B',
  attention: '#FFB454',
  problem: '#FF8A80',
};

export const Layout = {
  spacing: {
    xs: 4,
    sm: 8,
    md: 16,
    lg: 24,
    xl: 40,
  },
};

export const Fonts = Platform.select({
  ios: {
    sans: 'Inter',
  },
  default: {
    sans: 'sans-serif',
  },
  web: {
    sans: "'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
  },
});
