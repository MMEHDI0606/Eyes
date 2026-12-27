import { useEffect, useMemo, useRef, useState } from 'react';
import { Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Line, Path, Rect } from 'react-native-svg';

import { ExternalLink } from '@/components/external-link';
import { styles, tinted, wrap } from '@/components/gaps/styles';
import { color } from '@/constants/theme';
import type { WorldEvent } from '@/lib/api';
import { ago, count } from '@/lib/format';
import { COUNTRIES } from './countries';
import { LAND, LAND_HEIGHT, LAND_TOP, LAND_WIDTH } from './land';

const LAND_FILL = '#2c2c2c';
const HIT_RADIUS = 3;
const MAX_ZOOM = 8;
/** Degrees a position may be off a country's outline and still count as in it: the outlines are coarse. */
const NEAR = 1.5;
const SHAPES = COUNTRIES.map((c) => ({
  ...c,
  d: c.rings.map((ring) => `M${ring.join(' ')}Z`).join(''),
}));

const BY_NAME = new Map(COUNTRIES.map((c) => [c.name.toLowerCase(), c.code]));

/**
 * Red for the strongest, then amber, then green; grey when the source gives no measure.
 * Red is kept for fighting: 10,000 deaths in a year is where Wikipedia's list starts to
 * call a war major, and the limit for news reports is ours. Failing tests are amber.
 */
export function severityTint(e: WorldEvent): string {
  const magnitude = /^M (\d+(\.\d+)?)/.exec(e.severity ?? '');
  const reports = /^(\d+) news reports/.exec(e.severity ?? '');
  const deaths = /^([\d,]+) deaths/.exec(e.severity ?? '');
  const level = magnitude
    ? Number(magnitude[1]) >= 6
      ? 'Red'
      : Number(magnitude[1]) >= 5
        ? 'Orange'
        : 'Green'
    : reports
      ? Number(reports[1]) >= 10
        ? 'Red'
        : 'Orange'
      : deaths
        ? Number(deaths[1].replace(/,/g, '')) >= 10000
          ? 'Red'
          : 'Orange'
        : e.severity?.endsWith('% of tests failed')
          ? 'Orange'
          : e.severity;
  if (level?.startsWith('Red')) return color.problem;
  if (level?.startsWith('Orange')) return color.attention;
  return level?.startsWith('Green') ? color.ok : color.secondary;
}

function inside(ring: number[], x: number, y: number): boolean {
  let within = false;
  for (let i = 0, j = ring.length - 2; i < ring.length; j = i, i += 2) {
    const [xi, yi, xj, yj] = [ring[i], ring[i + 1], ring[j], ring[j + 1]];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) within = !within;
  }
  return within;
}

/**
 * The country an event is in: the one its source gives a code for, the one its position
 * falls in or beside, or with no position the one its place is the name of.
 */
export function countryOf(e: WorldEvent): string | undefined {
  if (e.country) return e.country;
  if (e.lat === null || e.lon === null) return BY_NAME.get(e.place?.toLowerCase() ?? '');
  const [x, y] = [e.lon + 180, LAND_TOP - e.lat];
  const within = COUNTRIES.find((c) => c.rings.some((ring) => inside(ring, x, y)));
  if (within) return within.code;
  let nearest: string | undefined;
  let distance = NEAR;
  for (const c of COUNTRIES) {
    for (const ring of c.rings) {
      for (let i = 0; i < ring.length; i += 2) {
        const d = Math.hypot(ring[i] - x, ring[i + 1] - y);
        if (d < distance) [nearest, distance] = [c.code, d];
      }
    }
  }
  return nearest;
}

/** Degrees on the map: larger for a stronger earthquake, a higher alert or more reports. */
function radius(e: WorldEvent): number {
  const magnitude = /^M (\d+(\.\d+)?)/.exec(e.severity ?? '');
  if (magnitude) return Math.max(0.9, 0.9 + (Number(magnitude[1]) - 4.5) * 0.9);
  const tint = severityTint(e);
  return tint === color.problem ? 2.4 : tint === color.attention ? 1.7 : 1.1;
}

/** The part of the map in view: how far it is zoomed in, and its top left corner in degrees. */
function place(zoom: number, x: number, y: number) {
  const [width, height] = [LAND_WIDTH / zoom, LAND_HEIGHT / zoom];
  return {
    zoom,
    x: Math.min(Math.max(x, 0), LAND_WIDTH - width),
    y: Math.min(Math.max(y, 0), LAND_HEIGHT - height),
  };
}

interface Props {
  events: WorldEvent[];
  now: string;
  /** Event id to the code of the country it is in. */
  where: Map<string, string | undefined>;
  country: string | undefined;
  onCountry: (code: string | undefined) => void;
}

/**
 * The events on a map of the world. A country is tinted where there is fighting or apps
 * are blocked. Pressing a country chooses it, pressing a mark names it and chooses its
 * country, and the map can be zoomed and dragged.
 */
export function EventMap({ events, now, where, country, onCountry }: Props) {
  const [chosenId, setChosenId] = useState<string>();
  const [view, setView] = useState(place(1, 0, 0));
  const frame = useRef<View>(null);
  const dragged = useRef(false);

  useEffect(() => {
    const node = frame.current as unknown as HTMLElement | null;
    if (Platform.OS !== 'web' || !node) return;
    let from: { x: number; y: number } | undefined;
    const down = (e: PointerEvent) => {
      from = { x: e.clientX, y: e.clientY };
      dragged.current = false;
    };
    const drag = (e: PointerEvent) => {
      if (!from) return;
      const [dx, dy] = [e.clientX - from.x, e.clientY - from.y];
      // A press that slips a few pixels is still a press.
      if (!dragged.current && Math.hypot(dx, dy) < 4) return;
      dragged.current = true;
      from = { x: e.clientX, y: e.clientY };
      const degrees = LAND_WIDTH / node.clientWidth;
      setView((v) => place(v.zoom, v.x - (dx * degrees) / v.zoom, v.y - (dy * degrees) / v.zoom));
    };
    const up = () => {
      from = undefined;
    };
    node.addEventListener('pointerdown', down);
    window.addEventListener('pointermove', drag);
    window.addEventListener('pointerup', up);
    window.addEventListener('pointercancel', up);
    return () => {
      node.removeEventListener('pointerdown', down);
      window.removeEventListener('pointermove', drag);
      window.removeEventListener('pointerup', up);
      window.removeEventListener('pointercancel', up);
    };
  }, []);

  const placed = events.flatMap((e) =>
    e.lat !== null && e.lon !== null && e.lat <= LAND_TOP && e.lat >= LAND_TOP - LAND_HEIGHT
      ? { event: e, x: e.lon + 180, y: LAND_TOP - e.lat, r: radius(e), tint: severityTint(e) }
      : [],
  );
  // Larger marks first, so that a small one is never under a large one.
  placed.sort((a, b) => b.r - a.r);
  const chosen = placed.find((p) => p.event.id === chosenId)?.event;
  const tints = useMemo(() => {
    const worst = new Map<string, string>();
    for (const e of events) {
      const code = where.get(e.id);
      if (code === undefined || (e.kind !== 'conflict' && e.kind !== 'blocking')) continue;
      const tint = severityTint(e);
      if (tint === color.problem || !worst.has(code)) worst.set(code, tint);
    }
    return worst;
  }, [events, where]);

  const [width, height] = [LAND_WIDTH / view.zoom, LAND_HEIGHT / view.zoom];
  // Marks and lines keep about their size on screen as the map is zoomed in.
  const thin = 1 / Math.sqrt(view.zoom);
  const zoomTo = (zoom: number) =>
    setView((v) =>
      place(
        zoom,
        v.x + (LAND_WIDTH / v.zoom - LAND_WIDTH / zoom) / 2,
        v.y + (LAND_HEIGHT / v.zoom - LAND_HEIGHT / zoom) / 2,
      ),
    );
  const controls = [
    ['Zoom in', '+', view.zoom < MAX_ZOOM, () => zoomTo(view.zoom * 2)],
    ['Zoom out', '−', view.zoom > 1, () => zoomTo(view.zoom / 2)],
    ['Reset map', 'Reset', view.zoom > 1, () => setView(place(1, 0, 0))],
  ] as const;

  return (
    <View style={local.map}>
      <View
        ref={frame}
        role="img"
        aria-label={`World map with ${count(placed.length, 'event')} marked`}
        {...({ style: { touchAction: view.zoom > 1 ? 'none' : 'auto', cursor: view.zoom > 1 ? 'grab' : 'auto' } } as object)}>
        <Svg viewBox={`${view.x} ${view.y} ${width} ${height}`} style={local.svg}>
          <Rect width={LAND_WIDTH} height={LAND_HEIGHT} fill={color.background} />
          {[30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map((x) => (
            <Line key={x} x1={x} x2={x} y1={0} y2={LAND_HEIGHT} stroke={color.line} strokeWidth={0.25 * thin} />
          ))}
          {[60, 30, 0, -30].map((lat) => (
            <Line
              key={lat}
              x1={0}
              x2={LAND_WIDTH}
              y1={LAND_TOP - lat}
              y2={LAND_TOP - lat}
              stroke={color.line}
              strokeWidth={0.25 * thin}
            />
          ))}
          <Path d={LAND} fill={LAND_FILL} stroke={color.lineStrong} strokeWidth={0.2 * thin} />
          {SHAPES.map((c) => {
            const on = c.code === country;
            return (
              <Path
                key={c.code}
                d={c.d}
                fill={tints.get(c.code) ?? 'transparent'}
                fillOpacity={0.4}
                stroke={on ? color.text : color.lineStrong}
                strokeWidth={(on ? 0.7 : 0.15) * thin}
                onPress={() => {
                  if (dragged.current) return;
                  setChosenId(undefined);
                  onCountry(on ? undefined : c.code);
                }}
                {...{ style: { cursor: 'pointer' } }}
              />
            );
          })}
          {placed.map(({ event, x, y, r, tint }) => {
            const solid = event.kind === 'earthquake' || event.kind === 'conflict';
            const on = event.id === chosenId;
            return (
              <Circle
                key={event.id}
                cx={x}
                cy={y}
                r={(on ? r + 0.8 : r) * thin}
                fill={solid || on ? tint : color.background}
                fillOpacity={solid || on ? 0.9 : 0.5}
                stroke={on ? color.text : tint}
                strokeWidth={(on ? 0.6 : 0.4) * thin}
              />
            );
          })}
          {placed.map(({ event, x, y }) => (
            <Circle
              key={event.id}
              cx={x}
              cy={y}
              r={HIT_RADIUS * thin}
              fill="transparent"
              onPress={() => {
                if (dragged.current) return;
                setChosenId(event.id);
                onCountry(where.get(event.id));
              }}
              {...{ style: { cursor: 'pointer' } }}
            />
          ))}
        </Svg>
      </View>
      <View role="group" aria-label="Map controls" style={local.controls}>
        {controls.map(([label, text, enabled, press]) => (
          <Pressable
            key={label}
            role="button"
            aria-label={label}
            onPress={enabled ? press : undefined}
            style={[local.control, !enabled && local.disabled]}>
            <Text style={styles.dense}>{text}</Text>
          </Pressable>
        ))}
      </View>
      <View style={local.caption}>
        {chosen && (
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
        )}
        {country && (
          <>
            <Text style={[styles.dense, { color: color.text }]}>
              {COUNTRIES.find((c) => c.code === country)?.name ?? country}
            </Text>
            <Text style={styles.data}>
              {count(events.filter((e) => where.get(e.id) === country).length, 'event')}, listed below
            </Text>
            <Pressable role="button" onPress={() => onCountry(undefined)}>
              <Text style={styles.denseLink}>Show all countries</Text>
            </Pressable>
          </>
        )}
        {!chosen && !country && (
          <Text style={styles.small}>
            A country is tinted <Text style={{ color: color.problem }}>red</Text> for a war or heavy fighting
            in the news, and <Text style={{ color: color.attention }}>amber</Text> for a smaller one or where
            tests of messaging apps are failing. ● Earthquake or reported fighting &nbsp; ○ Disaster alert.
            Press a country to list its events, or a mark to see what it is.
          </Text>
        )}
      </View>
    </View>
  );
}

const local = StyleSheet.create({
  map: { borderBottomWidth: 1, borderBottomColor: color.line },
  svg: { width: '100%', height: 'auto', aspectRatio: LAND_WIDTH / LAND_HEIGHT },
  controls: { position: 'absolute', top: 8, right: 8, flexDirection: 'row', gap: 4 },
  control: {
    minWidth: 32,
    alignItems: 'center',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: color.lineStrong,
    borderRadius: 2,
    backgroundColor: color.background,
  },
  disabled: { opacity: 0.4 },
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
