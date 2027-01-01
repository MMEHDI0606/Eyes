"""Mastodon ingestion by polling public federated timelines, which need no token on the
instances below. Together they see posts from thousands of servers. Nearly every post an
instance shows without a token comes from another server, so an instance adds the people
its members follow, not its members. Some instances show only their own members' posts
without a token, and those are read too, as are Misskey servers, which federate with
Mastodon and are counted as the same network."""
import asyncio
import html
import logging
import re
from datetime import datetime, timezone

import httpx

from . import config, topics
from .counter import Counter
from .models import Mention

log = logging.getLogger("eyes.ingest_mastodon")

# Each must answer /api/v1/timelines/public without auth, and its accounts must live on
# the same domain as its API, or one author would get two ids. These are the 229 of 372
# servers that passed both tests on 2027-01-01: the list of joinmastodon.org and servers
# of regions it lacks. Read together for three minutes, they showed 264 authors who used
# a hashtag; the six that were read before showed 201 of them.
INSTANCES = tuple("""
101010.pl 23.illuminati.org aipi.social ani.work archaeo.social arvr.social aus.social
bahn.social bark.lgbt blorbo.social bolha.us bologna.one bonn.social burningboard.net
burnout.cafe c.im c7.io climatejustice.social colorid.es connectop.us cultur.social
cville.online darmstadt.social datasci.social devhub.social devianze.city dmv.community
donphan.social dresden.network drupal.community earth.law elekk.xyz en.osm.town
epicure.social est.social eupolicy.social expressional.social fairmove.net fandom.garden
fedi.at fedibird.com fediscience.org flipboard.social fosstodon.org fpl.social fpv.social
frankfurt.social friendsofdesoto.social frontrange.co fulda.social furries.club
furry.engineer gamepad.club gamerstavern.online gardenstate.social gayfr.social
gaygeek.social glasgow.social graphics.social graz.social growers.social h-net.social h4.io
hear-me.social hometech.social hoosier.social ieji.de indieweb.social jazztodon.com
journa.host kanoa.de karlsruhe-social.de katholisch.social kcmo.social kolektiva.social
kurry.social kzoo.to leipzig.town lewacki.space library.love lsbt.me machteburch.social
mamot.fr mapstodon.space mas.to mast.hpc.social mast.lat masto.es masto.nu masto.nyc
masto.pt masto.yttrx.com mastodon-belgium.be mastodon-swiss.org mastodon.au mastodon.bd
mastodon.be mastodon.bida.im mastodon.cl mastodon.cloud mastodon.com.br mastodon.com.pl
mastodon.com.tr mastodon.cr mastodon.de mastodon.ee mastodon.energy mastodon.eus
mastodon.gal mastodon.gamedev.place mastodon.gougere.fr mastodon.hk mastodon.hosnet.fr
mastodon.ie mastodon.iow.social mastodon.la mastodon.me.uk mastodon.nl mastodon.nz
mastodon.org.uk mastodon.pirateparty.be mastodon.scot mastodon.sdf.org mastodon.sg
mastodon.tn mastodon.uno mastodon.vlaanderen mastodon.wien mastodon.world mastodon.xyz
mastodonapp.uk mastodonczech.cz mastodontech.de mathstodon.xyz mementomori.social
mindly.social mograph.social momou.social mstdn.business mstdn.dk mstdn.jp mstdn.science
muri.network musician.social musicworld.social mustard.blog nerdculture.de newforest.social
newsie.social nfld.me noc.social norden.social nrw.social nwb.social o3o.ca okla.social
oldenburg.social oslo.town paktodon.asia pawb.fun phpc.social piaille.fr planet.moe
planetearth.social pointless.chat poliversity.it pouet.space privacysafe.social psu.social
qdon.space rail.chat retro-gaiden.com rivals.space rollenspiel.social ruby.social
ruhr.social saint-paul.us sakurajima.moe sciences.social sfba.social shelter.moe
silversword.online skastodon.com snabelen.no socel.net social.anoxinon.de social.cologne
social.coop social.main-angler.de social.net.ua social.roadfm.fr social.sndevs.com
social.spejset.org social.tchncs.de spore.social synapse.cafe syzito.xyz tea.codes
techhub.social techtoots.com theatl.social tilde.zone tkz.one toki.social tooot.im toot.kiwi
toot.re toot.si tooter.social tooting.ch toots.nu town.voyager.blue troet.fediverse.at
tuiter.rocks tyrol.social umbracocommunity.social union.place universeodon.com uri.life
urusai.social varese.social veganism.social vkl.world w3c.social wehavecookies.social
wien.rocks witter.cz woof.tech zhub.link
""".split())
# These refuse the first test but show the posts of their own members without auth: 28 of
# the 84 servers that refused it on 2027-01-01. Together they showed 50 posts in ten minutes.
MEMBERS_ONLY = tuple("""
boriken.social chaos.social col.social cupoftea.social cyberplace.social defcon.social
famichiki.jp freiburg.social infosec.exchange mastodon.africa mastodon.art mastodon.green
metalhead.club mountains.social mstdn.plus muenchen.social opencoaster.net
peoplemaking.games rheinneckar.social socialbc.ca sunny.garden theblower.au
thecanadian.social toad.social toot.io toot.wales troet.cafe wxw.moe
""".split())
# Misskey servers have their own API. Of 82 tried on 2027-01-01, 18 showed more than ten
# notes in ten minutes without a token, and on these three at least five notes in a hundred
# were by the server's own members; the other 15 showed what the instances above show.
# Read beside those instances for three minutes, twice, Misskey servers added 8 hashtag
# authors to 170 and 3 to 177.
MISSKEY = ("misskey.io", "misskey.niri.la", "nijimiss.moe")
# Accounts mirrored from Bluesky: counting them would let one network pass as two.
BRIDGE_SUFFIX = "@bsky.brid.gy"
USER_AGENT = "Eyes/0.1 (+https://github.com/MMEHDI0606/Eyes)"

# The largest server, asked how many of its accounts used a tag on each recent day.
HISTORY_INSTANCE = "mastodon.social"

POLL_SECONDS = 20
# An instance whose last answer held no post that was new is asked after twice the wait,
# up to this: most show only what a larger one has shown already.
QUIET_SECONDS = 300
RETRY_SECONDS = 60
PAGE_SIZE = 40  # the API maximum
MISSKEY_PAGE_SIZE = 100  # the API maximum
MAX_PAGES = 5  # per poll: at most 75 requests per 5 minutes, the limit is 300
# Remote posts are listed by creation time but arrive later, so read this far behind.
LAG_SECONDS = 30
REMEMBERED_POSTS = 20_000

_LINE_END = re.compile(r"<br\s*/?>|</(?:p|li|blockquote|pre|h\d)>", re.I)
_TAG = re.compile(r"<[^>]+>")


def _plain(content: str) -> str:
    return html.unescape(_TAG.sub("", _LINE_END.sub("\n", content))).strip()


def _status_id(timestamp: float) -> int:
    """The smallest status id for a time: ids hold milliseconds above 16 low bits."""
    return int(timestamp * 1000) << 16


def mentions_from_status(status: dict, instance: str) -> list[Mention]:
    """Mentions in one status read from `instance`. Empty for reblogs, for bridged accounts
    and for accounts that mark themselves as bots."""
    acct = status["account"]["acct"].lower()
    if status.get("reblog") or acct.endswith(BRIDGE_SUFFIX) or status["account"].get("bot"):
        return []
    text = _plain(status["content"])
    author = acct if "@" in acct else f"{acct}@{instance}"
    lang = (status.get("language") or "und").split("-")[0].lower()
    created_at = datetime.fromisoformat(status["created_at"])
    url = status.get("url") or status["uri"]
    sensitive = bool(status.get("sensitive"))
    media = "" if sensitive else next(
        (a.get("preview_url") or "" for a in status.get("media_attachments") or []
         if a.get("type") in ("image", "gifv", "video")), "")
    return [Mention("mastodon", author, key, display, lang, created_at, url, text, media, sensitive)
            for key, display in topics.extract(text, [t["name"] for t in status["tags"]])]


def _note_uri(note: dict, instance: str) -> str:
    """The address Mastodon gives the same note: a note of the server itself has none."""
    return note.get("uri") or f"https://{instance}/notes/{note['id']}"


def mentions_from_note(note: dict, instance: str) -> list[Mention]:
    """Mentions in one Misskey note read from `instance`. Empty for bridged accounts and
    for accounts that mark themselves as bots. Misskey does not say a note's language."""
    user = note["user"]
    author = f"{user['username']}@{user.get('host') or instance}".lower()
    if author.endswith(BRIDGE_SUFFIX) or user.get("isBot"):
        return []
    text = note.get("text") or ""
    files = note.get("files") or []
    sensitive = note.get("cw") is not None or any(f.get("isSensitive") for f in files)
    media = "" if sensitive else next(
        (f.get("thumbnailUrl") or "" for f in files
         if (f.get("type") or "").startswith(("image/", "video/"))), "")
    created_at = datetime.fromisoformat(note["createdAt"])
    url = note.get("url") or _note_uri(note, instance)
    return [Mention("mastodon", author, key, display, "und", created_at, url, text, media, sensitive)
            for key, display in topics.extract(text, note.get("tags") or [])]


async def tag_days(tag: str) -> list[int] | None:
    """Accounts that used a tag on each of the last seven days, today first. None when
    the server did not answer."""
    try:
        async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=10) as client:
            response = await client.get(f"https://{HISTORY_INSTANCE}/api/v1/tags/{tag}")
            response.raise_for_status()
            return [int(day["accounts"]) for day in response.json()["history"]]
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
        log.warning("no tag history from %s: %r", HISTORY_INSTANCE, e)
        return None


async def _poll(client: httpx.AsyncClient, instance: str, since: int, counter: Counter,
                seen: dict[str, None]) -> tuple[int, bool]:
    """Read statuses with ids after `since`, oldest page first. Returns where to resume
    and whether any post was new."""
    new = False
    now = datetime.now(timezone.utc).timestamp()
    since = max(since, _status_id(now - config.WINDOW_SECONDS))
    until = _status_id(now - LAG_SECONDS)
    local = {"local": "true"} if instance in MEMBERS_ONLY else {}
    for _ in range(MAX_PAGES):
        response = await client.get(
            f"https://{instance}/api/v1/timelines/public",
            params={"limit": PAGE_SIZE, "min_id": since, "max_id": until} | local)
        response.raise_for_status()
        statuses = response.json()
        fresh = [s for s in statuses if s["uri"] not in seen and not s.get("reblog")]
        counter.saw("mastodon", datetime.now(timezone.utc), len(fresh))
        new = new or bool(fresh)
        for status in fresh:
            seen[status["uri"]] = None
            for mention in mentions_from_status(status, instance):
                counter.add(mention)
        while len(seen) > REMEMBERED_POSTS:
            del seen[next(iter(seen))]
        if len(statuses) < PAGE_SIZE:
            return until, new
        since = max(int(s["id"]) for s in statuses)
    return since, new


async def _poll_misskey(client: httpx.AsyncClient, instance: str, since: int, counter: Counter,
                        seen: dict[str, None]) -> tuple[int, bool]:
    """The same for a Misskey server, which is asked by time in milliseconds and answers
    newest first. `since` and the result are status ids, as in `_poll`."""
    new = False
    now = datetime.now(timezone.utc).timestamp()
    resume = _status_id(now - LAG_SECONDS)
    since = max(since, _status_id(now - config.WINDOW_SECONDS)) >> 16
    until = resume >> 16
    for _ in range(MAX_PAGES):
        response = await client.post(
            f"https://{instance}/api/notes/global-timeline",
            json={"limit": MISSKEY_PAGE_SIZE, "sinceDate": since, "untilDate": until})
        response.raise_for_status()
        notes = response.json()
        # A renote without text is a reblog.
        fresh = [n for n in notes if _note_uri(n, instance) not in seen
                 and (n.get("text") or not n.get("renote"))]
        counter.saw("mastodon", datetime.now(timezone.utc), len(fresh))
        new = new or bool(fresh)
        for note in fresh:
            seen[_note_uri(note, instance)] = None
            for mention in mentions_from_note(note, instance):
                counter.add(mention)
        while len(seen) > REMEMBERED_POSTS:
            del seen[next(iter(seen))]
        if len(notes) < MISSKEY_PAGE_SIZE:
            break
        until = min(int(datetime.fromisoformat(n["createdAt"]).timestamp() * 1000) for n in notes)
    return resume, new


async def _follow(client: httpx.AsyncClient, instance: str, delay: float, counter: Counter,
                  seen: dict[str, None]) -> None:
    await asyncio.sleep(delay)
    since = _status_id(datetime.now(timezone.utc).timestamp() - LAG_SECONDS - POLL_SECONDS)
    failing = False
    wait = POLL_SECONDS
    while True:
        try:
            poll = _poll_misskey if instance in MISSKEY else _poll
            since, new = await poll(client, instance, since, counter, seen)
            wait = POLL_SECONDS if new else min(2 * wait, QUIET_SECONDS)
            if failing:
                log.info("%s is answering again", instance)
            failing = False
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
            if not failing:
                log.warning("%s failed, retrying every %ds: %r", instance, RETRY_SECONDS, e)
            failing = True
        await asyncio.sleep(RETRY_SECONDS if failing else wait)


async def run(counter: Counter, stop: asyncio.Event) -> None:
    """Poll every instance until `stop` is set."""
    seen: dict[str, None] = {}  # posts already read, from any instance, oldest first
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=15) as client:
        async with asyncio.TaskGroup() as group:
            instances = INSTANCES + MEMBERS_ONLY + MISSKEY
            tasks = [group.create_task(_follow(client, instance, i * POLL_SECONDS / len(instances),
                                               counter, seen))
                     for i, instance in enumerate(instances)]
            await stop.wait()
            for task in tasks:
                task.cancel()
