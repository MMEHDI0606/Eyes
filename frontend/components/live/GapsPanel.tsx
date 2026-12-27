import { Link } from 'expo-router';
import { Text, View } from 'react-native';

import { styles, wrap } from '@/components/gaps/styles';
import type { GapList, Loaded } from '@/lib/api';
import { ago, count, networkSplit } from '@/lib/format';
import { Panel } from './Panel';
import { rows } from './styles';

export function GapsPanel({ gaps, now }: { gaps: Loaded<GapList>; now: string }) {
  const { data, error, retry } = gaps;
  return (
    <Panel
      id="gaps"
      title="Coverage gaps"
      about="Rising topics that few or no news outlets have covered so far."
      count={data && `${data.gaps.length} open`}
      updatedAt={data?.generated_at}
      now={now}
      error={error}
      retry={retry}>
      {data && (
        <View style={styles.stack}>
          {data.gaps.length === 0 ? (
            <Text style={styles.dense}>There are no open coverage gaps right now.</Text>
          ) : (
            <View role="list" aria-label="Open coverage gaps">
              {data.gaps.map((gap) => (
                <View role="listitem" key={gap.id} style={rows.row}>
                  <Link
                    href={{ pathname: '/gap', params: { id: gap.id } }}
                    style={[styles.denseLink, wrap, { fontWeight: '600', alignSelf: 'flex-start' }]}>
                    {gap.display}
                  </Link>
                  <Text style={styles.dense}>
                    {count(gap.authors, 'author')} ({networkSplit(gap.networks)}), {count(gap.publishers, 'publisher')}
                  </Text>
                  <Text style={styles.data}>Flagged {ago(gap.flagged_at, data.generated_at)}</Text>
                </View>
              ))}
            </View>
          )}
          <Link href="/gaps" style={[styles.denseLink, { alignSelf: 'flex-start' }]}>
            All coverage gaps and lags
          </Link>
        </View>
      )}
    </Panel>
  );
}
