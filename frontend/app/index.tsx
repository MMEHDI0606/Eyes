import { Text, View } from 'react-native';

import { Facts } from '@/components/gaps/Facts';
import { GapRow } from '@/components/gaps/GapRow';
import { Page } from '@/components/gaps/Page';
import { Pending } from '@/components/gaps/Pending';
import { styles } from '@/components/gaps/styles';
import { useGaps, type GapList } from '@/lib/api';
import { networkName, utc } from '@/lib/format';

export default function GapsScreen() {
  const open = useGaps(100, 'open_gap');
  const lags = useGaps(50, 'lag');

  return (
    <Page title="Coverage gaps">
      <View style={styles.stack}>
        <Text role="heading" aria-level={1} style={styles.h1}>
          Coverage gaps
        </Text>
        <Text style={styles.body}>
          Topics rising on open social networks while mainstream news has little or no coverage. Open a
          topic to check the evidence.
        </Text>
      </View>
      {open.data && lags.data ? (
        <Lists open={open.data} lags={lags.data} />
      ) : (
        <Pending
          error={open.error ?? lags.error}
          retry={() => {
            open.retry();
            lags.retry();
          }}
        />
      )}
    </Page>
  );
}

function Lists({ open, lags }: { open: GapList; lags: GapList }) {
  return (
    <>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Data collection
        </Text>
        <Facts
          items={open.ingestion.map((i) => [
            networkName(i.network),
            i.last_bucket === null
              ? 'No data yet'
              : `${(Math.floor(i.observed_fraction * 1000) / 10).toFixed(1)}% of the last 24 hours covered. Last data: window starting ${utc(i.last_bucket)}`,
          ])}
        />
        <Text style={styles.small}>
          As of {utc(open.generated_at)}. Counting window: {open.window_seconds / 60} minutes. Spikes
          can be missed while a network is not covered.
        </Text>
      </View>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Open coverage gaps
        </Text>
        {open.gaps.length > 0 ? (
          <View role="list">
            {open.gaps.map((g) => (
              <GapRow key={g.id} gap={g} now={open.generated_at} />
            ))}
          </View>
        ) : (
          <Text style={styles.body}>
            There are no open coverage gaps right now. Nothing can be flagged during the first day of
            data collection, because a topic needs a day of history before a rise can be measured. The
            data collection figures above show whether data is arriving.
          </Text>
        )}
      </View>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Recent lags
        </Text>
        <Text style={styles.body}>Topics that were flagged first and covered by publishers later.</Text>
        {lags.gaps.length > 0 ? (
          <View role="list">
            {lags.gaps.map((g) => (
              <GapRow key={g.id} gap={g} now={lags.generated_at} />
            ))}
          </View>
        ) : (
          <Text style={styles.body}>No lags have been recorded.</Text>
        )}
      </View>
    </>
  );
}
