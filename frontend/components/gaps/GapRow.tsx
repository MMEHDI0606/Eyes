import { Link } from 'expo-router';
import { StyleSheet, Text, View } from 'react-native';

import { Layout } from '@/constants/theme';
import type { GapSummary } from '@/lib/api';
import { elapsed, lagText, networkSplit, plainName, stateName } from '@/lib/format';
import { Facts } from './Facts';
import { styles } from './styles';

export function GapRow({ gap, now }: { gap: GapSummary; now: string }) {
  return (
    <View role="listitem" style={styles.item}>
      <View style={local.title}>
        <Link href={{ pathname: '/gap', params: { id: gap.id } }} style={[styles.link, local.topic]}>
          {gap.display}
        </Link>
        <Text style={[styles.tag, { alignSelf: 'center' }]}>{stateName(gap.state)}</Text>
        {gap.topic_class && <Text style={styles.small}>{plainName(gap.topic_class)}</Text>}
      </View>
      {gap.summary && <Text style={styles.body}>{gap.summary}</Text>}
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
  topic: { fontSize: 20, lineHeight: 28, fontWeight: '600', overflowWrap: 'anywhere' } as object,
});
