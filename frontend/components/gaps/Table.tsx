import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { color } from '@/constants/theme';
import { styles } from './styles';

export interface Column {
  title: string;
  flex: number;
  numeric?: boolean;
}

interface Props {
  label: string;
  columns: Column[];
  /** Strings are rendered as text; anything else is rendered as given. */
  rows: { key: string; cells: ReactNode[] }[];
  minWidth: number;
}

export function Table({ label, columns, rows, minWidth }: Props) {
  return (
    <ScrollView horizontal contentContainerStyle={local.fill}>
      <View role="table" aria-label={label} style={[local.fill, { minWidth }]}>
        <View role="row" style={local.row}>
          {columns.map((c) => (
            <View role="columnheader" key={c.title} style={[local.cell, { flex: c.flex }]}>
              <Text style={[styles.small, c.numeric && local.numeric]}>{c.title}</Text>
            </View>
          ))}
        </View>
        {rows.map(({ key, cells }) => (
          <View role="row" key={key} style={local.row}>
            {cells.map((cell, i) => (
              <View role="cell" key={columns[i].title} style={[local.cell, { flex: columns[i].flex }]}>
                {typeof cell === 'string' ? (
                  <Text style={[styles.body, local.text, columns[i].numeric && local.numeric]}>{cell}</Text>
                ) : (
                  cell
                )}
              </View>
            ))}
          </View>
        ))}
      </View>
    </ScrollView>
  );
}

const local = StyleSheet.create({
  fill: { flexGrow: 1 },
  row: { flexDirection: 'row', borderBottomWidth: 1, borderBottomColor: color.line },
  cell: { paddingVertical: 8, paddingRight: 16, minWidth: 0 },
  text: { fontSize: 15 },
  numeric: { textAlign: 'right', fontVariant: ['tabular-nums'] },
});
