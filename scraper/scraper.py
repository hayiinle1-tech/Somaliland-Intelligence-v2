"""Somaliland Intelligence v2 — news scraper.

Collects Somaliland news on international relations, geopolitics and
economics from free sources (Google News RSS, Bing News RSS, GDELT and
direct site RSS feeds), keeps only Somaliland-relevant stories, sorts
them into categories, merges duplicate reports of the same story and
writes:

  data/articles.json  all stories, newest first (the website reads this)
  data/status.json    run time and how each source did
  data/feed.xml       RSS feed of the latest 100 stories

Run:  python scraper/scraper.py            (normal run, last ~30 days)
      python scraper/scraper.py --backfill (wider search window)
"""
import argparse
import hashlib
import html
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urlparse, urlunparse

import feedparser
import requests

sys.path.insert(0, str(Path(__file__).parent))
from classify import classify, is_relevant, tone  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SOURCES = Path(__file__).parent / "sources.json"
SEED = Path(__file__).parent / "seed.json"

KEEP_DAYS = 400          # drop stories older than this
MAX_ITEMS = 8000         # hard cap on stored stories
MERGE_WINDOW_DAYS = 4    # same story if published within this many days...
MERGE_SIMILARITY = 0.6   # ...and headline word overlap at least this

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 SomalilandIntelBot/1.0")
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA, "Accept-Language": "en;q=0.9,*;q=0.5"})

STOPWORDS = set("""a an the of in on at to for and or with from by as is are was were be
been its it this that after over amid into new says say said will has have
de la le les des du et en un une al el""".split())

NOW = datetime.now(timezone.utc)


# ----------------------------------------------------------------- helpers
def fetch(url, tries=3, timeout=25):
    last = None
    for i in range(tries):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code == 200 and r.content:
                return r.content
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = type(e).__name__
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(last or "failed")


def clean_text(s, limit=420):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + "…"


def to_iso(struct_or_dt):
    if struct_or_dt is None:
        return None
    if isinstance(struct_or_dt, datetime):
        dt = struct_or_dt
    else:
        dt = datetime(*struct_or_dt[:6], tzinfo=timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    if dt > NOW + timedelta(days=1):  # bad future dates
        dt = NOW
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def canonical_url(u):
    try:
        p = urlparse(u)
        # Bing wraps links: .../apiclick.aspx?...&url=<real>
        if "bing.com" in p.netloc and "url=" in (p.query or ""):
            real = parse_qs(p.query).get("url", [u])[0]
            p = urlparse(real)
        q = "&".join(kv for kv in (p.query or "").split("&")
                     if kv and not kv.lower().startswith(("utm_", "fbclid", "gclid", "ocid")))
        return urlunparse((p.scheme or "https", p.netloc.lower().removeprefix("www."),
                           p.path.rstrip("/"), "", q, ""))
    except Exception:
        return u


def domain_of(u):
    try:
        return urlparse(u).netloc.lower().removeprefix("www.")
    except Exception:
        return ""


def title_tokens(t):
    words = re.findall(r"[\w']+", t.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 1}


def similarity(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b)) if min(len(a), len(b)) >= 4 else (
        1.0 if a == b else 0.0)


def make_item(title, url, published, summary, source, origin, lang="en"):
    title = clean_text(title, 300)
    if not title or not url:
        return None
    # Google News titles end with " - Source Name"
    if origin == "Google News" and " - " in title:
        head, tail = title.rsplit(" - ", 1)
        if len(tail) < 60:
            title, source = head.strip(), tail.strip()
    summary = clean_text(summary)
    if summary.lower().startswith(title.lower()[:40]):
        summary = ""  # Google News summaries just repeat the headline
    if not is_relevant(f"{title} {summary}"):
        return None
    cats, actors, topics = classify(title, summary)
    score, types, dyad = tone(title, summary, actors)
    return {
        "title": title,
        "url": url,
        "source": source or domain_of(url),
        "published": published or to_iso(NOW),
        "summary": summary,
        "categories": cats,
        "actors": actors,
        "topics": topics,
        "types": types,
        "score": score,
        "dyad": dyad,
        "lang": lang,
        "via": [origin],
        "sources": [{"name": source or domain_of(url), "url": url}],
    }


# ----------------------------------------------------------------- sources
def parse_feed(raw, origin, default_source=None, lang="en"):
    feed = feedparser.parse(raw)
    out = []
    for e in feed.entries:
        src = default_source
        if getattr(e, "source", None) and getattr(e.source, "title", None):
            src = e.source.title
        pub = to_iso(e.get("published_parsed") or e.get("updated_parsed"))
        link = e.get("link", "")
        if origin == "Bing News":
            link = parse_qs(urlparse(link).query).get("url", [link])[0]
        it = make_item(e.get("title", ""), link, pub,
                       e.get("summary", "") or e.get("description", ""),
                       src, origin, lang)
        if it:
            out.append(it)
    return out


def google_news(q, window, hl="en-US", gl="US", ceid="US:en"):
    query = f"{q} when:{window}" if window else q
    url = (f"https://news.google.com/rss/search?q={quote_plus(query)}"
           f"&hl={hl}&gl={gl}&ceid={ceid}")
    return parse_feed(fetch(url), "Google News", lang=hl.split("-")[0])


def bing_news(q):
    url = f"https://www.bing.com/news/search?q={quote_plus(q)}&format=rss&count=100"
    return parse_feed(fetch(url), "Bing News")


def gdelt(q, timespan):
    url = ("https://api.gdeltproject.org/api/v2/doc/doc?"
           f"query={quote_plus(q)}&mode=artlist&format=json&maxrecords=250"
           f"&timespan={timespan}&sort=datedesc")
    raw = fetch(url, timeout=40)
    try:
        arts = json.loads(raw).get("articles", [])
    except json.JSONDecodeError:
        return []  # GDELT returns plain-text errors when rate-limited
    out = []
    for a in arts:
        pub = None
        try:
            pub = to_iso(datetime.strptime(a.get("seendate", ""), "%Y%m%dT%H%M%SZ"))
        except ValueError:
            pass
        lang = (a.get("language") or "English")[:2].lower()
        it = make_item(a.get("title", ""), a.get("url", ""), pub, "",
                       a.get("domain", ""), "GDELT", lang)
        if it:
            out.append(it)
    return out


def site_rss(name, url):
    return parse_feed(fetch(url), "Site RSS", default_source=name)


# ----------------------------------------------------------------- merging
def merge(existing, incoming):
    """Merge new stories into the stored list, combining duplicates."""
    by_url = {}
    for it in existing:
        for s in it["sources"]:
            by_url[canonical_url(s["url"])] = it
        it["_tok"] = title_tokens(it["title"])
        it["_dt"] = datetime.fromisoformat(it["published"])
    added = merged = 0
    for new in incoming:
        cu = canonical_url(new["url"])
        target = by_url.get(cu)
        if target is None:
            tok = title_tokens(new["title"])
            ndt = datetime.fromisoformat(new["published"])
            best, best_s = None, 0.0
            for it in existing:
                if abs((it["_dt"] - ndt).days) > MERGE_WINDOW_DAYS:
                    continue
                s = similarity(tok, it["_tok"])
                if s > best_s:
                    best, best_s = it, s
            if best is not None and best_s >= MERGE_SIMILARITY:
                target = best
        if target is None:
            new["id"] = hashlib.sha1(cu.encode()).hexdigest()[:12]
            new["first_seen"] = to_iso(NOW)
            new["_tok"] = title_tokens(new["title"])
            new["_dt"] = datetime.fromisoformat(new["published"])
            existing.append(new)
            by_url[cu] = new
            added += 1
            continue
        # combine into existing story
        known = {canonical_url(s["url"]) for s in target["sources"]}
        if cu not in known:
            target["sources"].append(new["sources"][0])
            merged += 1
        by_url[cu] = target
        if new.get("seed"):  # hand-checked scores win over keyword scores
            target["dyad"], target["score"], target["seed"] = new["dyad"], new["score"], True
            target["types"] = new["types"]
        for a, v in new.get("dyad", {}).items():
            target.setdefault("dyad", {}).setdefault(a, v)
        for k in ("categories", "actors", "topics", "via", "types"):
            target[k] = sorted(set(target.get(k, [])) | set(new.get(k, [])), key=lambda x: (
                target.get(k, []).index(x) if x in target.get(k, []) else 99, x))
        if "Other Somaliland news" in target["categories"] and len(target["categories"]) > 1:
            target["categories"].remove("Other Somaliland news")
        if not target["summary"] and new["summary"]:
            target["summary"] = new["summary"]
        if new["published"] < target["published"]:
            target["published"] = new["published"]
            target["_dt"] = datetime.fromisoformat(new["published"])
        # prefer a direct publisher link over aggregator redirects
        if "news.google.com" in target["url"] and "news.google.com" not in new["url"]:
            target["url"], target["source"] = new["url"], new["source"]
    target_count = len({id(i) for i in existing})
    return existing, added, merged, target_count


# ----------------------------------------------------------------- outputs
def write_feed(items, path):
    def esc(s):
        return html.escape(s or "", quote=True)
    rows = []
    for it in items[:100]:
        dt = format_datetime(datetime.fromisoformat(it["published"]))
        rows.append(
            f"<item><title>{esc(it['title'])}</title><link>{esc(it['url'])}</link>"
            f"<guid isPermaLink=\"false\">{it['id']}</guid><pubDate>{dt}</pubDate>"
            f"<category>{esc(', '.join(it['categories']))}</category>"
            f"<description>{esc(it['summary'] or it['source'])}</description></item>")
    xml = ("<?xml version=\"1.0\" encoding=\"UTF-8\"?><rss version=\"2.0\"><channel>"
           "<title>Somaliland Intelligence v2</title>"
           "<description>Somaliland international relations, geopolitics and economics</description>"
           f"<link>https://github.com/</link><lastBuildDate>{format_datetime(NOW)}</lastBuildDate>"
           + "".join(rows) + "</channel></rss>")
    path.write_text(xml, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", action="store_true", help="search a wider time window")
    args = ap.parse_args()
    cfg = json.loads(SOURCES.read_text(encoding="utf-8"))
    window = "" if args.backfill else "30d"
    gd_span = "3months" if args.backfill else "2weeks"

    jobs = []
    for q in cfg.get("google_news", []):
        jobs.append((f"Google News: {q}", google_news, (q, window)))
    for g in cfg.get("google_news_other_languages", []):
        jobs.append((f"Google News [{g['hl']}]: {g['q']}", google_news,
                     (g["q"], window, g["hl"], g["gl"], g["ceid"])))
    for q in cfg.get("bing_news", []):
        jobs.append((f"Bing News: {q}", bing_news, (q,)))
    for q in cfg.get("gdelt", []):
        jobs.append((f"GDELT: {q}", gdelt, (q, gd_span)))
    for s in cfg.get("rss", []):
        jobs.append((f"RSS: {s['name']}", site_rss, (s["name"], s["url"])))

    status = []
    incoming = []

    def run(job):
        label, fn, a = job
        t0 = time.time()
        try:
            items = fn(*a)
            return label, items, None, time.time() - t0
        except Exception as e:  # one bad source must never stop the run
            return label, [], str(e)[:200], time.time() - t0

    # GDELT dislikes parallel calls; run it separately.
    par = [j for j in jobs if not j[0].startswith("GDELT")]
    seq = [j for j in jobs if j[0].startswith("GDELT")]
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(run, par))
    for j in seq:
        results.append(run(j))
        time.sleep(6)

    for label, items, err, secs in results:
        incoming.extend(items)
        status.append({"source": label, "ok": err is None, "relevant_items": len(items),
                       "error": err, "seconds": round(secs, 1)})
        print(f"{'OK ' if err is None else 'ERR'} {label:55s} {len(items):4d} {err or ''}")

    DATA.mkdir(exist_ok=True)
    store_path = DATA / "articles.json"
    existing = []
    if store_path.exists():
        try:
            existing = json.loads(store_path.read_text(encoding="utf-8")).get("articles", [])
        except json.JSONDecodeError:
            existing = []

    # Hand-checked milestone events (scraper/seed.json) are always included.
    if SEED.exists():
        for e in json.loads(SEED.read_text(encoding="utf-8")).get("events", []):
            cats, actors, topics = classify(e["title"], e.get("summary", ""))
            e.setdefault("categories", cats)
            e.setdefault("topics", topics)
            e["actors"] = sorted(set(e.get("actors", [])) | set(e.get("dyad", {}).keys()))
            e.setdefault("source", domain_of(e["url"]))
            e.setdefault("summary", "")
            e.setdefault("lang", "en")
            e["via"] = ["Verified seed"]
            e["sources"] = [{"name": e["source"], "url": e["url"]}]
            e["published"] = e["date"] + "T12:00:00+00:00"
            e["seed"] = True
            incoming.append(e)

    # oldest first so the earliest report becomes the story's main record
    incoming.sort(key=lambda x: x["published"])
    items, added, merged, _ = merge(existing, incoming)

    cutoff = (NOW - timedelta(days=KEEP_DAYS)).isoformat()
    items = [i for i in items if i.get("seed") or i["published"] >= cutoff]
    items.sort(key=lambda x: x["published"], reverse=True)
    items = items[:MAX_ITEMS]
    for i in items:
        i.pop("_tok", None)
        i.pop("_dt", None)

    store_path.write_text(json.dumps(
        {"generated": to_iso(NOW), "count": len(items), "articles": items},
        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ok = sum(1 for s in status if s["ok"])
    (DATA / "status.json").write_text(json.dumps({
        "generated": to_iso(NOW), "sources_ok": ok, "sources_total": len(status),
        "new_stories": added, "merged_reports": merged, "total_stories": len(items),
        "sources": status}, ensure_ascii=False, indent=1), encoding="utf-8")
    write_feed(items, DATA / "feed.xml")
    print(f"\n{ok}/{len(status)} sources OK · {added} new stories · "
          f"{merged} duplicate reports merged · {len(items)} stored")
    if ok == 0:
        sys.exit("All sources failed — check network.")


if __name__ == "__main__":
    main()
