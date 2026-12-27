import { StyleSheet, Text, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { styles, tinted, wrap } from '@/components/gaps/styles';
import { color } from '@/constants/theme';
import type { Events, GapList, Loaded, Wire } from '@/lib/api';
import { ago, count, ingestionText, networkName } from '@/lib/format';
import { Panel } from './Panel';
import { rows } from './styles';

type State = 'OK' | 'Not OK' | 'No data yet';
interface Row {
  name: string;
  url?: string;
  state: State;
  detail: string;
}
const TINT: Record<State, string> = { OK: color.ok, 'Not OK': color.problem, 'No data yet': color.attention };

interface Props {
  gaps: Loaded<GapList>;
  wire: Loaded<Wire>;
  events: Loaded<Events>;
  now: string;
}

export function SourcesPanel({ gaps, wire, events, now }: Props) {
  const parts = [
    { name: 'Bluesky and Mastodon', load: gaps, list: gaps.data && networkRows(gaps.data) },
    { name: 'Publisher news feeds', load: wire, list: wire.data && [wireRow(wire.data, now)] },
    { name: 'World event sources', load: events, list: events.data && eventRows(events.data, now) },
  ];
  const list = parts.flatMap((p) => p.list ?? []);
  const missing = parts.filter((p) => !p.list);
  return (
    <Panel
      id="sources"
      title="Sources"
      about="Whether each place Eyes reads from is answering."
      count={list.length > 0 ? `${list.filter((r) => r.state === 'OK').length} of ${list.length} OK` : undefined}
      updatedAt={gaps.data?.generated_at}
      now={now}
      error={parts.find((p) => p.load.error)?.load.error}
      retry={() => parts.forEach((p) => p.load.retry())}>
      {list.length === 0 ? undefined : (
        <View>
          <View role="list" aria-label="Data sources">
            {list.map((r) => (
              <View role="listitem" key={r.name} style={rows.row}>
                <View style={rows.line}>
                  {r.url ? (
                    <ExternalLink
                      href={r.url as `https://${string}`}
                      rel="noopener noreferrer"
                      style={[styles.denseLink, wrap]}>
                      {r.name}
                    </ExternalLink>
                  ) : (
                    <Text style={[styles.dense, local.name]}>{r.name}</Text>
                  )}
                  <Text style={[styles.tag, tinted(TINT[r.state]), local.state]}>{r.state}</Text>
                </View>
                <Text style={styles.small}>{r.detail}</Text>
              </View>
            ))}
          </View>
          {missing.map((p) => (
            <Text key={p.name} style={[styles.dense, rows.row]}>
              {p.name}: {p.load.error ? 'the status could not be loaded.' : 'loading the status.'}
            </Text>
          ))}
        </View>
      )}
    </Panel>
  );
}

/** The API reports no ok flag for a network. One counting window of delay is normal, two are not. */
function networkRows({ ingestion, generated_at, window_seconds }: GapList): Row[] {
  return ingestion.map((i) => {
    let state: State = 'No data yet';
    if (i.last_bucket !== null) {
      const age = Date.parse(generated_at) - Date.parse(i.last_bucket);
      state = age < 2 * window_seconds * 1000 ? 'OK' : 'Not OK';
    }
    return { name: networkName(i.network), state, detail: ingestionText(i) };
  });
}

function wireRow({ fetched_at, feeds_answered, feeds_total }: Wire, now: string): Row {
  const name = 'Publisher news feeds';
  if (fetched_at === null) return { name, state: 'No data yet', detail: 'The feeds have not been read yet' };
  return {
    name,
    state: feeds_answered > 0 ? 'OK' : 'Not OK',
    detail: `${feeds_answered} of ${feeds_total} feeds answered. Updated ${ago(fetched_at, now)}`,
  };
}

function eventRows({ sources }: Events, now: string): Row[] {
  return sources.map((s) => {
    const updated = s.fetched_at === null ? 'Never updated' : `Updated ${ago(s.fetched_at, now)}`;
    return {
      name: s.name,
      url: s.url,
      state: !s.ok ? 'Not OK' : s.fetched_at === null ? 'No data yet' : 'OK',
      detail: `${count(s.count, 'event')}. ${updated}${s.ok ? '' : '. The newest update failed'}`,
    };
  });
}

const local = StyleSheet.create({
  name: { color: color.text },
  state: { marginLeft: 'auto', alignSelf: 'center' },
});
