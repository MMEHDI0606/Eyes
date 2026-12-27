import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';

import { color } from '@/constants/theme';

/** A sheet of light paper with a hairline frame, as the portfolio sets its figures on. */
export function Plate({ children }: { children: ReactNode }) {
  return (
    <View style={local.paper}>
      <View style={local.frame}>{children}</View>
    </View>
  );
}

const local = StyleSheet.create({
  paper: { padding: 8, borderRadius: 4, backgroundColor: color.paper },
  frame: { gap: 12, padding: 16, borderWidth: 1, borderColor: color.paperLine, borderRadius: 2 },
});
