import { Text, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { Page } from '@/components/gaps/Page';
import { Pending } from '@/components/gaps/Pending';
import { column, styles } from '@/components/gaps/styles';
import { Table } from '@/components/gaps/Table';
import { useMethod, type Method } from '@/lib/api';
import { plainName } from '@/lib/format';

const LIMITS = [
  'The social sources skew towards English-speaking and technical users.',
  'Most social spikes are not news.',
  'A gap can mean the story is false, local, or simply slow to be reported.',
  'The news baseline can miss coverage that exists.',
  'A hashtag that is not in Latin script is searched in the news by its English name. Where none is found, as with most slogans, it cannot be checked and is not flagged.',
  'The posts shown are unverified.',
  'A topic is left out when a set share of its authors marked their own posts as sensitive; the share is listed under the parameters below. Posts that are not marked can still contain images you would not choose to see.',
  'A topic is also left out when most of its authors attached a picture, and when it was already as busy on two days a week or more ago, as tags used every day or every week are. Either rule can leave out a real story; the numbers are listed under the parameters below.',
  'On the map, reported fighting is counted from news articles, so a war the news writes little about shows few reports or none. The deaths by country are a yearly count that volunteers keep on Wikipedia from the figures of ACLED: it holds 20 countries and can be months old. A failed test of an app is a sign of blocking, not proof of it.',
  'A topic is not shown as rising either when its tag is in use every day, which Eyes reads from the daily counts of the largest Mastodon server. Tags about long-running wars and politics are in use every day too, so a rise inside one of those is only shown once the tag has over twice the accounts of its usual day.',
];

export default function MethodScreen() {
  const { data, error, retry } = useMethod();

  return (
    <Page title="Method">
      <View style={styles.section}>
        <Text role="heading" aria-level={1} style={styles.h1}>
          Method
        </Text>
        <Text style={styles.lede}>
          A topic is flagged as a coverage gap when distinct authors on two or more networks rise far
          above the topic’s own recent normal for two consecutive counting windows, while at most a small
          number of publishers have covered it in the last 24 hours.
        </Text>
        <Text style={[styles.body, column]}>
          A language model reads sample posts of each such topic and labels what they are about. Only a
          topic labelled as public affairs is flagged: politics, government, conflict, protest, rights,
          disasters, health and the economy. With that label a topic is flagged from fewer authors, and
          both numbers are listed under the parameters below. The label can be wrong, so a real story
          can be left out and another topic let in.
        </Text>
        <Text style={[styles.body, column]}>
          The recent normal is the median number of authors per window over the previous 7 days. How far
          a window stands above it is measured against the median absolute deviation (MAD), the typical
          distance of a window from that median. The result is the robust score shown with each topic.
        </Text>
        <Text style={[styles.body, column]}>
          Counts are of distinct authors, not posts or reposts. Version 1 topics are hashtags only.
        </Text>
        <Text style={[styles.body, column]}>
          When enough publishers cover a flagged topic, its state changes from open coverage gap to lag.
          The lag is the time from the flag to the article that took coverage past that number.
        </Text>
      </View>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Live feed
        </Text>
        <Text style={[styles.body, column]}>
          The live feed shows a topic while its counting window is still filling. Its distinct authors so
          far are compared with the topic’s usual full window, so a topic appears here before it can be
          recorded as a coverage gap. A topic on the live feed is rising; it is not yet a coverage gap.
          The feed opens on the topics labelled as public affairs, and All shows every rising topic.
          The news wire and world events panels show what publishers and public agencies are reporting, as
          they report it. They are not used in scoring. Headlines in other languages are translated to
          English by a language model, which can be wrong, and the original headline is shown with each
          translation.
        </Text>
      </View>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Known failure cases
        </Text>
        <View role="list" style={styles.stack}>
          {LIMITS.map((limit) => (
            <View role="listitem" key={limit}>
              <Text style={[styles.body, column]}>• {limit}</Text>
            </View>
          ))}
        </View>
        <Text style={[styles.body, column]}>
          Eyes makes no claim about why coverage is missing, or about whether any post is accurate.
        </Text>
      </View>
      {data ? <Reference method={data} /> : <Pending error={error} retry={retry} />}
    </Page>
  );
}

function Reference({ method }: { method: Method }) {
  return (
    <>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Parameters in use
        </Text>
        {method.parameters.length === 0 ? (
          <Text style={styles.body}>The API lists no parameters.</Text>
        ) : (
          <Table
            label="Parameters in use"
            minWidth={620}
            columns={[
              { title: 'Name', flex: 2 },
              { title: 'Value', flex: 1, numeric: true },
              { title: 'Meaning', flex: 4 },
            ]}
            rows={method.parameters.map((p) => ({
              key: p.name,
              cells: [plainName(p.name), String(p.value), p.meaning],
            }))}
          />
        )}
      </View>
      <View style={styles.stack}>
        <Text role="heading" aria-level={2} style={styles.h2}>
          Sources
        </Text>
        {method.sources.length === 0 ? (
          <Text style={styles.body}>The API lists no sources.</Text>
        ) : (
          <Table
            label="Sources"
            minWidth={620}
            columns={[
              { title: 'Name', flex: 2 },
              { title: 'Used for', flex: 1 },
              { title: 'Note', flex: 4 },
            ]}
            rows={method.sources.map((s) => ({
              key: s.name,
              cells: [
                <ExternalLink
                  key="name"
                  href={s.url as `https://${string}`}
                  rel="noopener noreferrer"
                  style={styles.denseLink}>
                  {s.name}
                </ExternalLink>,
                plainName(s.role),
                s.note,
              ],
            }))}
          />
        )}
      </View>
    </>
  );
}
