import type { IngestionStatus } from '@/lib/api';

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const NETWORK_NAMES: Record<string, string> = { bluesky: 'Bluesky', mastodon: 'Mastodon' };
const RTL_LANGS = ['ar', 'fa', 'ur', 'he', 'iw', 'ps', 'ckb', 'sd', 'ug', 'yi', 'dv'];

/** "26 Dec 14:00", in UTC. */
export function utcShort(iso: string): string {
  const d = new Date(iso);
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.toISOString().slice(11, 16)}`;
}

/** "26 Dec 2026, 14:00 UTC" */
export function utc(iso: string): string {
  const d = new Date(iso);
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}, ${d.toISOString().slice(11, 16)} UTC`;
}

export function elapsed(fromIso: string, toIso: string): string {
  const minutes = Math.max(0, Math.round((Date.parse(toIso) - Date.parse(fromIso)) / 60000));
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return `${hours} h ${minutes % 60} min`;
  return `${Math.floor(hours / 24)} days`;
}

/** "just now", "5 min ago" */
export function ago(iso: string, now: string): string {
  const text = elapsed(iso, now);
  return text === '0 min' ? 'just now' : `${text} ago`;
}

/** "1 author", "2 authors" */
export function count(n: number, noun: string): string {
  return `${n} ${noun}${n === 1 ? '' : 's'}`;
}

export function networkName(network: string): string {
  return NETWORK_NAMES[network] ?? network;
}

/** "Bluesky 41, Mastodon 6" */
export function networkSplit(networks: Record<string, number>): string {
  return Object.entries(networks)
    .map(([network, authors]) => `${networkName(network)} ${authors}`)
    .join(', ');
}

/** "public_affairs" -> "Public affairs" */
export function plainName(value: string): string {
  const words = value.replace(/_/g, ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** What ingestion of one network has covered, as shown for each network. */
export function ingestionText({ last_bucket, observed_fraction }: IngestionStatus): string {
  return last_bucket === null
    ? 'No data yet'
    : `${(Math.floor(observed_fraction * 1000) / 10).toFixed(1)}% of the last 24 hours covered. Last data: window starting ${utc(last_bucket)}`;
}

export function stateName(state: string): string {
  return state === 'lag' ? 'Lag' : 'Open coverage gap';
}

export function lagText(lagHours: number | null): string {
  return lagHours === null ? 'Not recorded' : `${lagHours.toFixed(1)} h`;
}

export function direction(lang: string): 'rtl' | 'ltr' | 'auto' {
  const primary = lang.toLowerCase().split('-')[0];
  if (RTL_LANGS.includes(primary)) return 'rtl';
  return primary === '' || primary === 'und' ? 'auto' : 'ltr';
}
