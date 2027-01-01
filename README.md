# Eyes

Eyes lists coverage gaps: topics that many distinct people are posting about on open
social networks while mainstream news has little or no coverage yet. Each gap comes
with the numbers and links needed to check it.

Eyes makes no claim about why coverage is missing, and no claim that any post is true.
A gap can mean a story is false, local, or simply slow to be picked up.

## How a topic gets flagged

1. Every post on Bluesky and a sample of Mastodon is read, and distinct authors are
   counted per hashtag, per network, per hour. Reposts are not counted, nor are Mastodon
   accounts that mark themselves as bots.
2. A topic spikes when, for two hours in a row, it has at least 30 distinct authors,
   appears on both networks, and sits far above its own normal: a robust score of 3.5 or
   more against the median and median absolute deviation of its previous 7 days.
3. A spiking topic is searched in two news baselines: the GDELT DOC 2.0 index and about
   130 publisher RSS feeds. If more than 2 distinct publishers covered it in the last 24
   hours it is dropped. If a baseline cannot be reached, nothing is flagged.
4. A model labels what the topic's posts are about. Only a topic labelled as public
   affairs is flagged, and with that label 15 authors are enough in step 2.
5. What remains is stored as an open gap and re-checked every 30 minutes for 48 hours.
   When coverage arrives the gap becomes a lag, with the delay in hours.

No topic, hashtag, country or viewpoint is hard-coded. Every threshold is in
`backend/eyes/config.py` and served at `/api/method`.

## The live dashboard

The home page shows what is happening now, in panels that refresh on their own:

- **Rising now.** Topics are shown while their hour is still filling, as soon as their
  distinct authors so far pass the spike test against full hours and reach twice the
  topic's median. It needs 3 hours of history, not 24. Each topic carries its news check
  ("Not in the news yet", "News check pending" or "In the news"), sample posts with
  their images and links, and, when a model is configured, a one-line summary, a topic
  label, translations and a short brief of the public affairs topics. The feed opens on
  the topics labelled as public affairs, and "All" shows every rising topic. A rising
  topic is not a coverage gap; it becomes one only through the rule above.
- **Coverage gaps.** The open gaps.
- **News wire.** The newest headlines from the publisher feeds.
- **World events.** A world map and under it the list: earthquakes (USGS), disaster alerts
  (GDACS), natural events (NASA EONET), disease outbreak news (WHO), drops in internet
  connectivity by country (IODA), countries where tests of messaging apps and Tor are
  failing (OONI), places where the news reports shelling, air strikes or mass violence
  (GDELT), and the countries with the most deaths in armed conflict in the last counted
  year (Wikipedia), as those sources report them. They are not used in scoring.
- **Sources.** Whether each source answered, and when.

A topic is left out of the feed and is not flagged when 30% or more of its authors
marked their own posts as sensitive, and such posts are never shown.

Two more rules keep habits out. A topic is left out when 75% or more of its authors
attached a picture or video: photo prompts and art tags look like that, and news
mostly does not. And a topic is not rising when it was already this busy before: on two
days between 7 and 28 days ago, its busiest hour had at least half the authors it has
now. Tags people use every day or every week pass the spike test each time, because they
are quiet in most hours and so their median is low. The last week does not count, so a
story that has run for a few days is not taken for a habit, and an open gap is not
closed by this rule. Both rules can leave out a real story.

Eyes needs weeks of its own counts before that second rule can act, so a third one asks
the largest Mastodon server, which reports how many of its accounts used a tag on each of
the last seven days. A topic is not rising when, on five of the six days before today,
its tag had at least half the accounts of its busiest day of the seven. Daily prompts
and hobby tags look like that and a new story does not. Tags about long-running wars and
politics look like that too, so a rise inside one of those is only seen once the tag has
over twice the accounts of its usual day. When the server does not answer, the topic is
shown.

## The daily email

One email a day with four sections of five stories each: censored news, tech updates,
world, and business and economy. Headlines and the text under them are the publishers'
own; a model, when one is configured, only chooses which to show.

The first section starts with the public affairs topics of the last day that no outlet
Eyes checks has covered. A topic can lack coverage for many reasons, and Eyes does not
claim to know which. The rest of the section is reporting from outlets that a government
has blocked or outlawed:

| Outlet | What was done | Source |
|---|---|---|
| Meduza | Blocked in Russia in 2022, declared undesirable in 2023 | [CPJ](https://cpj.org/2023/01/russian-authorities-outlaw-independent-outlet-meduza/) |
| The Moscow Times | Declared undesirable in Russia in July 2024 | [Meduza](https://meduza.io/en/news/2024/07/10/russia-bans-the-moscow-times-as-undesirable-organization) |
| Iran International | Declared a terrorist organisation by Iran in 2022 | [RFE/RL](https://www.rferl.org/a/iran-international-terrorist-organization/32122561.html) |
| Mada Masr | Blocked in Egypt since 2017 | [CPJ](https://cpj.org/2017/05/egypt-blocks-access-to-21-news-websites/) |
| The Irrawaddy | Licence revoked and banned in Myanmar in 2022 | [IFJ](https://ifj.org/media-centre/news/detail/article/myanmar-junta-bans-the-irrawaddy) |
| Myanmar Now | Licence revoked in Myanmar in 2021 | [CPJ](https://cpj.org/2021/03/myanmar-military-raids-newsrooms-revokes-5-media-outlets-licenses/) |
| China Digital Times | Blocked in China | [GreatFire](https://en.greatfire.org/chinadigitaltimes.net) |

Readers sign up on the Newsletter page. An address gets issues only after its owner
presses the link in a confirmation email, and every issue has a link that unsubscribes
at once. Addresses are stored in the SQLite file and nowhere else. Emails go out through
[Resend](https://resend.com); a key that can only send is enough.

```
python -m eyes.newsletter issue.html      # write today's issue to a file
python -m eyes.newsletter --to ADDRESS    # send it to one address, to check it
python -m eyes.newsletter --send          # send it to every confirmed reader, once a day
```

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
| `GEMINI_API_KEY` | Optional. Model calls go to Gemini first. `EYES_GEMINI_MODEL` picks the model (default `gemini-3.5-flash-lite`). |
| `EYES_LLM_URL`, `EYES_LLM_MODEL` | Optional. Your own OpenAI-compatible model server, asked when Gemini is not set or does not answer. The URL ends in `/v1`. `EYES_LLM_KEY` if the server wants one. For more servers, or more models on one server, repeat the three names ending in `_2`, `_3` and so on; they are asked in that order, and servers sharing a host take turns so keys on one host wear evenly. |
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | Optional. Workers AI, asked last. |
| `EYES_LLM_DAILY_CALLS` | Model requests allowed per UTC day, default 1000, so a free tier is not overrun. |
| `RESEND_API_KEY`, `EYES_NEWSLETTER_FROM` | Optional. Turn on the daily email and its sign-up. The sender looks like `Eyes <eyes@example.org>`, on a domain verified in Resend. |
| `EYES_NEWSLETTER_HOUR` | UTC hour from which the API sends the day's issue by itself, for example `6`. Unset, issues are sent only by the command. |
| `EYES_SITE_URL`, `EYES_PUBLIC_API_URL` | Where readers reach the site and the API, for the links in emails. |
| `EXPO_PUBLIC_API_URL` | API address baked into the web build. |

A model is used to label topics (only public affairs are flagged), translate sample
posts, find the English name of a tag in another script, and write the one-line
summaries and the brief. Headlines on the news wire in other languages are translated by
a model too, and the original headline is kept. Without any model every topic that spikes
with 30 authors and lacks coverage is flagged and those texts are absent. Keep keys in
the environment, never in the repository.

### A quantised model on your own machine

Any server that speaks the OpenAI chat API works. With Ollama on a Linux VM (an Oracle
Cloud Ampere instance with 4 cores and 24 GB runs a 4-bit model of 4 to 12 billion
parameters on CPU):

```
curl -fsSL https://ollama.com/install.sh | sh
ollama pull gemma3:4b-it-qat          # or another quantised multilingual model
```

Then start Eyes on the same machine with `EYES_LLM_URL=http://127.0.0.1:11434/v1` and
`EYES_LLM_MODEL=gemma3:4b-it-qat`. If Eyes runs elsewhere, do not open port 11434 to the
internet: Ollama has no login. Reach it over a private network or put a proxy that
checks `EYES_LLM_KEY` in front of it.

## API

- `GET /api/gaps?state=open_gap|lag` lists gaps and shows how much of the last 24 hours ingestion covered.
- `GET /api/gaps/{id}` returns the evidence: hourly author counts, baseline, sample posts and every coverage check.
- `GET /api/archive.csv` exports every gap.
- `GET /api/method` returns the thresholds and sources in use.
- `GET /api/live` returns the topics rising now with their news check, posts and summaries.
- `GET /api/wire?limit=N` returns the newest headlines from the publisher feeds.
- `GET /api/events?kind=earthquake|disaster|outbreak|internet_outage|blocking|conflict` returns world events and the state of each event source.
- `POST /api/subscribe` with `{"email": "..."}` emails a confirmation link. `POST /api/subscribe/confirm?token=T` confirms the address and `POST /api/unsubscribe?token=T` removes it.

## Known limits

- Topics are hashtags only.
- Bluesky and Mastodon users skew English-speaking and technical.
- GDELT searches English text. A hashtag in another script is searched by the English
  name of the Wikidata item it names (Arabic, Farsi, Urdu and Hebrew spellings are
  tried), or by a model translation when a model is configured. A tag with no English
  name found, such as a slogan, cannot be checked in GDELT and is not flagged.
- GDELT often answers slowly or refuses requests; flagging waits until it answers.
- Posts shown as samples are unverified. Posts their authors marked as sensitive are
  never shown, but an unmarked post can still carry an image you would not choose to see.
- With only a few hours of history the live feed also shows tags that rise at the same
  time every day. A label from the model is the only filter for sport and entertainment,
  and it can be wrong in both directions.
- The same event can appear twice in world events when two sources report it.
- Reported fighting is counted from news articles, so a war the news writes little about
  shows few reports or none. The deaths by country are a yearly count that volunteers
  keep on Wikipedia from ACLED's figures: it holds 20 countries and can be months old.
  A failed OONI test is a sign of blocking and not proof of it.

## Sources and licence

Social data: Bluesky Jetstream and public Mastodon timelines. News baselines: the GDELT
Project (gdeltproject.org) and publisher RSS feeds. World events: USGS, GDACS, NASA
EONET, WHO and IODA (Georgia Tech), the open feeds that World Monitor also reads, with
OONI (ooni.org), the GDELT event files and Wikipedia's list of ongoing armed conflicts
(CC BY-SA 4.0). The feed list in
`backend/eyes/feeds.json` is derived from the World Monitor news catalog
(github.com/koala73/worldmonitor, AGPL-3.0-only). The coastlines on the map are from
Natural Earth (naturalearthdata.com, public domain).

Eyes is licensed under the GNU Affero General Public License v3.0. See `LICENSE`.
