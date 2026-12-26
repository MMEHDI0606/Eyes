import { useLocalSearchParams } from 'expo-router';
import { useSyncExternalStore } from 'react';
import { Text, View, type TextStyle } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { Facts } from '@/components/gaps/Facts';
import { Page } from '@/components/gaps/Page';
import { Pending } from '@/components/gaps/Pending';
import { styles } from '@/components/gaps/styles';
import { VolumeChart } from '@/components/gaps/VolumeChart';
import { useGap, type CoverageOut, type GapDetail, type Sample } from '@/lib/api';
import {
  direction,
  lagText,
  networkName,
  networkSplit,
  plainName,
  stateName,
  utc,
} from '@/lib/format';

const COVERAGE_SOURCES: Record<string, string> = { gdelt: 'GDELT', rss: 'Publisher RSS feeds' };
const subscribe = () => () => {};

export default function GapScreen() {
  // The exported HTML has no query string, so the id is only read after hydration.
  const hydrated = useSyncExternalStore(subscribe, () => true, () => false);
  const params = useLocalSearchParams<{ id?: string }>();
  const id = hydrated && params.id ? params.id : null;
  const { data, error, retry } = useGap(id);

  if (data) {
    return (
      <Page title={`${data.gap.display} coverage gap`}>
        <Evidence detail={data} />
      </Page>
    );
  }
  return (
    <Page title="Coverage gap">
      <Text role="heading" aria-level={1} style={styles.h1}>
        Coverage gap
      </Text>
      {(hydrated && id === null) || error?.status === 404 || error?.status === 422 ? (
        <Text role="alert" style={styles.body}>
          {id === null ? 'This address has no gap id.' : `There is no coverage gap with the id ${id}.`} The
          archive lists every one that has been recorded.
        </Text>
      ) : (
        <Pending error={error} retry={retry} />
      )}
    </Page>
  );
}

function Evidence({ detail }: { detail: GapDetail }) {
  const { gap, coverage, samples } = detail;
  const facts: [string, string][] = [
    ['Flagged', utc(gap.flagged_at)],
    ['Spike ended', gap.spike_ended_at === null ? 'Still running' : utc(gap.spike_ended_at)],
    ['Distinct authors', `${gap.authors} (${networkSplit(gap.networks)})`],
    ['Publishers found', String(gap.publishers)],
    ['Robust score', gap.robust_z.toFixed(1)],
    ['Baseline', `median ${detail.baseline_median}, MAD ${detail.baseline_mad}`],
  ];
  if (gap.state === 'lag') facts.push(['Lag', lagText(gap.lag_hours)]);
  if (gap.covered_at !== null) facts.push(['First article', utc(gap.covered_at)]);
  if (gap.lang) facts.push(['Language', gap.lang]);
  if (gap.topic_class) facts.push(['Class', plainName(gap.topic_class)]);
  facts.push(['Last updated', utc(gap.updated_at)]);

  return (
    <>
      <View style={styles.section}>
        <Text role="heading" aria-level={1} style={[styles.h1, wrap, { alignSelf: 'flex-start' }]}>
          {gap.display}
        </Text>
        <Text style={styles.tag}>{stateName(gap.state)}</Text>
        {gap.summary && <Text style={styles.body}>{gap.summary}</Text>}
        <Facts items={facts} />
      </View>
      <View style={styles.section}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Authors over time
        </Text>
        <VolumeChart detail={detail} />
      </View>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Coverage checks
        </Text>
        <Text style={styles.body}>
          Searches of news sources for this topic, newest first. A search can miss coverage that exists.
        </Text>
        {coverage.length === 0 && <Text style={styles.body}>No coverage checks are stored.</Text>}
        {coverage.map((check) => (
          <Check key={`${check.source} ${check.checked_at} ${check.query}`} check={check} />
        ))}
      </View>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Sample posts
        </Text>
        <Text style={styles.body}>
          Posts using this hashtag, newest first. None of them has been checked.
        </Text>
        {samples.length === 0 && <Text style={styles.body}>No sample posts are stored.</Text>}
        {samples.map((sample) => (
          <Post key={sample.url} sample={sample} />
        ))}
      </View>
    </>
  );
}

function Check({ check }: { check: CoverageOut }) {
  const source = COVERAGE_SOURCES[check.source] ?? check.source;
  return (
    <View style={styles.item}>
      <Text role="heading" aria-level={3} style={styles.h3}>
        {source}
      </Text>
      <Facts
        items={[
          ['Query', check.query],
          ['Publishers', String(check.publishers)],
          ['Time checked', utc(check.checked_at)],
          ...(check.first_seen ? [['First article', utc(check.first_seen)] as [string, string]] : []),
        ]}
      />
      {check.query_url !== '' && (
        <ExternalLink
          href={check.query_url as `https://${string}`}
          rel="noopener noreferrer"
          aria-label={`Repeat this search on ${source}, opens in a new tab`}
          style={[styles.link, { alignSelf: 'flex-start' }]}>
          Repeat this search
        </ExternalLink>
      )}
      {check.articles.length === 0 ? (
        <Text style={styles.body}>No articles found.</Text>
      ) : (
        <View role="list" aria-label="Articles found" style={styles.stack}>
          {check.articles.map((article) => (
            <View role="listitem" key={article.url}>
              <ExternalLink
                href={article.url as `https://${string}`}
                rel="noopener noreferrer"
                style={[styles.link, wrap]}>
                {article.title || article.url}
              </ExternalLink>
              <Text style={styles.small}>
                {article.publisher}, {utc(article.seen_at)}
              </Text>
            </View>
          ))}
        </View>
      )}
    </View>
  );
}

function Post({ sample }: { sample: Sample }) {
  return (
    <View role="article" style={styles.item}>
      <Text style={styles.tag}>Unverified post</Text>
      <Text style={[styles.small, wrap]}>
        {networkName(sample.network)}, {sample.author}, {utc(sample.created_at)}
      </Text>
      <Text
        {...{ lang: sample.lang || undefined, dir: direction(sample.lang) }}
        style={[styles.body, wrap]}>
        {sample.text}
      </Text>
      {sample.text_en && (
        <View>
          <Text style={styles.small}>English translation</Text>
          <Text style={[styles.body, wrap]}>{sample.text_en}</Text>
        </View>
      )}
      <ExternalLink
        href={sample.url as `https://${string}`}
        rel="noopener noreferrer"
        aria-label={`Original post by ${sample.author}, opens in a new tab`}
        style={[styles.link, { alignSelf: 'flex-start' }]}>
        Original post
      </ExternalLink>
    </View>
  );
}

const wrap = { overflowWrap: 'anywhere' } as TextStyle;
