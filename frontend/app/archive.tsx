import { Link } from 'expo-router';
import { Text, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { Page } from '@/components/gaps/Page';
import { Pending } from '@/components/gaps/Pending';
import { styles } from '@/components/gaps/styles';
import { Table } from '@/components/gaps/Table';
import { ARCHIVE_CSV_URL, useGaps, type GapSummary } from '@/lib/api';
import { lagText, networkSplit, plainName, stateName, utc } from '@/lib/format';

const LIMIT = 1000;

export default function ArchiveScreen() {
  const { data, error, retry } = useGaps(LIMIT);

  return (
    <Page title="Archive">
      <View style={styles.stack}>
        <Text role="heading" aria-level={1} style={styles.h1}>
          Archive
        </Text>
        <Text style={styles.lede}>
          Every topic that has been flagged, newest first, whether or not coverage followed.
        </Text>
        <ExternalLink
          href={ARCHIVE_CSV_URL as `https://${string}`}
          style={[styles.link, { alignSelf: 'flex-start' }]}>
          Download the archive as CSV
        </ExternalLink>
      </View>
      {data ? <Gaps gaps={data.gaps} /> : <Pending error={error} retry={retry} />}
    </Page>
  );
}

function Gaps({ gaps }: { gaps: GapSummary[] }) {
  if (gaps.length === 0) {
    return <Text style={styles.body}>Nothing has been flagged yet, so the archive is empty.</Text>;
  }
  const newestFirst = [...gaps].sort((a, b) => Date.parse(b.flagged_at) - Date.parse(a.flagged_at));
  return (
    <View style={styles.stack}>
      {gaps.length === LIMIT && (
        <Text style={styles.body}>This table shows the newest {LIMIT}. The CSV file has all of them.</Text>
      )}
      <Table
        label="All flagged topics"
        minWidth={1040}
        columns={[
          { title: 'Topic', flex: 3 },
          { title: 'State', flex: 2 },
          { title: 'Flagged (UTC)', flex: 2 },
          { title: 'Authors', flex: 1, numeric: true },
          { title: 'By network', flex: 3 },
          { title: 'Publishers', flex: 1.2, numeric: true },
          { title: 'Score', flex: 1, numeric: true },
          { title: 'Lag', flex: 1.2, numeric: true },
          { title: 'Class', flex: 1.8 },
        ]}
        rows={newestFirst.map((g) => ({
          key: String(g.id),
          cells: [
            <Link key="topic" href={{ pathname: '/gap', params: { id: g.id } }} style={[styles.denseLink, { alignSelf: 'flex-start' }]}>
              {g.display}
            </Link>,
            stateName(g.state),
            utc(g.flagged_at).replace(' UTC', ''),
            String(g.authors),
            networkSplit(g.networks),
            String(g.publishers),
            g.robust_z.toFixed(1),
            g.state === 'lag' ? lagText(g.lag_hours) : '–',
            g.topic_class ? plainName(g.topic_class) : '–',
          ],
        }))}
      />
    </View>
  );
}
