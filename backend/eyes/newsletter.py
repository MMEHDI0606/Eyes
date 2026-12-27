"""The daily email issue: what is in it, and sending it through Resend.

    python -m eyes.newsletter issue.html      write today's issue to a file
    python -m eyes.newsletter --to ADDRESS    send today's issue to one address, to check it
    python -m eyes.newsletter --send          send it to every confirmed subscriber, once a day

Headlines and the text under them are the publishers' own. A model, when one is configured,
only chooses which to show.
"""
import argparse
import asyncio
import os
from datetime import datetime, timedelta, timezone
from html import escape
from textwrap import shorten

import httpx

from . import coverage, llm
from .api_models import GapDetail, GapList, GapSummary, LiveFeed, LiveItem, Wire
from .coverage import Item
from .store import Store, iso

API_URL = os.getenv("EYES_API_URL", "http://127.0.0.1:8000")
# The API's address as a reader's mail program reaches it, for one-click unsubscribing.
PUBLIC_API_URL = os.getenv("EYES_PUBLIC_API_URL", API_URL)
SITE_URL = os.getenv("EYES_SITE_URL", "https://www.mehdisdone.dev/eyes")
PORTFOLIO_URL = "https://www.mehdisdone.dev"
RESEND_URL = "https://api.resend.com/emails"
DAY = timedelta(hours=24)
PER_SECTION = 5
CANDIDATES = 40  # headlines a model chooses from, per section
BATCH = 100  # emails Resend takes in one call
UNSUBSCRIBE = "{{unsubscribe}}"  # stands in an issue for the reader's own link

# Outlets a government has blocked or outlawed, and what it did. The README names a source
# for each. Apart from feeds.json, like SECTIONS, so that they do not change what counts
# as covered.
OUTLAWED = {
    "Meduza": ("https://meduza.io/rss/en/all", "blocked in Russia"),
    "The Moscow Times": ("https://www.themoscowtimes.com/rss/news",
                         "declared undesirable in Russia"),
    "Iran International": ("https://www.iranintl.com/en/feed",
                           "declared a terrorist group by Iran"),
    "Mada Masr": ("https://www.madamasr.com/en/feed/", "blocked in Egypt"),
    "The Irrawaddy": ("https://www.irrawaddy.com/feed", "banned in Myanmar"),
    "Myanmar Now": ("https://myanmar-now.org/en/feed/", "licence revoked in Myanmar"),
    "China Digital Times": ("https://chinadigitaltimes.net/feed/", "blocked in China"),
}
SECTIONS = {
    "Tech updates": {"TechCrunch": "https://techcrunch.com/feed/",
                     "The Verge": "https://www.theverge.com/rss/index.xml",
                     "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
                     "The Guardian": "https://www.theguardian.com/uk/technology/rss",
                     "BBC": "https://feeds.bbci.co.uk/news/technology/rss.xml",
                     "Rest of World": "https://restofworld.org/feed/latest/",
                     "BleepingComputer": "https://www.bleepingcomputer.com/feed/"},
    "World": {"BBC": "https://feeds.bbci.co.uk/news/world/rss.xml",
              "The Guardian": "https://www.theguardian.com/world/rss",
              "NPR": "https://feeds.npr.org/1004/rss.xml",
              "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
              "France 24": "https://www.france24.com/en/rss"},
    "Business and economy": {"BBC": "https://feeds.bbci.co.uk/news/business/rss.xml",
                             "The Guardian": "https://www.theguardian.com/uk/business/rss",
                             "CNBC": "https://www.cnbc.com/id/100003114/device/rss/rss.html"},
}

_transport: httpx.AsyncBaseTransport | None = None  # replaced in tests


async def _headlines(client: httpx.AsyncClient, now: datetime, section: str, feeds: dict[str, str],
                     count: int, shown: set[str]) -> list[tuple[str, Item]]:
    """Up to `count` (outlet, headline) of the last day that are not in `shown`."""
    limit = asyncio.Semaphore(coverage.FEED_CONCURRENCY)
    results = await asyncio.gather(*(
        coverage._fetch_feed(client, limit, {"name": n, "url": u}) for n, u in feeds.items()))
    recent = [[(outlet, i) for i in items or []
               if now - DAY <= i.published <= now and i.title and i.url not in shown]
              for outlet, items in zip(feeds, results)]
    # One from each outlet in turn, so a busy feed does not crowd out the others.
    mixed = [items[n] for n in range(max(map(len, recent))) for items in recent
             if n < len(items)][:CANDIDATES]
    chosen = await llm.pick([i.title for _, i in mixed], count, section)
    out = ([mixed[n] for n in chosen] if chosen else mixed)[:count]
    shown.update(i.url for _, i in out)
    return out


# The look of www.mehdisdone.dev, written for mail clients: tables and inline styles, with the
# web fonts for those that load them. The bgcolor attributes are for Outlook on Windows.
DISPLAY = "font-family:'Besley',Georgia,serif;font-weight:500"
SANS = "font-family:'Schibsted Grotesk',Arial,Helvetica,sans-serif"
MONO = "font-family:'Red Hat Mono',Menlo,Consolas,monospace;font-size:13px;line-height:20px"
GROUND, INK, INK_2, INK_3, LINE = "#0b0b0b", "#ececec", "#bcbcbc", "#9b9b9b", "#474747"
PAPER, PAPER_INK, PAPER_INK_2, PAPER_LINE = "#cdcdcd", "#1a1a1a", "#454545", "#adadad"
TABLE = 'role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"'
H1 = f"margin:8px 0 16px;{DISPLAY};font-size:56px;line-height:58px;letter-spacing:-1.4px;color:{INK}"
LEDE = f"margin:0;{SANS};font-size:19px;line-height:30px;color:{INK_2}"
FOOT = f"margin:0 0 12px;{SANS};font-size:14px;line-height:21px;color:{PAPER_INK_2}"
FOOT_LINK = f"{SANS};font-size:14px;line-height:28px;color:{GROUND}"


def _link(url: str, text: str, style: str) -> str:
    text = escape(text)
    if not url.startswith(("https://", "http://")):
        return f'<span style="{style}">{text}</span>'
    return f'<a href="{escape(url)}" style="{style};text-decoration:underline">{text}</a>'


def _button(url: str, text: str) -> str:
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin-top:40px">'
            f'<tr><td bgcolor="{INK}" style="background:{INK};border-radius:2px"><a href="{escape(url)}" '
            f'style="display:inline-block;padding:14px 24px;{SANS};font-size:16px;line-height:20px;'
            f'font-weight:600;color:{GROUND};text-decoration:none">{text}</a></td></tr></table>')


def _page(title: str, preheader: str, body: str, foot: str) -> str:
    """A whole email: the site's header, `body` on the dark ground, `foot` on the paper footer."""
    faces = "".join(
        f"@font-face{{font-family:'{family}';font-weight:400 700;"
        f"src:url('{SITE_URL}/fonts/{file}-latin.woff2') format('woff2')}}" for family, file in (
            ("Besley", "besley"), ("Schibsted Grotesk", "schibsted-grotesk"), ("Red Hat Mono", "red-hat-mono")))
    word = f"{DISPLAY};font-size:20px;line-height:28px;letter-spacing:-0.4px;color:{INK};text-decoration:none"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta name="color-scheme" content="dark"><meta name="supported-color-schemes" content="dark">
<title>{escape(title)}</title>
<style>{faces}
@media (max-width:480px){{.side{{padding-left:20px!important;padding-right:20px!important}}.date{{font-size:40px!important;line-height:44px!important}}}}</style></head>
<body bgcolor="{GROUND}" style="margin:0;padding:0;background:{GROUND}">
<div style="display:none;max-height:0;overflow:hidden">{escape(preheader)}</div>
<table {TABLE} bgcolor="{GROUND}" style="background:{GROUND}"><tr><td align="center">
<table {TABLE} style="max-width:640px">
<tr><td class="side" style="padding:18px 32px;border-bottom:1px solid #262626">
<a href="{PORTFOLIO_URL}" style="{word}">Mehdi Alvi</a><span style="{word};color:{INK_3}"> / </span><a href="{SITE_URL}" style="{word}">Eyes</a></td></tr>
<tr><td class="side" align="left" style="padding:48px 32px 64px">
{body}
</td></tr></table></td></tr>
<tr><td align="center" bgcolor="{PAPER}" style="background:{PAPER}"><table {TABLE} style="max-width:640px"><tr><td class="side" align="left" style="padding:28px 32px">
{foot}
</td></tr></table></td></tr></table></body></html>
"""


def _bar(label: str, people: float, most: float, colour: str) -> str:
    """One row of a bar chart: label, bar to scale, number."""
    width = max(1, round(100 * people / most))
    rest = f'<td width="{100 - width}%"></td>' if width < 100 else ""
    cell = f"{MONO};color:{PAPER_INK_2};padding:4px 0"
    return (f'<tr><td width="76" style="{cell}">{label}</td><td style="padding:4px 0">'
            f'<table {TABLE}><tr><td width="{width}%" height="14" bgcolor="{colour}" '
            f'style="background:{colour};border:1px solid {PAPER_INK};font-size:0;line-height:0">&nbsp;</td>'
            f'{rest}</tr></table></td>'
            f'<td width="52" align="right" style="{cell};color:{PAPER_INK}">{people:g}</td></tr>')


def _topic(t: GapSummary | LiveItem, usual: float) -> str:
    gap_id = t.id if isinstance(t, GapSummary) else t.gap_id
    url = f"{SITE_URL}/gap?id={gap_id}" if gap_id else SITE_URL
    found = ("no news outlets found" if not t.publishers else
             f"{t.publishers} news outlet{'s' if t.publishers > 1 else ''} found")
    summary = (f'<p style="margin:10px 0 0;{SANS};font-size:16px;line-height:25px;color:{PAPER_INK}">'
               f'{escape(t.summary)}</p>' if t.summary else "")
    most = max(t.authors, usual)
    return (f'<tr><td style="padding:24px;border-top:1px solid {PAPER_LINE}">'
            f'<p style="margin:0 0 6px;{MONO};color:{PAPER_INK_2}">Not in the news yet &middot; {found}</p>'
            f'{_link(url, t.display, f"{DISPLAY};font-size:24px;line-height:30px;color:{PAPER_INK}")}'
            f'{summary}<table {TABLE} style="margin-top:16px">'
            f'{_bar("usual", usual, most, PAPER)}{_bar("now", t.authors, most, PAPER_INK)}</table>'
            f'<p style="margin:6px 0 0;{SANS};font-size:13px;line-height:20px;color:{PAPER_INK_2}">'
            f'People posting about it in one hour.</p></td></tr>')


def _story(note: str, item: Item, paper: bool = False) -> str:
    ink, ink_2, ink_3, line, pad = ((PAPER_INK, PAPER_INK, PAPER_INK_2, PAPER_LINE, "24px") if paper else
                                    (INK, INK_2, INK_3, LINE, "20px 0"))
    text = shorten(item.description, 200, placeholder="…")
    return (f'<tr><td style="padding:{pad};border-top:1px solid {line}">'
            f'<p style="margin:0 0 4px;{MONO};color:{ink_3}">{escape(note)}</p>'
            f'{_link(item.url, item.title, f"{DISPLAY};font-size:20px;line-height:27px;color:{ink}")}'
            + (f'<p style="margin:6px 0 0;{SANS};font-size:16px;line-height:25px;color:{ink_2}">{escape(text)}</p>'
               if text else "") + "</td></tr>")


def render(now: datetime, topics: list[tuple[GapSummary | LiveItem, float]],
           stories: list[tuple[str, Item]], rising: int, feeds: int,
           headlines: dict[str, list[tuple[str, Item]]]) -> tuple[str, str]:
    """(subject, html) of an issue. Each topic comes with its usual number of people an hour,
    and `stories` are from the outlets in OUTLAWED."""
    top = [i.title for items in (stories, *headlines.values()) for _, i in items[:1]]
    subject = (f"Not in the news yet: {topics[0][0].display}" if topics else
               top[0] if top else f"Eyes, {now.day} {now:%B}")
    plate = ("".join(_topic(t, usual) for t, usual in topics) +
             "".join(_story(f"{outlet} · {OUTLAWED[outlet][1]}", i, paper=True) for outlet, i in stories))
    if not plate:
        plate = (f'<tr><td style="padding:24px;border-top:1px solid {PAPER_LINE};{SANS};font-size:16px;'
                 f'line-height:25px;color:{PAPER_INK}">Nothing for this section in the last 24 hours.</td></tr>')
    stats = "".join(
        f'<td width="33%" valign="top" style="padding:20px 8px 0 0">'
        f'<p style="margin:0;{DISPLAY};font-size:34px;line-height:38px;color:{INK}">{value}</p>'
        f'<p style="margin:4px 0 0;{SANS};font-size:14px;line-height:20px;color:{INK_3}">{label}</p></td>'
        for value, label in ((len(topics), "not in the news yet"), (rising, "topics rising now"),
                             (feeds, "news feeds checked")))
    sections = "".join(
        f'<h2 style="margin:56px 0 20px;{DISPLAY};font-size:30px;line-height:36px;letter-spacing:-0.4px;'
        f'color:{INK}">{escape(name)}</h2><table {TABLE}>'
        f'{"".join(_story(outlet, i) for outlet, i in items)}</table>'
        for name, items in headlines.items() if items)
    body = f"""<p style="margin:0;{SANS};font-size:15px;line-height:22px;color:{INK_3}">{now:%A}</p>
<h1 class="date" style="{H1}">{now.day} {now:%B}</h1>
<p style="{LEDE}">News from outlets their governments have outlawed, and what people are posting about that nobody has reported. Then the day in tech, the world and business.</p>
<table {TABLE} style="margin-top:32px;border-top:1px solid {LINE}"><tr>{stats}</tr></table>
<table {TABLE} bgcolor="{PAPER}" style="margin-top:48px;background:{PAPER};border-radius:4px"><tr><td style="padding:8px">
<table {TABLE} style="border:1px solid {PAPER_LINE};border-radius:2px">
<tr><td style="padding:20px 24px"><h2 style="margin:0;{DISPLAY};font-size:30px;line-height:36px;letter-spacing:-0.4px;color:{PAPER_INK}">Censored news</h2>
<p style="margin:8px 0 0;{SANS};font-size:14px;line-height:21px;color:{PAPER_INK_2}">Reporting from outlets that a government has blocked or outlawed, and topics many people are posting about that no outlet Eyes checks has covered.</p></td></tr>
{plate}</table></td></tr></table>
{sections}
{_button(SITE_URL, "See what is rising now")}"""
    foot = f"""<p style="{FOOT}">Topic summaries are written by a language model from public posts. They report what posters say, and nobody has verified it. A topic can lack coverage for many reasons, and that alone does not show it was censored.</p>
<p style="{FOOT}">Made by Muhammad Mehdi Alvi &middot; Islamabad</p>
<p style="margin:0">{_link(PORTFOLIO_URL, "Portfolio", FOOT_LINK)} &nbsp;&nbsp; {_link(SITE_URL + "/method", "How Eyes works", FOOT_LINK)} &nbsp;&nbsp; <a href="{UNSUBSCRIBE}" style="{FOOT_LINK};text-decoration:underline">Unsubscribe</a></p>"""
    return subject, _page(subject, " · ".join(top), body, foot)


async def build(now: datetime) -> tuple[str, str]:
    async with httpx.AsyncClient(timeout=60, transport=_transport, follow_redirects=True,
                                 headers={"User-Agent": coverage.USER_AGENT}) as client:
        async def read(path: str, model):
            r = await client.get(API_URL + path)
            r.raise_for_status()
            return model.model_validate(r.json())

        day_ago = iso(now - DAY)
        gaps = [g for g in (await read("/api/gaps?state=open_gap", GapList)).gaps
                if g.flagged_at >= day_ago and g.topic_class in ("public_affairs", None)][:PER_SECTION]
        details = await asyncio.gather(*(read(f"/api/gaps/{g.id}", GapDetail) for g in gaps))
        recorded = {g.topic for g in gaps}
        live = (await read("/api/live", LiveFeed)).items
        rising = [i for i in live if i.news == "not_covered" and i.topic_class == "public_affairs"
                  and i.topic not in recorded][:PER_SECTION - len(gaps)]
        topics = [(d.gap, d.baseline_median) for d in details] + [(i, i.baseline_median) for i in rising]
        feeds = (await read("/api/wire?limit=0", Wire)).feeds_answered
        shown: set[str] = set()
        stories = await _headlines(client, now, "News that governments try to keep from readers",
                                   {name: url for name, (url, _) in OUTLAWED.items()},
                                   PER_SECTION - len(topics), shown) if len(topics) < PER_SECTION else []
        headlines = {name: await _headlines(client, now, name, outlets, PER_SECTION, shown)
                     for name, outlets in SECTIONS.items()}
        return render(now, topics, stories, len(live), feeds, headlines)


def configured() -> bool:
    return bool(os.getenv("RESEND_API_KEY") and os.getenv("EYES_NEWSLETTER_FROM"))


async def _send(path: str, emails: dict | list[dict]) -> None:
    async with httpx.AsyncClient(timeout=30, transport=_transport) as client:
        r = await client.post(RESEND_URL + path, json=emails,
                              headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"})
    r.raise_for_status()


async def send_confirmation(email: str, token: str) -> None:
    body = f"""<h1 class="date" style="{H1}">Confirm your address</h1>
<p style="{LEDE}">One click and the daily issue of Eyes comes to this address: censored news, tech updates, the world, and business and economy, five stories each.</p>
{_button(f"{SITE_URL}/subscribe?confirm={token}", "Confirm my address")}"""
    foot = (f'<p style="{FOOT}">You got this because this address was entered on the Eyes sign-up page. '
            f'If that was not you, ignore this email and no more will come.</p>'
            f'<p style="margin:0">{_link(PORTFOLIO_URL, "Portfolio", FOOT_LINK)}</p>')
    await _send("", {"from": os.environ["EYES_NEWSLETTER_FROM"], "to": [email],
                     "subject": "Confirm your address for Eyes",
                     "html": _page("Confirm your address for Eyes", "One click to get the daily issue.", body, foot)})


async def send_issue(store: Store, now: datetime) -> int:
    """Send today's issue to the confirmed subscribers who have not had it. How many."""
    day = f"{now:%Y-%m-%d}"
    readers = store.confirmed_subscribers()[store.issue_sent(day):]
    if not readers:
        return 0
    subject, html = await build(now)
    for n in range(0, len(readers), BATCH):
        group = readers[n:n + BATCH]
        await _send("/batch", [{
            "from": os.environ["EYES_NEWSLETTER_FROM"], "to": [r["email"]], "subject": subject,
            "html": html.replace(UNSUBSCRIBE, f"{SITE_URL}/subscribe?unsubscribe={r['token']}"),
            "headers": {"List-Unsubscribe": f"<{PUBLIC_API_URL}/api/unsubscribe?token={r['token']}>",
                        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}} for r in group])
        store.record_issue(day, len(group))
        store.commit()
    return len(readers)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Build or send the daily Eyes email.")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("file", nargs="?", help="write the issue's HTML here")
    target.add_argument("--to", metavar="ADDRESS", help="send the issue to this one address")
    target.add_argument("--send", action="store_true", help="send it to every confirmed subscriber")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    if args.send:
        print(f"sent to {await send_issue(Store(), now)}")
        return
    subject, html = await build(now)
    html = html.replace(UNSUBSCRIBE, f"{SITE_URL}/subscribe")
    if args.to:
        await _send("", {"from": os.environ["EYES_NEWSLETTER_FROM"], "to": [args.to],
                         "subject": subject, "html": html})
        print(f"sent to {args.to}: {subject}")
    else:
        with open(args.file, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"{args.file}: {subject}")


if __name__ == "__main__":
    asyncio.run(main())
