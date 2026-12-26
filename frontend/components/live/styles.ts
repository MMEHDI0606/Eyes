import { StyleSheet } from 'react-native';

import { color, Layout } from '@/constants/theme';

export const rows = StyleSheet.create({
  row: { paddingVertical: Layout.spacing.sm, borderBottomWidth: 1, borderBottomColor: color.line },
  line: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: Layout.spacing.sm, rowGap: 2 },
});
