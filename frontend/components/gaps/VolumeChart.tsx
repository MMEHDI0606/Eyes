import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import Svg, { G, Line, Path, Rect, Text as SvgText } from 'react-native-svg';

import { color, Fonts, Layout } from '@/constants/theme';
import type { GapDetail, SeriesPoint } from '@/lib/api';
import { networkName, utc, utcShort } from '@/lib/format';
import { Plate } from './Plate';
import { styles } from './styles';
import { Table } from './Table';

const NETWORK_COLORS: Record<string, string> = { bluesky: color.paperText, mastodon: '#6e6e6e' };
const OTHER_NETWORK = '#444444';
const MISSING = 'rgba(0, 0, 0, 0.1)';

const PLOT = { left: 44, right: 8, top: 28, height: 220 };
const LANE = 8;
const AXIS_HEIGHT = 44;

const fill = (network: string) => NETWORK_COLORS[network] ?? OTHER_NETWORK;

/** A gap is flagged after its window closes, so the flagged window is the one before flagged_at. */
function flaggedIndex(series: SeriesPoint[], flaggedAt: string): number {
  return series.findLastIndex((p) => Date.parse(p.bucket) <= Date.parse(flaggedAt)) - 1;
}

function tickStep(max: number): number {
  const rough = max / 4;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].find((m) => m * power >= rough)! * power;
  return Math.max(1, step);
}

function bar(x: number, y: number, width: number, height: number, rounded: boolean): string {
  const r = rounded ? Math.min(4, width / 3, height) : 0;
  return `M${x},${y + height}V${y + r}Q${x},${y} ${x + r},${y}H${x + width - r}Q${x + width},${y} ${x + width},${y + r}V${y + height}Z`;
}

function describe(point: SeriesPoint, networks: string[]): string {
  return networks
    .map((n) => {
      const count = point.authors[n];
      if (point.observed.includes(n)) return `${networkName(n)} ${count ?? 0}`;
      return `${networkName(n)} not observed${count ? ` (partial count ${count})` : ''}`;
    })
    .join(', ');
}

export function VolumeChart({ detail }: { detail: GapDetail }) {
  const { series, baseline_median: median, gap } = detail;
  const [width, setWidth] = useState(0);
  const [pointed, setPointed] = useState<number | null>(null);
  const [showTable, setShowTable] = useState(false);

  if (series.length === 0) {
    return <Text style={styles.body}>No counts are stored for this topic.</Text>;
  }

  const networks = [
    ...new Set([...Object.keys(gap.networks), ...series.flatMap((p) => Object.keys(p.authors))]),
  ].sort();
  const missingNetworks = networks.filter((n) => series.some((p) => !p.observed.includes(n)));
  const flagged = flaggedIndex(series, gap.flagged_at);
  const totals = series.map((p) => networks.reduce((sum, n) => sum + (p.authors[n] ?? 0), 0));

  const highest = Math.max(1, median, ...totals);
  const step = tickStep(highest);
  const top = Math.ceil(highest / step) * step;
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);

  const plotWidth = Math.max(0, width - PLOT.left - PLOT.right);
  const slot = plotWidth / series.length;
  const barWidth = Math.min(24, slot * 0.75);
  const plotBottom = PLOT.top + PLOT.height;
  const lanesBottom = plotBottom + missingNetworks.length * LANE;
  const height = lanesBottom + AXIS_HEIGHT;
  const x = (i: number) => PLOT.left + i * slot;
  const y = (value: number) => plotBottom - (value / top) * PLOT.height;
  const labelEvery = Math.max(1, Math.ceil(90 / slot));

  const shown = series[pointed ?? (flagged >= 0 ? flagged : series.length - 1)];
  const shownNote = pointed === null && flagged >= 0 ? ' (flagged window)' : '';

  return (
    <View style={styles.section}>
      <Plate>
        <View style={local.legend}>
          {networks.map((n) => (
            <View key={n} style={local.legendItem}>
              <View style={[local.swatch, { backgroundColor: fill(n) }]} />
              <Text style={[styles.small, local.note]}>{networkName(n)}</Text>
            </View>
          ))}
          <View style={local.legendItem}>
            <View style={local.dash} />
            <Text style={[styles.small, local.note]}>Baseline median: {median} authors</Text>
          </View>
          {missingNetworks.length > 0 && (
            <View style={local.legendItem}>
              <View style={[local.swatch, { backgroundColor: MISSING }]} />
              <Text style={[styles.small, local.note]}>Data missing</Text>
            </View>
          )}
        </View>
        <Text style={[styles.dense, { color: color.paperText }]}>
          {utc(shown.bucket)}
          {shownNote}: {describe(shown, networks)}
        </Text>

        <View onLayout={(e) => setWidth(e.nativeEvent.layout.width)} style={{ height }}>
          {width > 0 && (
            <>
              <View
                role="img"
                aria-label={`Distinct authors per window from ${utc(series[0].bucket)} to ${utc(series[series.length - 1].bucket)}. Highest window: ${Math.max(...totals)} authors. Baseline median: ${median}. The same numbers are available as a table below.`}>
                <Svg width={width} height={height}>
                  {series.map((p, i) => {
                    const missing = networks.some((n) => !p.observed.includes(n));
                    return (
                      missing && (
                        <Rect key={p.bucket} x={x(i)} y={PLOT.top} width={slot} height={PLOT.height} fill={MISSING} />
                      )
                    );
                  })}
                  {ticks.map((t) => (
                    <G key={t}>
                      <Line x1={PLOT.left} x2={width - PLOT.right} y1={y(t)} y2={y(t)} stroke={color.paperLine} strokeWidth={1} />
                      <SvgText
                        x={PLOT.left - 8}
                        y={y(t) + 4}
                        textAnchor="end"
                        fontSize={12}
                        fontFamily={Fonts?.mono}
                        fill={color.paperTertiary}>
                        {t}
                      </SvgText>
                    </G>
                  ))}
                  {flagged >= 0 && (
                    <>
                      <Line
                        x1={x(flagged) + slot / 2}
                        x2={x(flagged) + slot / 2}
                        y1={PLOT.top - 6}
                        y2={plotBottom}
                        stroke={color.paperText}
                        strokeWidth={1}
                      />
                      <SvgText
                        x={x(flagged) + slot / 2}
                        y={PLOT.top - 12}
                        textAnchor={flagged < series.length / 2 ? 'start' : 'end'}
                        fontSize={12}
                        fontFamily={Fonts?.mono}
                        fill={color.paperText}>
                        Flagged window
                      </SvgText>
                    </>
                  )}
                  {series.map((p, i) => {
                    const present = networks.filter((n) => p.authors[n] > 0);
                    let base = 0;
                    return present.map((n, layer) => {
                      const from = y(base);
                      base += p.authors[n];
                      const to = y(base);
                      const spacer = layer > 0 && from - to > 3 ? 2 : 0;
                      return (
                        <Path
                          key={`${p.bucket} ${n}`}
                          d={bar(x(i) + (slot - barWidth) / 2, to, barWidth, from - to - spacer, layer === present.length - 1)}
                          fill={fill(n)}
                        />
                      );
                    });
                  })}
                  <Line
                    x1={PLOT.left}
                    x2={width - PLOT.right}
                    y1={y(median)}
                    y2={y(median)}
                    stroke={color.paperText}
                    strokeWidth={1.5}
                    strokeDasharray="6 4"
                  />
                  {missingNetworks.map((n, lane) =>
                    series.map(
                      (p, i) =>
                        !p.observed.includes(n) && (
                          <Rect
                            key={`${p.bucket} ${n}`}
                            x={x(i)}
                            y={plotBottom + lane * LANE + 3}
                            width={slot}
                            height={LANE - 4}
                            fill={fill(n)}
                          />
                        ),
                    ),
                  )}
                  {series.map(
                    (p, i) =>
                      i % labelEvery === 0 &&
                      x(i) + 80 <= width && (
                        <SvgText
                          key={p.bucket}
                          x={x(i)}
                          y={lanesBottom + 18}
                          fontSize={12}
                          fontFamily={Fonts?.mono}
                          fill={color.paperTertiary}>
                          {utcShort(p.bucket)}
                        </SvgText>
                      ),
                  )}
                  <SvgText
                    x={PLOT.left}
                    y={lanesBottom + 38}
                    fontSize={12}
                    fontFamily={Fonts?.mono}
                    fill={color.paperTertiary}>
                    Start of window (UTC)
                  </SvgText>
                </Svg>
              </View>
              <View
                aria-hidden
                style={[local.targets, { left: PLOT.left, right: PLOT.right }]}
                onPointerLeave={() => setPointed(null)}>
                {series.map((p, i) => (
                  <View
                    key={p.bucket}
                    style={[local.target, pointed === i && local.targetActive]}
                    onPointerEnter={() => setPointed(i)}
                  />
                ))}
              </View>
            </>
          )}
        </View>

        <Text style={[styles.small, local.note]}>
          Height is distinct authors per window, all networks stacked. Counts in a window that is still
          open are partial.
          {missingNetworks.length > 0 &&
            ' Grey bands mark windows where at least one network was not observed, which is not the same as zero; the strip under the bars shows which network, in its shade.'}
          {flagged < 0 && ' The flagged window is outside the range shown.'}
        </Text>
      </Plate>
      <Pressable
        role="button"
        aria-expanded={showTable}
        onPress={() => setShowTable(!showTable)}
        style={styles.button}>
        <Text style={styles.buttonText}>{showTable ? 'Hide table' : 'Show the numbers as a table'}</Text>
      </Pressable>
      {showTable && (
        <Table
          label="Distinct authors per window"
          minWidth={320}
          columns={[
            { title: 'Window start (UTC)', flex: 2 },
            ...networks.map((n) => ({ title: networkName(n), flex: 1, numeric: true })),
          ]}
          rows={series.map((p) => ({
            key: p.bucket,
            cells: [
              utcShort(p.bucket),
              ...networks.map((n) => (p.observed.includes(n) ? String(p.authors[n] ?? 0) : 'not observed')),
            ],
          }))}
        />
      )}
    </View>
  );
}

const local = StyleSheet.create({
  note: { color: color.paperTertiary },
  legend: { flexDirection: 'row', flexWrap: 'wrap', columnGap: Layout.spacing.md, rowGap: 4 },
  legendItem: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  swatch: { width: 12, height: 12, borderRadius: 2 },
  dash: { width: 16, borderTopWidth: 2, borderStyle: 'dashed', borderColor: color.paperText },
  targets: { position: 'absolute', top: 0, bottom: 0, flexDirection: 'row' },
  target: { flex: 1 },
  targetActive: { backgroundColor: 'rgba(0, 0, 0, 0.1)' },
});
