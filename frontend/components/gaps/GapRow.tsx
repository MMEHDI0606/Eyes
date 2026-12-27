import { Link } from 'expo-router';
import { StyleSheet, Text, View } from 'react-native';

import { color, Layout } from '@/constants/theme';
import type { GapSummary } from '@/lib/api';
import { elapsed, lagText, networkSplit, plainName, stateName } from '@/lib/format';
import { Facts } from './Facts';
import { column, styles, tinted } from './styles';

export function GapRow({ gap, now }: { gap: GapSummary; now: string }) {
  return (
    <View role="listitem" style={styles.item}>
      <View style={local.title}>
        <Link href={{ pathname: '/gap', params: { id: gap.id } }} style={[styles.h3, local.topic]}>
          {gap.display}
        </Link>
        <Text style={[styles.tag, tinted(gap.state === 'open_gap' ? color.problem : color.ok), { alignSelf: 'center' }]}>
          {stateName(gap.state)}
        </Text>
        {gap.topic_class && <Text style={styles.data}>{plainName(gap.topic_class)}</Text>}
      </View>
      {gap.summary && <Text style={[styles.body, column]}>{gap.summary}</Text>}
      <Facts
        items={[
          ['Flagged', `${elapsed(gap.flagged_at, now)} ago`],
          ['Distinct authors', `${gap.authors} (${networkSplit(gap.networks)})`],
          ['Publishers found', String(gap.publishers)],
          ['Robust score', gap.robust_z.toFixed(1)],
          ...(gap.state === 'lag' ? [['Lag', lagText(gap.lag_hours)] as [string, string]] : []),
        ]}
      />
    </View>
  );
}

const local = StyleSheet.create({
  title: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    columnGap: Layout.spacing.md,
    rowGap: Layout.spacing.xs,
  },
  topic: {
    fontSize: 24,
    lineHeight: 30,
    textDecorationLine: 'underline',
    textDecorationColor: color.tertiary,
    overflowWrap: 'anywhere',
  } as object,
});
