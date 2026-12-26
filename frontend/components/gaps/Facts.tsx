import { StyleSheet, Text, View } from 'react-native';

import { Layout } from '@/constants/theme';
import { styles } from './styles';

export function Facts({ items }: { items: [label: string, value: string][] }) {
  return (
    <View role="list" style={local.row}>
      {items.map(([label, value]) => (
        <View role="listitem" key={label} style={local.fact}>
          <Text style={styles.small}>{label}</Text>
          <Text style={styles.body}>{value}</Text>
        </View>
      ))}
    </View>
  );
}

const local = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', columnGap: Layout.spacing.lg, rowGap: Layout.spacing.sm },
  fact: { minWidth: 130, maxWidth: '100%' },
});
