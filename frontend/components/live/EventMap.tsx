import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Line, Path, Rect } from 'react-native-svg';

import { ExternalLink } from '@/components/external-link';
import { styles, tinted, wrap } from '@/components/gaps/styles';
import { color } from '@/constants/theme';
import type { WorldEvent } from '@/lib/api';
import { ago, count } from '@/lib/format';
import { LAND, LAND_HEIGHT, LAND_TOP, LAND_WIDTH } from './land';

const LAND_FILL = '#2c2c2c';
const HIT_RADIUS = 3;

/** Red for the strongest, then amber, then green; grey when the source gives no measure. */
export function severityTint(e: WorldEvent): string {
  const magnitude = /^M (\d+(\.\d+)?)/.exec(e.severity ?? '');
  const level = magnitude
    ? Number(magnitude[1]) >= 6
      ? 'Red'
      : Number(magnitude[1]) >= 5
        ? 'Orange'
        : 'Green'
    : e.severity;
  if (level?.startsWith('Red')) return color.problem;
  if (level?.startsWith('Orange')) return color.attention;
  return level?.startsWith('Green') ? color.ok : color.secondary;
}

/** Degrees on the map: larger for a stronger earthquake or a higher alert. */
function radius(e: WorldEvent): number {
  const magnitude = /^M (\d+(\.\d+)?)/.exec(e.severity ?? '');
  if (magnitude) return Math.max(0.9, 0.9 + (Number(magnitude[1]) - 4.5) * 0.9);
  return e.severity?.startsWith('Red') ? 2.4 : e.severity?.startsWith('Orange') ? 1.7 : 1.1;
}

/** The events that report a position, on a map of the world. Pressing a mark names it below. */
export function EventMap({ events, now }: { events: WorldEvent[]; now: string }) {
  const [chosenId, setChosenId] = useState<string>();
  const placed = events.flatMap((e) =>
    e.lat !== null && e.lon !== null && e.lat <= LAND_TOP && e.lat >= LAND_TOP - LAND_HEIGHT
      ? { event: e, x: e.lon + 180, y: LAND_TOP - e.lat, r: radius(e), tint: severityTint(e) }
      : [],
  );
  // Larger marks first, so that a small one is never under a large one.
  placed.sort((a, b) => b.r - a.r);
  const chosen = placed.find((p) => p.event.id === chosenId)?.event;

  return (
    <View style={local.map}>
      <View role="img" aria-label={`World map with ${count(placed.length, 'event')} marked`}>
        <Svg viewBox={`0 0 ${LAND_WIDTH} ${LAND_HEIGHT}`} style={local.svg}>
          <Rect width={LAND_WIDTH} height={LAND_HEIGHT} fill={color.background} />
          {[30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map((x) => (
            <Line key={x} x1={x} x2={x} y1={0} y2={LAND_HEIGHT} stroke={color.line} strokeWidth={0.25} />
          ))}
          {[60, 30, 0, -30].map((lat) => (
            <Line
              key={lat}
              x1={0}
              x2={LAND_WIDTH}
              y1={LAND_TOP - lat}
              y2={LAND_TOP - lat}
              stroke={color.line}
              strokeWidth={0.25}
            />
          ))}
          <Path d={LAND} fill={LAND_FILL} stroke={color.lineStrong} strokeWidth={0.2} />
          {placed.map(({ event, x, y, r, tint }) => {
            const solid = event.kind === 'earthquake';
            const on = event.id === chosenId;
            return (
              <Circle
                key={event.id}
                cx={x}
                cy={y}
                r={on ? r + 0.8 : r}
                fill={solid || on ? tint : color.background}
                fillOpacity={solid || on ? 0.9 : 0.5}
                stroke={on ? color.text : tint}
                strokeWidth={on ? 0.6 : 0.4}
              />
            );
          })}
          {placed.map(({ event, x, y }) => (
            <Circle
              key={event.id}
              cx={x}
              cy={y}
              r={HIT_RADIUS}
              fill="transparent"
              onPress={() => setChosenId(event.id)}
              {...{ style: { cursor: 'pointer' } }}
            />
          ))}
        </Svg>
      </View>
      <View style={local.caption}>
        {chosen ? (
          <>
            {chosen.severity && <Text style={[styles.tag, tinted(severityTint(chosen))]}>{chosen.severity}</Text>}
            <ExternalLink
              href={chosen.url as `https://${string}`}
              rel="noopener noreferrer"
              style={[styles.denseLink, wrap, { flexShrink: 1 }]}>
              {chosen.title}
            </ExternalLink>
            <Text style={styles.data}>{ago(chosen.time, now)}</Text>
          </>
        ) : (
          <Text style={styles.small}>
            ● Earthquake &nbsp; ○ Disaster alert &nbsp; <Text style={{ color: color.problem }}>Red</Text> is
            strongest, then <Text style={{ color: color.attention }}>amber</Text>, then{' '}
            <Text style={{ color: color.ok }}>green</Text>. Press a mark to see what it is. Outbreaks and
            internet outages have no position and are in the list.
          </Text>
        )}
      </View>
    </View>
  );
}

const local = StyleSheet.create({
  map: { borderBottomWidth: 1, borderBottomColor: color.line },
  svg: { width: '100%', height: 'auto', aspectRatio: LAND_WIDTH / LAND_HEIGHT },
  caption: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    columnGap: 12,
    rowGap: 4,
    minHeight: 44,
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderTopWidth: 1,
    borderTopColor: color.line,
  },
});
