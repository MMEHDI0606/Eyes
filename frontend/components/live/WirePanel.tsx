import { Text, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { styles, wrap } from '@/components/gaps/styles';
import type { Loaded, Wire } from '@/lib/api';
import { ago, count, direction } from '@/lib/format';
import { Panel } from './Panel';
import { rows } from './styles';

export function WirePanel({ wire, now }: { wire: Loaded<Wire>; now: string }) {
  const { data, error, retry } = wire;
  return (
    <Panel
      id="wire"
      title="News wire"
      about="The newest headlines from the news feeds Eyes checks."
      count={
        data &&
        `${count(data.headlines.length, 'headline')}, ${data.feeds_answered} of ${data.feeds_total} feeds`
      }
      updatedAt={data?.fetched_at}
      now={now}
      error={error}
      retry={retry}>
      {data &&
        (data.headlines.length === 0 ? (
          <Text style={styles.dense}>
            {data.fetched_at === null ? 'Starting up.' : 'The feeds returned no headlines.'}
          </Text>
        ) : (
          <View role="list" aria-label="Headlines">
            {data.headlines.map((h) => {
              const language = h.lang.toLowerCase().split('-')[0];
              return (
                <View role="listitem" key={h.url} style={[rows.row, { gap: 4 }]}>
                  <ExternalLink
                    href={h.url as `https://${string}`}
                    rel="noopener noreferrer"
                    {...{ lang: h.lang || undefined, dir: direction(h.lang) }}
                    style={[styles.denseLink, wrap]}>
                    {h.title}
                  </ExternalLink>
                  <Text style={[styles.data, wrap]}>
                    {h.publisher}
                    {language !== '' && language !== 'en' && `, ${language.toUpperCase()}`},{' '}
                    {ago(h.published_at, now)}
                  </Text>
                </View>
              );
            })}
          </View>
        ))}
    </Panel>
  );
}
