import { StyleSheet } from 'react-native';

import { Colors, Fonts, Layout, SovereignColors } from '@/constants/theme';

export const color = {
  background: SovereignColors.deepSpace,
  text: SovereignColors.text.primary,
  secondary: SovereignColors.text.secondary,
  tertiary: SovereignColors.text.tertiary,
  link: Colors.dark.neonBlue,
  line: SovereignColors.glassBorder,
};

const font = Fonts?.sans;

export const styles = StyleSheet.create({
  h1: { color: color.text, fontFamily: font, fontSize: 32, lineHeight: 40, fontWeight: '600' },
  h2: { color: color.text, fontFamily: font, fontSize: 22, lineHeight: 28, fontWeight: '600' },
  h3: { color: color.text, fontFamily: font, fontSize: 18, lineHeight: 24, fontWeight: '600' },
  body: { color: color.secondary, fontFamily: font, fontSize: 16, lineHeight: 24 },
  small: { color: color.tertiary, fontFamily: font, fontSize: 14, lineHeight: 20 },
  link: {
    color: color.link,
    fontFamily: font,
    fontSize: 16,
    lineHeight: 24,
    textDecorationLine: 'underline',
  },
  tag: {
    alignSelf: 'flex-start',
    color: color.text,
    fontFamily: font,
    fontSize: 14,
    lineHeight: 20,
    paddingHorizontal: Layout.spacing.sm,
    borderWidth: 1,
    borderColor: color.tertiary,
    borderRadius: 4,
  },
  section: { gap: Layout.spacing.md },
  stack: { gap: Layout.spacing.sm },
  item: {
    gap: Layout.spacing.sm,
    paddingVertical: Layout.spacing.md,
    borderTopWidth: 1,
    borderTopColor: color.line,
  },
  button: {
    alignSelf: 'flex-start',
    paddingHorizontal: Layout.spacing.md,
    paddingVertical: Layout.spacing.sm,
    borderWidth: 1,
    borderColor: color.tertiary,
    borderRadius: 4,
  },
});
