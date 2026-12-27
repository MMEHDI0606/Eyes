import { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { Page } from '@/components/gaps/Page';
import { light, styles } from '@/components/gaps/styles';
import { EventsPanel } from '@/components/live/EventsPanel';
import { GapsPanel } from '@/components/live/GapsPanel';
import { RisingPanel } from '@/components/live/RisingPanel';
import { SourcesPanel } from '@/components/live/SourcesPanel';
import { WirePanel } from '@/components/live/WirePanel';
import { color, Fonts } from '@/constants/theme';
import { useEvents, useGaps, useLive, useWire } from '@/lib/api';
import { utc } from '@/lib/format';
import { useHydrated } from '@/lib/hydrated';

const SECOND = 1000;
const MINUTE = 60 * SECOND;

export default function LiveScreen() {
  const live = useLive(30 * SECOND);
  const gaps = useGaps(100, 'open_gap', MINUTE);
  const wire = useWire(100, 5 * MINUTE);
  const events = useEvents(300, 5 * MINUTE);
  const now = useNow(30 * SECOND);
  // The exported HTML would carry the time of the build.
  const hydrated = useHydrated();

  return (
    <Page title="Live">
      <View id="overview" style={local.overview}>
        <View style={local.intro}>
          <View style={local.titleRow}>
            <Text role="heading" aria-level={1} style={styles.h1}>
              Live
            </Text>
            {hydrated && (
              <View style={local.clock}>
                <View style={light(color.ok)} />
                <Text style={styles.data}>{utc(now)}</Text>
              </View>
            )}
          </View>
          <Text style={styles.dense}>
            Topics rising on open social networks now, beside what publishers and public agencies report.
          </Text>
        </View>
        <View style={local.figures}>
          {(
            [
              ['Topics rising', live.data?.items.length, color.text],
              ['Not in the news yet', live.data?.items.filter((i) => i.news === 'not_covered').length, color.problem],
              ['Open coverage gaps', gaps.data?.gaps.length, color.problem],
              ['World events', events.data?.events.length, color.attention],
              ['News feeds answering', wire.data && `${wire.data.feeds_answered}/${wire.data.feeds_total}`, color.ok],
            ] as const
          ).map(([label, figure, tint]) => (
            <View key={label} style={local.figure}>
              <Text style={[local.number, !!figure && { color: tint }]}>{figure ?? '–'}</Text>
              <Text style={styles.small}>{label}</Text>
            </View>
          ))}
        </View>
      </View>
      {/* app/+html.tsx lays these out; with columns the map comes first and the rising topics beside it. */}
      <View id="dashboard">
        <RisingPanel live={live} hourly={gaps.data?.window_seconds === 3600} now={now} />
        <GapsPanel gaps={gaps} now={now} />
        <WirePanel wire={wire} now={now} />
        <EventsPanel events={events} now={now} />
        <SourcesPanel gaps={gaps} wire={wire} events={events} now={now} />
      </View>
    </Page>
  );
}

/** The current time, renewed at an interval so that relative times stay right between refreshes. */
function useNow(everyMs: number): string {
  const [now, setNow] = useState(() => new Date().toISOString());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date().toISOString()), everyMs);
    return () => clearInterval(timer);
  }, [everyMs]);
  return now;
}

const local = StyleSheet.create({
  overview: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-end', columnGap: 40, rowGap: 16 },
  intro: { flexGrow: 1, flexShrink: 1, flexBasis: 320, gap: 4 },
  titleRow: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'baseline', columnGap: 16 },
  figures: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 32, rowGap: 12, maxWidth: '100%' },
  clock: { flexDirection: 'row', alignItems: 'center', columnGap: 8 },
  figure: { minWidth: 96 },
  number: { color: color.text, fontFamily: Fonts?.display, fontSize: 28, lineHeight: 32, fontWeight: '500' },
});
