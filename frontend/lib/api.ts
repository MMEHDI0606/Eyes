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

export const ARCHIVE_CSV_URL = `${Config.API_BASE_URL}/api/archive.csv`;

export interface ApiError {
  url: string;
  /** HTTP status, or null when no usable response arrived. */
  status: number | null;
}

interface ApiResult<T> {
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

/** Loads a path and returns neither data nor error while loading. A null path loads nothing. */
function useApi<T>(path: string | null): ApiResult<T> & { retry: () => void } {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<ApiResult<T> & { key: string }>();
  const key = `${attempt} ${path}`;

  useEffect(() => {
    if (path === null) return;
    let current = true;
    getJson<T>(path).then((r) => {
      if (current) setResult({ ...r, key });
    });
    return () => {
      current = false;
    };
  }, [path, key]);

  const loaded = result?.key === key ? result : undefined;
  return { data: loaded?.data, error: loaded?.error, retry: () => setAttempt((n) => n + 1) };
}

export const useGaps = (limit: number, state?: GapState) =>
  useApi<GapList>(`/api/gaps?${state ? `state=${state}&` : ''}limit=${limit}`);

export const useGap = (id: string | null) =>
  useApi<GapDetail>(id === null ? null : `/api/gaps/${encodeURIComponent(id)}`);

export const useMethod = () => useApi<Method>('/api/method');
