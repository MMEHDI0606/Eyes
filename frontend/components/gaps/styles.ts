import { StyleSheet, type TextStyle } from 'react-native';

import { color, Fonts, Layout } from '@/constants/theme';

const display = { color: color.text, fontFamily: Fonts?.display, fontWeight: '500' } as const;
const sans = { fontFamily: Fonts?.sans } as const;
const link = {
  ...sans,
  color: color.text,
  textDecorationLine: 'underline',
  textDecorationColor: color.tertiary,
} as const;

/** About 70 characters of body text to the line. */
export const column = { maxWidth: 640 };
export const wrap = { overflowWrap: 'anywhere' } as TextStyle;
/** Colours a tag with a status colour of the theme. */
export const tinted = (tint: string) => ({ color: tint, borderColor: tint });
/** A small round light in a status colour. */
export const light = (tint: string) => ({
  width: 8,
  height: 8,
  borderRadius: 4,
  backgroundColor: tint,
  boxShadow: `0 0 8px ${tint}`,
});

export const styles = StyleSheet.create({
  // On the web, app/+html.tsx sizes h1 to the window.
  h1: { ...display, fontSize: 48, lineHeight: 50, letterSpacing: -1.2 },
  h2: { ...display, fontSize: 28, lineHeight: 34, letterSpacing: -0.4 },
  h3: { ...display, fontSize: 20, lineHeight: 26, letterSpacing: -0.2 },
  lede: { ...sans, color: color.secondary, fontSize: 19, lineHeight: 30, maxWidth: 640 },
  body: { ...sans, color: color.secondary, fontSize: 17, lineHeight: 28 },
  dense: { ...sans, color: color.secondary, fontSize: 15, lineHeight: 23 },
  small: { ...sans, color: color.tertiary, fontSize: 14, lineHeight: 21 },
  data: {
    color: color.tertiary,
    fontFamily: Fonts?.mono,
    fontSize: 13,
    lineHeight: 20,
    letterSpacing: 0.26,
  },
  link: { ...link, fontSize: 17, lineHeight: 28 },
  denseLink: { ...link, fontSize: 15, lineHeight: 23 },
  tag: {
    alignSelf: 'flex-start',
    color: color.secondary,
    fontFamily: Fonts?.mono,
    fontSize: 13,
    lineHeight: 20,
    letterSpacing: 0.26,
    paddingHorizontal: Layout.spacing.sm,
    borderWidth: 1,
    borderColor: color.lineStrong,
    borderRadius: 2,
  },
  section: { gap: Layout.spacing.lg },
  stack: { gap: Layout.spacing.md },
  item: {
    gap: 12,
    paddingVertical: 28,
    borderTopWidth: 1,
    borderTopColor: color.lineStrong,
  },
  button: {
    alignSelf: 'flex-start',
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderWidth: 1,
    borderColor: color.lineStrong,
    borderRadius: 2,
  },
  primaryButton: {
    alignSelf: 'flex-start',
    paddingHorizontal: 24,
    paddingVertical: 14,
    borderWidth: 1,
    borderColor: color.text,
    borderRadius: 2,
    backgroundColor: color.text,
  },
  primaryButtonText: { ...sans, color: color.background, fontSize: 16, lineHeight: 20, fontWeight: '600' },
  buttonText: { ...sans, color: color.text, fontSize: 15, lineHeight: 20, fontWeight: '600' },
});
