import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { Pending } from '@/components/gaps/Pending';
import { light, styles } from '@/components/gaps/styles';
import { color, Fonts, Layout } from '@/constants/theme';
import type { ApiError } from '@/lib/api';
import { ago } from '@/lib/format';

interface Props {
  id: string;
  title: string;
  /** One plain sentence on what the panel shows. */
  about: string;
  /** For example "12 events". Absent until there is data. */
  count?: string;
  updatedAt?: string | null;
  now: string;
  error?: ApiError;
  retry: () => void;
  controls?: ReactNode;
  /** The panel's content, or undefined until its data has arrived. */
  children?: ReactNode;
}

/** A box of the dashboard. app/+html.tsx gives each its place and height, and it scrolls inside. */
export function Panel({ id, title, about, count, updatedAt, now, error, retry, controls, children }: Props) {
  return (
    <View id={id} role="region" aria-labelledby={`${id}-title`} style={local.panel}>
      <View style={local.header}>
        <View style={light(error ? color.problem : children ? color.ok : color.attention)} />
        <Text role="heading" aria-level={2} id={`${id}-title`} style={local.title}>
          {title}
        </Text>
        {count && <Text style={styles.tag}>{count}</Text>}
        {updatedAt && (
          <Text style={[styles.data, local.updated]}>
            Updated {ago(updatedAt, now)}
            {children && error ? '. The last refresh failed.' : ''}
          </Text>
        )}
      </View>
      <Text style={[styles.small, local.about]}>{about}</Text>
      {controls}
      <ScrollView contentContainerStyle={local.content}>
        {children ?? <Pending error={error} retry={retry} />}
      </ScrollView>
    </View>
  );
}

const local = StyleSheet.create({
  panel: {
    minWidth: 0,
    backgroundColor: color.raised,
    borderWidth: 1,
    borderColor: color.line,
    borderRadius: 4,
  },
  header: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    columnGap: 12,
    rowGap: 4,
    paddingHorizontal: 16,
    paddingTop: 12,
  },
  title: {
    color: color.text,
    fontFamily: Fonts?.mono,
    fontSize: 13,
    lineHeight: 20,
    fontWeight: '600',
    letterSpacing: 1.3,
    textTransform: 'uppercase',
  },
  about: {
    paddingHorizontal: 16,
    paddingTop: 4,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: color.line,
  },
  updated: { marginLeft: 'auto' },
  content: { paddingHorizontal: 16, paddingVertical: Layout.spacing.sm },
});
