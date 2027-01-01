"""Public Max Blade catalogues. Read metadata only, then send new games for play testing."""
from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from scripts.common import is_duplicate, load_json, mark_seen, normalize_url, save_json

HOME = "https://slopmaxing.com"
OPEN = "https://opengame.io/@maxblade?sort=new"
LIB = HOME + "/games/"
SLUG = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,100}")
# Older builds are still playable after their models rotate out of the leaderboard.
LEGACY = {"grok": "Grok 4.7", "glm": "GLM 5.2", "muse": "Muse Wonder",
          "haiku": "Claude Haiku 5.5", "argon": "Gemini 4 Argon"}
WATCH = "The Duke’s Grounds"
WATCH_VIDEO = "https://www.youtube.com/watch?v=iEWuTlNDLsU&t=77s"
REVIEW = ("先看 maxblade_watch。逐款打开 maxblade_review，实际操作成功并确认作者和版本后才可加入审核批次。"
          "Grok 5 割草机优先，核对 The Duke’s Grounds、The South Lawn 和可折叠侧刀盘，"
          "与 The Duke’s Lawn、Saturday 分开。核验后按 specs/maxblade.md 操作，未通过保留重试。")


def _get(url: str) -> str:
    import requests
    if url not in (OPEN, LIB, HOME + "/data/library.js") and not re.fullmatch(
        r"https://slopmaxing\.com/data/library\.js\?v=[\w.-]{1,64}", url, re.ASCII
    ):
        raise ValueError("unexpected feed URL")
    with requests.Session() as session:
        session.trust_env = False
        session.proxies.update(requests.utils.get_environ_proxies(url))
        start = time.monotonic()
        with session.get(url, stream=True, allow_redirects=False, timeout=(5, 10)) as response:
            if response.status_code != 200:
                raise ValueError("catalogue unavailable")
            buf = bytearray()
            for block in response.iter_content(65536):
                buf.extend(block)
                if len(buf) > 6_000_000 or time.monotonic() - start > 20:
                    raise ValueError("oversize response")
            return buf.decode("utf-8-sig")


def valid_play(url):
    """Only allow listed play endpoints. No redirects, userinfo or arbitrary hosts."""
    if not isinstance(url, str):
        return False
    try:
        u = urlsplit(url)
    except ValueError:
        return False
    if (u.scheme != "https" or u.query or u.fragment or len(url) > 320
            or any(c.isspace() or ord(c) < 32 for c in url)):
        return False
    patterns = {
        "slopmaxing.com": r"/g/[\w-]+(?:/[\w-]+)*(?:\.html?)?/?",
        "cnvs.dev": r"/[\w-]+(?:/[\w-]+)*/?",
        "opengame.io": r"/@maxblade/[\w-]+/?",
        "dontdie.wtf": r"/(?:cooked/?)?",
    }
    return u.netloc in patterns and bool(re.fullmatch(patterns[u.netloc], u.path, re.ASCII))


def _match(name, family, model, slug):
    clean = re.sub(r"[^a-z0-9]", "", name.lower())
    grok5 = bool(re.search(r"grok[\s._-]*5(?!\d)", f"{model} {slug} {name}", re.I))
    title = "thedukesgrounds" in clean or "dukesgrounds" in re.sub(r"[\W_]", "", slug.lower())
    mower = bool(re.search("mow|lawn|grounds|割草", f"{family} {slug} {name}", re.I))
    if title or (grok5 and mower):
        return "check_original"
    # OpenGame may list a title before adding any model attribution.
    if family == "other" and mower:
        return "check_version"
    if family == "mower" and not model:
        return "check_version"
    return ""


def _row(slug, name, url, model, family, post, note=""):
    if not SLUG.fullmatch(slug) or not name.strip() or len(name) > 170:
        raise ValueError("invalid game metadata")
    priority = _match(name, family, model, slug)
    return {"id": "mb-" + slug, "title": name.strip(), "play_url": url if valid_play(url) else "",
            "post_url": post, "author": "@_MaxBlade", "author_url": "https://x.com/_MaxBlade",
            "source_channel": "maxblade", "models": [model] if model else [], "series": family,
            "priority": priority, "source_note": note[:600], "verified": False}


def parse_library(raw: str):
    marker = re.search(r"\bwindow\.SLOP_LIBRARY\s*=\s*", raw)
    if not marker:
        raise ValueError("unrecognized library")
    # The public script wraps JSON. Never execute it or visit links it returns.
    data = json.JSONDecoder().raw_decode(raw[marker.end():])[0]
    models = {**LEGACY, **{m["id"]: m["name"] for m in data["models"]}}
    rows, ignored = [], 0
    for item in data["items"]:
        if item.get("kind") != "game" or item.get("test") == "fidget":
            ignored += 1
            continue
        slug = item["id"]
        model = models.get(item.get("model"), "")
        relative = item.get("url") or ""
        url = urljoin(HOME + "/", relative) if relative else ""
        rows.append(_row(slug, item["title"], url, model, item.get("test", "other"),
                         f"{HOME}/play/{slug}/", item.get("note") or ""))
    if not rows:
        raise ValueError("empty library")
    return rows, ignored


class _CreatorLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.entries = {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        fields = dict(attrs)
        dest = urljoin(OPEN, fields.get("href") or "")
        if valid_play(dest) and urlsplit(dest).netloc == "opengame.io":
            self.current = dest.rstrip("/")
            self.entries.setdefault(self.current, fields.get("data-admin-title") or "")

    def handle_data(self, data):
        if self.current and not self.entries[self.current] and data.strip():
            self.entries[self.current] = data.strip()

    def handle_endtag(self, tag):
        if tag == "a":
            self.current = None


def parse_open(raw):
    parser = _CreatorLinks()
    parser.feed(raw)
    if not parser.entries:
        raise ValueError("creator page unavailable")
    return [_row("og-" + url.split("/")[-1], title, url, "", "other", url)
            for url, title in parser.entries.items()], 0


def _library(fetch):
    try:
        page = fetch(LIB)
        version = re.search(r'''["']/data/library\.js\?v=([a-zA-Z0-9_.-]{1,64})["']''', page)
        if version:
            return parse_library(fetch(HOME + "/data/library.js?v=" + version[1]))
    except Exception:
        pass
    return parse_library(fetch(HOME + "/data/library.js"))


def _identity(row):
    return normalize_url(row.get("play_url")) or normalize_url(row.get("post_url"))


def verified_mower(row):
    return (
        row.get("verified_grok5_mower") is True and row.get("source_channel") == "maxblade"
        and row.get("author") == "@_MaxBlade" and row.get("series") == "mower"
        and re.sub(r"[^a-z]", "", row.get("title", "").lower()) == "thedukesgrounds"
        and any(re.fullmatch(r"grok[\s._-]*5", m, re.I) for m in row.get("models") or [])
        and valid_play(row.get("play_url", ""))
        and urlsplit(row["play_url"]).path.rstrip("/") not in ("/g/opus-mower", "/g/grok-mower")
    )


def approval_fields(item):
    if item.get("source_channel") != "maxblade":
        return {}
    if (item.get("play_verified") is not True or not valid_play(item.get("play_url", ""))
            or item.get("author") != "@_MaxBlade" or not item.get("play_evidence", "").strip()
            or item.get("stale")):
        return {"play_url": ""}
    fields = {"series": item.get("series") or "other", "play_url": item["play_url"],
              "models": list(item.get("models") or []), "status": "active",
              "summary_en": item.get("summary_en", ""),
              "how_it_was_made_en": item.get("how_it_was_made_en", ""),
              "play_verified": True, "play_evidence": item["play_evidence"].strip()[:600]}
    if item.get("priority") or _match(item.get("title", ""), fields["series"],
                                      " ".join(fields["models"]), item.get("id", "")):
        if (verified_mower(item) and item.get("folding_decks") is True
                and item.get("opening_scene") == "The South Lawn"):
            fields.update(verified_grok5_mower=True, opening_scene="The South Lawn", folding_decks=True)
        elif item.get("different_build_verified") is True and not item.get("verified_grok5_mower"):
            fields["different_build_verified"] = True
        else:
            return {"play_url": ""}
    return fields


def already_handled(item, games, seen):
    if item.get("source_channel") == "maxblade":
        if verified_mower(item) and any(verified_mower(g) for g in games):
            return True
        if any(item.get("id") and item["id"] == g.get("id") for g in games):
            return True
        url = normalize_url(item.get("play_url"))
        urls = seen.get("urls", {})
        if urls.get(url) == "no_video":
            seen = {**seen, "urls": {k: v for k, v in urls.items() if k != url}}
    return is_duplicate(item, games, seen)


def _classify(rows, root):
    known, pending = {}, {}
    ids, links = {}, {}
    for name, target in (("games", known), ("pending", pending)):
        target["ids"] = set()
        for game in load_json(root / "data" / f"{name}.json", []):
            mark_seen(game, target)
            target["ids"].add(game.get("id"))
            if target is known:
                ids[game.get("id")] = game
                links[normalize_url(game.get("play_url"))] = game
    seen = load_json(root / "data/seen.json", {})
    for item in rows:
        old = ids.get(item["id"]) or links.get(normalize_url(item["play_url"]))
        item.pop("existing_id", None)
        if not item["play_url"]:
            state = "no_link"
        elif old and (normalize_url(old.get("play_url")) != normalize_url(item["play_url"])
                      or (item.get("models") and item["models"] != old.get("models"))
                      or (item["priority"] and not verified_mower(old)
                          and not old.get("different_build_verified"))):
            state = "needs_recheck"
            item["existing_id"] = old["id"]
        elif item["id"] in known["ids"] or is_duplicate(item, [], known):
            state = "collected"
        elif item["id"] in pending["ids"] or is_duplicate(item, [], pending):
            state = "pending"
        elif is_duplicate(item, [], seen):
            reason = seen.get("urls", {}).get(normalize_url(item["play_url"]))
            state = "retry_media" if reason == "no_video" else "seen"
        else:
            state = "needs_review"
        item["status"] = state


def collect_maxblade(root: Path, fetch=None):
    report = {"status": "disabled", "sources": {}, "review": [], "instruction": REVIEW,
              "watch": {"title": WATCH, "video": WATCH_VIDEO, "state": "unknown", "matches": []}}
    try:
        cfg = load_json(root / "config/showcase_channels.json", {})
        if not cfg.get("maxblade"):
            return report
        get = fetch or _get
        cache = root / "data/maxblade_candidates.json"
        previous = load_json(cache, {"sources": {}})
        sources, warnings = {}, []
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        tasks = {"slopmaxing": lambda: _library(get), "opengame": lambda: parse_open(get(OPEN))}
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = {key: pool.submit(fn) for key, fn in tasks.items()}
            for k, job in jobs.items():
                try:
                    rows, ignored = job.result()
                    sources[k] = {"checked": now, "rows": rows, "other": ignored}
                except Exception as exc:
                    sources[k] = previous["sources"].get(k, {"rows": [], "other": 0})
                    warnings.append(k)
                    report["sources"][k] = {"error": type(exc).__name__}
        unique = {}
        for name, source in sources.items():
            _classify(source["rows"], root)
            report["sources"].setdefault(name, {}).update(
                games=len(source["rows"]), excluded=source["other"], last_success=source.get("checked"))
            for row in source["rows"]:
                unique.setdefault(_identity(row), dict(row, stale=name in warnings))
        rows = sorted(unique.values(), key=lambda r: (not r["priority"], r["id"]))
        matches = [r for r in rows if r["priority"]]
        review = [r for r in rows if r["status"] in ("needs_review", "retry_media", "needs_recheck") and not r["stale"]]
        state = "partial" if warnings else "ok"
        if len(warnings) == len(tasks):
            state = "error"
        watch_state = "incomplete" if warnings else "not_listed"
        if any(verified_mower(g) and g.get("status") == "active"
               for g in load_json(root / "data/games.json", [])):
            watch_state = "published"
        elif any(m["status"] != "collected" and not m["stale"] for m in matches):
            watch_state = "verify_now"
        report["watch"].update(state=watch_state, matches=matches)
        report.update(status=state, total=len(rows), review=review, needs_review=len(review),
                      collected=sum(r["status"] == "collected" for r in rows))
        if state != "error":
            save_json(cache, {"sources": sources, "watch": report["watch"], "updated_at": now})
    except Exception as exc:
        report.update(status="error", error=type(exc).__name__)
    return report
