import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { Pending } from '@/components/gaps/Pending';
import { styles } from '@/components/gaps/styles';
import { color, Layout } from '@/constants/theme';
import type { ApiError } from '@/lib/api';
import { ago } from '@/lib/format';

interface Props {
  id: string;
  title: string;
  /** For example "12 events". Absent until there is data. */
  count?: string;
  updatedAt?: string | null;
  now: string;
  error?: ApiError;
  retry: () => void;
  /** Lets the panel grow to its full height instead of scrolling inside. */
  tall?: boolean;
  controls?: ReactNode;
  /** The panel's content, or undefined until its data has arrived. */
  children?: ReactNode;
}

export function Panel({ id, title, count, updatedAt, now, error, retry, tall, controls, children }: Props) {
  return (
    <View id={id} role="region" aria-labelledby={`${id}-title`} style={local.panel}>
      <View style={local.header}>
        <Text role="heading" aria-level={2} id={`${id}-title`} style={styles.h3}>
          {title}
        </Text>
        {count && <Text style={styles.dense}>{count}</Text>}
        {updatedAt && (
          <Text style={[styles.small, local.updated]}>
            Updated {ago(updatedAt, now)}
            {children && error ? '. The last refresh failed.' : ''}
          </Text>
        )}
      </View>
      {controls}
      <ScrollView style={!tall && local.short} contentContainerStyle={local.content}>
        {children ?? <Pending error={error} retry={retry} />}
      </ScrollView>
    </View>
  );
}

const local = StyleSheet.create({
  panel: {
    minWidth: 0,
    backgroundColor: color.panel,
    borderWidth: 1,
    borderColor: color.line,
    borderRadius: 6,
  },
  header: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'baseline',
    columnGap: Layout.spacing.md,
    paddingHorizontal: 12,
    paddingVertical: Layout.spacing.sm,
    borderBottomWidth: 1,
    borderBottomColor: color.line,
  },
  updated: { marginLeft: 'auto' },
  short: { maxHeight: 360 },
  content: { paddingHorizontal: 12, paddingVertical: Layout.spacing.sm },
});
