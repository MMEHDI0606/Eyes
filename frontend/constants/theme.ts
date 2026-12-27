import { Platform } from 'react-native';

// The colours, type and spacing of www.mehdisdone.dev, which this site is part of.
export const color = {
  background: '#0b0b0b',
  raised: '#151515',
  text: '#ececec',
  secondary: '#bcbcbc',
  tertiary: '#9b9b9b',
  line: '#262626',
  lineStrong: '#474747',

  // Status lights. Each is always beside words that say the same.
  ok: '#4ade80',
  attention: '#fbbf24',
  problem: '#ff6b6b',

  paper: '#cdcdcd',
  paperText: '#1a1a1a',
  paperSecondary: '#454545',
  paperTertiary: '#555555',
  paperLine: '#adadad',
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
  default: {
    display: 'serif',
    sans: 'sans-serif',
    mono: 'monospace',
  },
  web: {
    display: "'Besley', Georgia, system-ui, sans-serif",
    sans: "'Schibsted Grotesk', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
    mono: "'Red Hat Mono', ui-monospace, 'Cascadia Mono', monospace",
  },
});
