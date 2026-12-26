import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';

import { Page } from '@/components/gaps/Page';
import { styles } from '@/components/gaps/styles';
import { EventsPanel } from '@/components/live/EventsPanel';
import { GapsPanel } from '@/components/live/GapsPanel';
import { RisingPanel } from '@/components/live/RisingPanel';
import { SourcesPanel } from '@/components/live/SourcesPanel';
import { WirePanel } from '@/components/live/WirePanel';
import { useEvents, useGaps, useLive, useWire } from '@/lib/api';

const SECOND = 1000;
const MINUTE = 60 * SECOND;

export default function LiveScreen() {
  const live = useLive(30 * SECOND);
  const gaps = useGaps(100, 'open_gap', MINUTE);
  const wire = useWire(100, 5 * MINUTE);
  const events = useEvents(300, 5 * MINUTE);
  const now = useNow(30 * SECOND);

  return (
    <Page title="Live" wide>
      <View style={styles.stack}>
        <Text role="heading" aria-level={1} style={styles.h2}>
          Live
        </Text>
        <Text style={styles.dense}>
          Topics rising on open social networks now, beside what publishers and public agencies report.
        </Text>
        <View id="dashboard">
          <RisingPanel live={live} hourly={gaps.data?.window_seconds === 3600} now={now} />
          <GapsPanel gaps={gaps} now={now} />
          <WirePanel wire={wire} now={now} />
          <EventsPanel events={events} now={now} />
          <SourcesPanel gaps={gaps} wire={wire} events={events} now={now} />
        </View>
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
