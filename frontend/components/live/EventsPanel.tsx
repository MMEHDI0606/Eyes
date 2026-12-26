import { useState } from 'react';
import { Text, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { styles, wrap } from '@/components/gaps/styles';
import type { Events, Loaded } from '@/lib/api';
import { ago, count } from '@/lib/format';
import { Chips } from './Chips';
import { Panel } from './Panel';
import { rows } from './styles';

const KINDS = [
  ['all', 'All'],
  ['earthquake', 'Earthquakes'],
  ['disaster', 'Disasters'],
  ['outbreak', 'Outbreaks'],
  ['internet_outage', 'Internet outages'],
] as const;

export function EventsPanel({ events, now }: { events: Loaded<Events>; now: string }) {
  const { data, error, retry } = events;
  const [kind, setKind] = useState<(typeof KINDS)[number][0]>('all');
  const shown = data?.events.filter((e) => kind === 'all' || e.kind === kind) ?? [];
  const fetched = data?.sources.flatMap((s) => s.fetched_at ?? []).sort().at(-1);
  return (
    <Panel
      id="events"
      title="World events"
      count={data && count(data.events.length, 'event')}
      updatedAt={fetched}
      now={now}
      error={error}
      retry={retry}
      controls={data && <Chips label="Filter events by kind" options={KINDS} value={kind} onChange={setKind} />}>
      {data &&
        (shown.length === 0 ? (
          <Text style={styles.dense}>
            {fetched === undefined
              ? 'No data yet.'
              : kind === 'all'
                ? 'The sources list no events.'
                : 'The sources list no events of this kind.'}
          </Text>
        ) : (
          <View role="list" aria-label="Events">
            {shown.map((e) => (
              <View role="listitem" key={e.id} style={[rows.row, { gap: 2 }]}>
                <View style={rows.line}>
                  {e.severity && <Text style={styles.tag}>{e.severity}</Text>}
                  <ExternalLink
                    href={e.url as `https://${string}`}
                    rel="noopener noreferrer"
                    style={[styles.denseLink, wrap, { flexShrink: 1 }]}>
                    {e.title}
                  </ExternalLink>
                </View>
                <Text style={[styles.small, wrap]}>
                  {e.place && `${e.place}, `}
                  {ago(e.time, now)}
                </Text>
              </View>
            ))}
          </View>
        ))}
    </Panel>
  );
}
