import { Link } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { Post } from '@/components/gaps/Post';
import { styles, wrap } from '@/components/gaps/styles';
import { color, Layout } from '@/constants/theme';
import type { LiveFeed, LiveItem, Loaded, NewsState } from '@/lib/api';
import { ago, count, networkSplit, plainName, utc } from '@/lib/format';
import { Chips } from './Chips';
import { Panel } from './Panel';
import { rows } from './styles';

const NEWS: Record<NewsState, { label: string; tint: string }> = {
  not_covered: { label: 'Not in the news yet', tint: color.attention },
  pending: { label: 'News check pending', tint: color.secondary },
  covered: { label: 'In the news', tint: color.ok },
};

const FILTERS = [
  ['all', 'All'],
  ['not_covered', 'Not in the news yet'],
  ['public_affairs', 'Public affairs'],
] as const;
type Filter = (typeof FILTERS)[number][0];

const POSTS_SHOWN = 2;

interface Props {
  live: Loaded<LiveFeed>;
  /** Whether counting windows are known to be one hour long. Otherwise they are called windows. */
  hourly: boolean;
  now: string;
}

export function RisingPanel({ live, hourly, now }: Props) {
  const { data, error, retry } = live;
  const [chosen, setChosen] = useState<Filter>('all');
  const items = data?.items ?? [];
  const classified = items.some((i) => i.topic_class);
  const filter = chosen === 'public_affairs' && !classified ? 'all' : chosen;
  const shown = items.filter(
    (i) => filter === 'all' || (filter === 'not_covered' ? i.news === filter : i.topic_class === filter),
  );

  return (
    <Panel
      id="rising"
      title="Rising now"
      count={data && count(items.length, 'topic')}
      updatedAt={data?.generated_at}
      now={now}
      error={error}
      retry={retry}
      tall
      controls={
        items.length > 0 && (
          <Chips
            label="Filter rising topics"
            options={classified ? FILTERS : FILTERS.filter(([key]) => key !== 'public_affairs')}
            value={filter}
            onChange={setChosen}
          />
        )
      }>
      {data && (
        <View style={styles.stack}>
          {data.brief && (
            <View style={local.brief}>
              <Text role="heading" aria-level={3} style={styles.h3}>
                Brief
              </Text>
              <Text style={[styles.dense, wrap]}>{data.brief}</Text>
              <Text style={styles.small}>
                Written by a language model from the posts below. It can be wrong.
              </Text>
            </View>
          )}
          <Status feed={data} unit={hourly ? 'hours' : 'windows'} />
          {items.length > 0 && shown.length === 0 && (
            <Text style={styles.dense}>No rising topic matches this filter.</Text>
          )}
          {shown.length > 0 && (
            <View role="list" aria-label="Rising topics">
              {shown.map((item) => (
                <Item
                  key={item.topic}
                  item={item}
                  filling={item.window_started_at === data.window_started_at}
                  hourly={hourly}
                  now={now}
                />
              ))}
            </View>
          )}
        </View>
      )}
    </Panel>
  );
}

function Status({ feed, unit }: { feed: LiveFeed; unit: string }) {
  let text = 'Nothing is rising right now.';
  if (feed.generated_at === null) text = 'Starting up.';
  else if (feed.baseline_windows < feed.baseline_needed)
    text = `History is being collected before a topic can be called rising: ${feed.baseline_windows} of ${feed.baseline_needed} ${unit} collected.`;
  else if (feed.items.length > 0) {
    if (feed.window_started_at === null) return null;
    text = `Counting window started ${utc(feed.window_started_at)}.`;
  }
  return <Text style={styles.small}>{text}</Text>;
}

interface ItemProps {
  item: LiveItem;
  /** Whether the item was counted in the window that is still filling. */
  filling: boolean;
  hourly: boolean;
  now: string;
}

function Item({ item, filling, hourly, now }: ItemProps) {
  const [all, setAll] = useState(false);
  const { label, tint } = NEWS[item.news];
  const period = filling
    ? `so far ${hourly ? 'this hour' : 'in this window'}`
    : `in the last full ${hourly ? 'hour' : 'window'}`;
  const posts = all ? item.posts : item.posts.slice(0, POSTS_SHOWN);
  return (
    <View role="listitem" style={local.item}>
      <View style={rows.line}>
        <Text role="heading" aria-level={3} style={[styles.h3, wrap]}>
          {item.display}
        </Text>
        <Text style={[styles.tag, { alignSelf: 'center', color: tint, borderColor: tint }]}>{label}</Text>
        {item.publishers !== null && (
          <Text style={styles.dense}>{count(item.publishers, 'publisher')}</Text>
        )}
        {item.topic_class && <Text style={styles.small}>{plainName(item.topic_class)}</Text>}
        {item.gap_id !== null && (
          <Link
            href={{ pathname: '/gap', params: { id: item.gap_id } }}
            aria-label={`Evidence for ${item.display}`}
            style={styles.denseLink}>
            Evidence
          </Link>
        )}
      </View>
      <Text style={styles.dense}>
        {item.authors} people {period} ({networkSplit(item.networks)}). Usual for a full{' '}
        {hourly ? 'hour' : 'window'}: {item.baseline_median}.
      </Text>
      {/* A pending topic can have a check time: that of a check some news sources did not answer. */}
      {item.news !== 'pending' && item.checked_at && (
        <Text style={styles.small}>News checked {ago(item.checked_at, now)}</Text>
      )}
      {item.summary && (
        <View>
          <Text style={[styles.dense, wrap]}>{item.summary}</Text>
          <Text style={styles.small}>Written by a language model. It can be wrong.</Text>
        </View>
      )}
      <View style={local.posts}>
        {posts.map((post) => (
          <View key={post.url} style={local.post}>
            <Post sample={post} time={ago(post.created_at, now)} dense />
          </View>
        ))}
      </View>
      {item.posts.length > POSTS_SHOWN && (
        <Pressable
          role="button"
          aria-expanded={all}
          aria-label={`${all ? 'Show fewer posts' : `Show all ${item.posts.length} posts`} for ${item.display}`}
          onPress={() => setAll(!all)}
          style={[styles.button, { paddingVertical: Layout.spacing.xs }]}>
          <Text style={styles.dense}>{all ? 'Show fewer posts' : `Show all ${item.posts.length} posts`}</Text>
        </Pressable>
      )}
    </View>
  );
}

const local = StyleSheet.create({
  brief: {
    gap: Layout.spacing.xs,
    padding: 12,
    borderLeftWidth: 3,
    borderLeftColor: color.link,
    backgroundColor: color.background,
  },
  item: {
    gap: Layout.spacing.sm,
    paddingVertical: Layout.spacing.md,
    borderTopWidth: 1,
    borderTopColor: color.line,
  },
  posts: { flexDirection: 'row', flexWrap: 'wrap', gap: Layout.spacing.sm },
  post: {
    flexGrow: 1,
    flexShrink: 1,
    flexBasis: 260,
    minWidth: 0,
    padding: 10,
    borderWidth: 1,
    borderColor: color.line,
    borderRadius: 4,
  },
});
