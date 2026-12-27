import { useIsFocused } from '@react-navigation/native';
import { useEffect, useState } from 'react';

import { Config } from '@/constants/Config';

// Types mirror backend/eyes/api_models.py.

export type GapState = 'open_gap' | 'lag';

export interface GapSummary {
  id: number;
  topic: string;
  display: string;
  lang: string;
  state: GapState;
  flagged_at: string;
  updated_at: string;
  spike_ended_at: string | null;
  robust_z: number;
  authors: number;
  networks: Record<string, number>;
  publishers: number;
  covered_at: string | null;
  lag_hours: number | null;
  topic_class: string | null;
  summary: string | null;
}

export interface IngestionStatus {
  network: string;
  last_bucket: string | null;
  observed_fraction: number;
}

export interface GapList {
  generated_at: string;
  window_seconds: number;
  ingestion: IngestionStatus[];
  gaps: GapSummary[];
}

export interface SeriesPoint {
  bucket: string;
  authors: Record<string, number>;
  observed: string[];
}

export interface Sample {
  url: string;
  network: string;
  author: string;
  lang: string;
  text: string;
  text_en: string | null;
  created_at: string;
  media: string | null;
}

export interface ArticleOut {
  title: string;
  url: string;
  publisher: string;
  seen_at: string;
}

export interface CoverageOut {
  source: string;
  query: string;
  query_url: string;
  checked_at: string;
  publishers: number;
  first_seen: string | null;
  articles: ArticleOut[];
}

export interface GapDetail {
  gap: GapSummary;
  baseline_median: number;
  baseline_mad: number;
  series: SeriesPoint[];
  samples: Sample[];
  coverage: CoverageOut[];
}

export interface Parameter {
  name: string;
  value: number;
  meaning: string;
}

export interface Source {
  name: string;
  role: string;
  url: string;
  note: string;
}

export interface Method {
  parameters: Parameter[];
  sources: Source[];
}

export type NewsState = 'pending' | 'not_covered' | 'covered';

export interface LiveItem {
  topic: string;
  display: string;
  lang: string;
  /** The window `authors` was counted in: the feed's own, or the full one before it. */
  window_started_at: string;
  authors: number;
  networks: Record<string, number>;
  baseline_median: number;
  robust_z: number;
  news: NewsState;
  publishers: number | null;
  checked_at: string | null;
  gap_id: number | null;
  summary: string | null;
  topic_class: string | null;
  posts: Sample[];
}

export interface LiveFeed {
  generated_at: string | null;
  window_started_at: string | null;
  baseline_windows: number;
  baseline_needed: number;
  brief: string | null;
  items: LiveItem[];
}

export interface Headline {
  title: string;
  title_en: string | null;
  url: string;
  publisher: string;
  lang: string;
  published_at: string;
}

export interface Wire {
  fetched_at: string | null;
  feeds_answered: number;
  feeds_total: number;
  headlines: Headline[];
}

export interface WorldEvent {
  id: string;
  source: string;
  kind: string;
  title: string;
  url: string;
  time: string;
  place: string | null;
  lat: number | null;
  lon: number | null;
  severity: string | null;
  /** ISO 3166-1 alpha-2, from sources that report by country. */
  country: string | null;
}

export interface EventSource {
  source: string;
  name: string;
  url: string;
  ok: boolean;
  fetched_at: string | null;
  count: number;
}

export interface Events {
  sources: EventSource[];
  events: WorldEvent[];
}

export const ARCHIVE_CSV_URL = `${Config.API_BASE_URL}/api/archive.csv`;

export interface ApiError {
  url: string;
  /** HTTP status, or null when no usable response arrived. */
  status: number | null;
}

export interface ApiResult<T> {
  data?: T;
  error?: ApiError;
}

async function getJson<T>(path: string): Promise<ApiResult<T>> {
  const url = `${Config.API_BASE_URL}${path}`;
  try {
    const response = await fetch(url);
    if (!response.ok) return { error: { url, status: response.status } };
    return { data: (await response.json()) as T };
  } catch {
    return { error: { url, status: null } };
  }
}

/** Sends a POST. The HTTP status, or null when no usable response arrived. */
export async function post(path: string, body?: object): Promise<number | null> {
  try {
    const response = await fetch(`${Config.API_BASE_URL}${path}`, {
      method: 'POST',
      ...(body && { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
    });
    return response.status;
  } catch {
    return null;
  }
}

export type Loaded<T> = ApiResult<T> & { retry: () => void };

/**
 * Loads a path and returns neither data nor error while loading. A null path loads nothing.
 * With refreshMs it loads again at that interval while the screen is in front: the router keeps
 * earlier screens mounted. A refresh that fails returns its error along with the older data.
 */
function useApi<T>(path: string | null, refreshMs = 0): Loaded<T> {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<ApiResult<T> & { key: string }>();
  const key = `${attempt} ${path}`;
  const active = useIsFocused() || refreshMs === 0;

  useEffect(() => {
    if (path === null || !active) return;
    let current = true;
    const load = async () => {
      const r = await getJson<T>(path);
      if (current) setResult((old) => ({ data: old?.key === key ? old.data : undefined, ...r, key }));
    };
    load();
    const timer = refreshMs > 0 ? setInterval(load, refreshMs) : undefined;
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [path, key, active, refreshMs]);

  const loaded = result?.key === key ? result : undefined;
  return { data: loaded?.data, error: loaded?.error, retry: () => setAttempt((n) => n + 1) };
}

export const useGaps = (limit: number, state?: GapState, refreshMs?: number) =>
  useApi<GapList>(`/api/gaps?${state ? `state=${state}&` : ''}limit=${limit}`, refreshMs);

export const useGap = (id: string | null) =>
  useApi<GapDetail>(id === null ? null : `/api/gaps/${encodeURIComponent(id)}`);

export const useMethod = () => useApi<Method>('/api/method');

export const useLive = (refreshMs: number) => useApi<LiveFeed>('/api/live', refreshMs);

export const useWire = (limit: number, refreshMs: number) =>
  useApi<Wire>(`/api/wire?limit=${limit}`, refreshMs);

export const useEvents = (limit: number, refreshMs: number) =>
  useApi<Events>(`/api/events?limit=${limit}`, refreshMs);
