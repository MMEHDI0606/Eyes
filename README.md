# Eyes

Eyes lists coverage gaps: topics that many distinct people are posting about on open
social networks while mainstream news has little or no coverage yet. Each gap comes
with the numbers and links needed to check it.

Eyes makes no claim about why coverage is missing, and no claim that any post is true.
A gap can mean a story is false, local, or simply slow to be picked up.

## How a topic gets flagged

1. Every post on Bluesky and a sample of Mastodon is read, and distinct authors are
   counted per hashtag, per network, per hour. Reposts are not counted.
2. A topic spikes when, for two hours in a row, it has at least 30 distinct authors,
   appears on both networks, and sits far above its own normal: a robust score of 3.5 or
   more against the median and median absolute deviation of its previous 7 days.
3. A spiking topic is searched in two news baselines: the GDELT DOC 2.0 index and about
   130 publisher RSS feeds. If more than 2 distinct publishers covered it in the last 24
   hours it is dropped. If a baseline cannot be reached, nothing is flagged.
4. What remains is stored as an open gap and re-checked every 30 minutes for 48 hours.
   When coverage arrives the gap becomes a lag, with the delay in hours.

No topic, hashtag, country or viewpoint is hard-coded. Every threshold is in
`backend/eyes/config.py` and served at `/api/method`.

## Run it

Backend (Python 3.11):

```
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt pytest   # bin/ instead of Scripts/ outside Windows
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m uvicorn eyes.app:app --port 8000
```

Frontend (Node 20 or later):

```
cd frontend
npm ci
npx expo start --web                      # development
EXPO_PUBLIC_API_URL=https://your-api npx expo export --platform web --clear   # static site in dist/; --clear because the address is cached
npm run test:e2e                          # Playwright in installed Chrome, against a seeded API
```

The first gaps can appear only after 24 hours of collected data, because a topic needs a
baseline before it can be scored.

## Configuration

| Variable | Purpose |
|---|---|
| `EYES_DB_PATH` | SQLite file. Keep it on persistent storage: it holds the baseline. |
| `EYES_*` | Any threshold in `backend/eyes/config.py`, for example `EYES_SPIKE_Z`. |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | Optional. Enables Workers AI to filter out sport, entertainment and promotion, translate sample posts and write a one-line summary. Without them every spiking topic that lacks coverage is flagged. |
| `EXPO_PUBLIC_API_URL` | API address baked into the web build. |

## API

- `GET /api/gaps?state=open_gap|lag` lists gaps and shows how much of the last 24 hours ingestion covered.
- `GET /api/gaps/{id}` returns the evidence: hourly author counts, baseline, sample posts and every coverage check.
- `GET /api/archive.csv` exports every gap.
- `GET /api/method` returns the thresholds and sources in use.

## Known limits

- Topics are hashtags only.
- Bluesky and Mastodon users skew English-speaking and technical.
- GDELT searches English text. A hashtag in another script is searched by the English
  name of the Wikidata item it names (Arabic, Farsi, Urdu and Hebrew spellings are
  tried), or by a model translation when Workers AI is configured. A tag with no English
  name found, such as a slogan, cannot be checked in GDELT and is not flagged.
- GDELT often answers slowly or refuses requests; flagging waits until it answers.
- Posts shown as samples are unverified.

## Sources and licence

Social data: Bluesky Jetstream and public Mastodon timelines. News baselines: the GDELT
Project (gdeltproject.org) and publisher RSS feeds. The feed list in
`backend/eyes/feeds.json` is derived from the World Monitor news catalog
(github.com/koala73/worldmonitor, AGPL-3.0-only).

Eyes is licensed under the GNU Affero General Public License v3.0. See `LICENSE`.
