from __future__ import annotations

import email.utils
import html
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Callable

from scripts.common import extract_github_repo, normalize_url

GAME_SECTION_TOKENS = ("游戏", "game")
PLAYABLE_HOST_HINTS = (
    "github.io",
    "vercel.app",
    "netlify.app",
    "pages.dev",
    "itch.io",
    "patch.gg",
    "spawn.co",
    "remix.gg",
    "wavedash.com",
    "aigameshare.com",
    "usecrayon.ai",
    "claude.ai",
    "codepen.io",
    "js13kgames.com",
    "surge.sh",
    "fly.dev",
    "onrender.com",
)
NON_PLAYABLE_HOSTS = (
    "x.com",
    "twitter.com",
    "youtube.com",
    "youtu.be",
    "testflight.apple.com",
    "apps.apple.com",
    "play.google.com",
    "store.steampowered.com",
    "reddit.com",
    "news.ycombinator.com",
    "medium.com",
    "substack.com",
)
URL_RE = re.compile(r"https?://[^\s<>'\"`)\]]+")

_GH_TOKEN_CACHE: str | None = None


def _get_github_token() -> str:
    global _GH_TOKEN_CACHE
    if _GH_TOKEN_CACHE is not None:
        return _GH_TOKEN_CACHE
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not tok:
        try:
            r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0:
                tok = r.stdout.strip()
        except Exception:
            tok = ""
    _GH_TOKEN_CACHE = tok
    return tok


def default_http_fetch(url: str, timeout: int = 20) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ai-game-atlas/1.1"}
    if "api.github.com" in url:
        tok = _get_github_token()
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
        headers["Accept"] = "application/vnd.github+json"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        return raw.decode("utf-8", errors="ignore")


def _extract_repo_from_entry(play_url: str, extra_links: list[Any]) -> str | None:
    repo = extract_github_repo(play_url)
    if repo:
        return repo
    for item in extra_links or []:
        candidate = item.get("url") if isinstance(item, dict) else item
        repo = extract_github_repo(candidate)
        if repo:
            return repo
    return None


def _is_game_section(section: str) -> bool:
    low = (section or "").lower()
    return any(tok in low for tok in GAME_SECTION_TOKENS)


def collect_from_cc0_lists(
    list_configs: list[dict[str, Any]],
    fetcher: Callable[[str], str] | None = None,
    limit_per_list: int = 160,
) -> tuple[list[dict[str, Any]], list[str]]:
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []

    for cfg in list_configs:
        name = cfg.get("name", "cc0_list")
        url = cfg.get("url", "")
        model = cfg.get("model", "")
        if not url:
            continue
        try:
            raw = fetch(url)
            data = json.loads(raw)
            entries = data if isinstance(data, list) else data.get("works", [])
        except Exception as exc:
            errors.append(f"cc0:{name}: {exc}")
            continue

        count = 0
        for row in entries:
            if not isinstance(row, dict):
                continue
            if not _is_game_section(str(row.get("section") or row.get("category") or "")):
                continue
            play_url = normalize_url(row.get("url"))
            if not play_url:
                continue

            extra_links = row.get("extra_links") or []
            repo_url = _extract_repo_from_entry(play_url, extra_links)
            author_raw = str(row.get("author") or "").lstrip("@").strip()
            author = f"@{author_raw}" if author_raw else ""
            author_url = f"https://x.com/{author_raw}" if author_raw else ""

            videos = row.get("videos") or []
            video_url = ""
            if isinstance(videos, list) and videos:
                first_v = videos[0]
                if isinstance(first_v, dict):
                    video_url = str(first_v.get("url") or "")
                elif isinstance(first_v, str):
                    video_url = first_v

            desc_en = str(row.get("description") or "").strip()
            desc_zh = str(row.get("description_zh") or "").strip()
            raw_text = " | ".join(p for p in (desc_en, desc_zh) if p)

            raw_preview = str(row.get("preview") or "").strip()
            preview_gif_url = ""
            if raw_preview.startswith(("http://", "https://")):
                preview_gif_url = raw_preview
            elif raw_preview and "/data/" in url:
                repo_root_url = url.split("/data/", 1)[0].rstrip("/")
                preview_gif_url = f"{repo_root_url}/{raw_preview.lstrip('/')}"

            results.append(
                {
                    "title": str(row.get("title") or "").strip() or play_url,
                    "title_zh": str(row.get("title_zh") or "").strip(),
                    "play_url": play_url,
                    "repo_url": repo_url,
                    "post_url": normalize_url(row.get("post")),
                    "author": author,
                    "author_url": author_url,
                    "raw_text": raw_text,
                    "readme_excerpt": "",
                    "video_url": video_url,
                    "image_url": "",
                    "preview_gif_url": preview_gif_url,
                    "likes": int(row.get("likes") or 0),
                    "stars": 0,
                    "posted_at": str(row.get("added") or "")[:10],
                    "source_channel": f"cc0:{name}",
                    "extra_links": [
                        (x.get("url") if isinstance(x, dict) else str(x))
                        for x in extra_links
                        if x
                    ],
                    "models_hint": [model] if model else [],
                }
            )
            count += 1
            if count >= limit_per_list:
                break

    return results, errors


def _looks_playable_homepage(url: str) -> bool:
    norm = normalize_url(url)
    if not norm:
        return False
    host = urllib.parse.urlparse(norm).netloc.lower()
    if host in ("github.com", "www.github.com") or any(host == h or host.endswith("." + h) for h in NON_PLAYABLE_HOSTS):
        return False
    if any(host == h or host.endswith("." + h) for h in PLAYABLE_HOST_HINTS):
        return True
    return "." in host


NON_GAME_REPO_TOKENS = (
    "awesome-",
    "mcp-server",
    "agent-skill",
    "skills",
    "plugins",
    "new-grad",
    "curated list",
    "prompt directory",
    "tutorials",
    "spec-driven",
    "penumbra",
    "ffxiv",
    "game-engine",
    "game engine",
    "character-database",
    "3d-assets",
    "framework",
    "benchmark",
    "archive for all",
)
GAME_SIGNAL_TOKENS = (
    "game",
    "shooter",
    "fps",
    "rpg",
    "puzzle",
    "racing",
    "rally",
    "arcade",
    "platformer",
    "roguelike",
    "roguelite",
    "metroidvania",
    "sandbox",
    "curling",
    "flight sim",
    "simulator",
    "playable",
    "runner",
    "mmo",
    "arena",
    "dungeon",
    "js13k",
    "tetris",
    "chess",
    "mahjong",
    "tower defense",
    "游戏",
    "小游戏",
)


def _looks_like_actual_game_repo(name: str, description: str, topics: list[str]) -> bool:
    blob = f"{name} {description} {' '.join(topics)}".lower()
    if any(bad in blob for bad in NON_GAME_REPO_TOKENS):
        return False
    return any(sig in blob for sig in GAME_SIGNAL_TOKENS)


def collect_from_github_search(
    queries: list[str],
    fetcher: Callable[[str], str] | None = None,
    per_query: int = 15,
) -> tuple[list[dict[str, Any]], list[str]]:
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []

    for q in queries:
        encoded = urllib.parse.quote(q)
        sort = "stars" if ("js13k" in q or "stars:>" in q) else "updated"
        api_url = (
            f"https://api.github.com/search/repositories"
            f"?q={encoded}&sort={sort}&order=desc&per_page={per_query}"
        )
        try:
            payload = json.loads(fetch(api_url))
            items = payload.get("items", [])
        except Exception as exc:
            errors.append(f"github:{q}: {exc}")
            continue

        for repo in items:
            if not isinstance(repo, dict):
                continue
            homepage = str(repo.get("homepage") or "").strip()
            if homepage and not homepage.startswith(("http://", "https://")):
                homepage = "https://" + homepage
            if not _looks_playable_homepage(homepage):
                continue
            play_url = normalize_url(homepage)
            repo_url = extract_github_repo(repo.get("html_url"))
            if not play_url or not repo_url:
                continue

            owner = repo.get("owner") or {}
            login = str(owner.get("login") or "").strip()
            topics = repo.get("topics") or []
            desc = str(repo.get("description") or "").strip()
            repo_name = str(repo.get("name") or repo.get("full_name") or "").strip()
            if not _looks_like_actual_game_repo(repo_name, desc, [str(t) for t in topics]):
                continue
            raw_text = desc
            if topics:
                raw_text = f"{desc} | topics: {', '.join(topics)}" if desc else f"topics: {', '.join(topics)}"

            results.append(
                {
                    "title": repo_name,
                    "title_zh": "",
                    "play_url": play_url,
                    "repo_url": repo_url,
                    "post_url": "",
                    "author": f"@{login}" if login else "",
                    "author_url": str(owner.get("html_url") or ""),
                    "raw_text": raw_text,
                    "readme_excerpt": "",
                    "video_url": "",
                    "image_url": "",
                    "likes": 0,
                    "stars": int(repo.get("stargazers_count") or 0),
                    "posted_at": str(repo.get("pushed_at") or "")[:10],
                    "source_channel": "github_search",
                    "extra_links": [],
                    "models_hint": [],
                }
            )

    return results, errors


def collect_from_show_hn(
    queries: list[str],
    fetcher: Callable[[str], str] | None = None,
    hits_per_query: int = 12,
    by_date: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    endpoint = "search_by_date" if by_date else "search"

    for q in queries:
        api_url = (
            f"https://hn.algolia.com/api/v1/{endpoint}"
            f"?tags=show_hn&query={urllib.parse.quote(q)}&hitsPerPage={hits_per_query}"
        )
        try:
            payload = json.loads(fetch(api_url))
            hits = payload.get("hits", [])
        except Exception as exc:
            errors.append(f"show_hn:{q}: {exc}")
            continue

        for h in hits:
            if not isinstance(h, dict):
                continue
            raw_url = normalize_url(h.get("url"))
            if not raw_url:
                continue
            title = str(h.get("title") or "").strip()
            clean_title = re.sub(r"^Show HN:\s*", "", title, flags=re.I).strip()
            story_text = html.unescape(re.sub(r"<[^>]+>", " ", str(h.get("story_text") or ""))).strip()
            if not _looks_like_actual_game_repo(clean_title, story_text, []):
                continue

            host = urllib.parse.urlparse(raw_url).netloc.lower()
            if any(host == bad or host.endswith("." + bad) for bad in NON_PLAYABLE_HOSTS):
                continue

            repo_url = extract_github_repo(raw_url)
            if not repo_url and story_text:
                for u in URL_RE.findall(story_text):
                    r = extract_github_repo(u)
                    if r:
                        repo_url = r
                        break

            obj_id = str(h.get("objectID") or "").strip()
            post_url = f"https://news.ycombinator.com/item?id={obj_id}" if obj_id else ""
            author = str(h.get("author") or "").strip()
            raw_text = f"{clean_title} | {story_text}".strip(" |")

            results.append(
                {
                    "title": clean_title,
                    "title_zh": "",
                    "play_url": raw_url,
                    "repo_url": repo_url,
                    "post_url": post_url,
                    "author": f"@{author}" if author else "",
                    "author_url": f"https://news.ycombinator.com/user?id={author}" if author else "",
                    "raw_text": raw_text[:600],
                    "readme_excerpt": "",
                    "video_url": "",
                    "image_url": "",
                    "likes": int(h.get("points") or 0),
                    "stars": 0,
                    "posted_at": str(h.get("created_at") or "")[:10],
                    "source_channel": "show_hn",
                    "extra_links": [],
                    "models_hint": [],
                }
            )

    return results, errors


def _parse_rss_date(raw_date: str) -> str:
    if not raw_date:
        return ""
    try:
        dt = email.utils.parsedate_to_datetime(raw_date)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return raw_date[:10]


def collect_from_itch_rss(
    feed_configs: list[dict[str, Any]],
    fetcher: Callable[[str], str] | None = None,
    limit_per_feed: int = 25,
) -> tuple[list[dict[str, Any]], list[str]]:
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []

    for cfg in feed_configs:
        name = cfg.get("name", "itch_rss")
        url = cfg.get("url", "")
        tag = str(cfg.get("tag") or "").strip()
        if not url:
            continue
        try:
            raw_xml = fetch(url)
            # Strip illegal XML control chars or stray surrogates safely
            safe_xml = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", raw_xml)
            root = ET.fromstring(safe_xml.encode("utf-8", errors="ignore"))
        except Exception as exc:
            errors.append(f"itch:{name}: {exc}")
            continue

        count = 0
        for item in root.findall(".//item"):
            link = normalize_url(item.findtext("link"))
            if not link:
                continue
            plain_title = (item.findtext("plainTitle") or "").strip()
            full_title = (item.findtext("title") or "").strip()
            title = plain_title or re.sub(r"\s*\[[^\]]+\]", "", full_title).strip()
            desc_raw = item.findtext("description") or ""
            desc = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", desc_raw))).strip()
            image_url = normalize_url(item.findtext("imageurl"))
            pub_date = _parse_rss_date((item.findtext("pubDate") or "").strip())

            host = urllib.parse.urlparse(link).netloc.lower()
            author_slug = host.split(".")[0] if host.endswith(".itch.io") else ""
            raw_text = f"{full_title} | {desc} | itch.io tag:{tag}".strip(" |")

            results.append(
                {
                    "title": title or link,
                    "title_zh": "",
                    "play_url": link,
                    "repo_url": None,
                    "post_url": link,
                    "author": f"@{author_slug}" if author_slug else "",
                    "author_url": f"https://{author_slug}.itch.io" if author_slug else "",
                    "raw_text": raw_text[:500],
                    "readme_excerpt": "",
                    "video_url": "",
                    "image_url": image_url,
                    "likes": 25 if tag in ("open-source", "js13k") else 18,
                    "stars": 0,
                    "posted_at": pub_date,
                    "source_channel": f"itch:{tag or name}",
                    "extra_links": [],
                    "models_hint": ["AI 辅助编程"] if "ai" in tag else ["独立代码游戏"],
                }
            )
            count += 1
            if count >= limit_per_feed:
                break

    return results, errors


def collect_from_spawn(
    spawn_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 30,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not spawn_url:
        return [], []
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []

    try:
        raw_html = fetch(spawn_url)
    except Exception as exc:
        return [], [f"spawn: {exc}"]

    matches = re.findall(r"(?:https?://(?:www\.)?spawn\.co)?(/@[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)", raw_html)
    seen_paths: set[str] = set()
    for path in matches:
        if path in seen_paths:
            continue
        seen_paths.add(path)
        parts = path.strip("/").split("/")
        if len(parts) != 2:
            continue
        author_part, slug_part = parts[0], parts[1]
        if len(slug_part) < 3 or slug_part.lower() in ("followers", "following", "likes", "profile"):
            continue
        pretty_title = " ".join(w.capitalize() for w in re.split(r"[-_]+", slug_part) if w)
        play_url = f"https://www.spawn.co/{author_part}/{slug_part}"
        results.append(
            {
                "title": pretty_title or slug_part,
                "title_zh": "",
                "play_url": play_url,
                "repo_url": None,
                "post_url": play_url,
                "author": author_part,
                "author_url": f"https://www.spawn.co/{author_part}",
                "raw_text": f"AI browser game hosted on Spawn.co by {author_part}: {pretty_title}",
                "readme_excerpt": "",
                "video_url": "",
                "image_url": "",
                "likes": 20,
                "stars": 0,
                "posted_at": "",
                "source_channel": "spawn",
                "extra_links": [],
                "models_hint": ["AI 辅助编程"],
            }
        )
        if len(results) >= limit:
            break

    return results, errors


def collect_public_candidates(
    sources_cfg: dict[str, Any],
    queries_cfg: dict[str, Any],
    bootstrap: bool = False,
    fetcher: Callable[[str], str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cc0_limit = 200 if bootstrap else 80
    gh_per_q = 20 if bootstrap else 10
    hn_per_q = 15 if bootstrap else 8
    itch_limit = 20 if bootstrap else 10
    spawn_limit = 30 if bootstrap else 15

    cc0_items, cc0_errs = collect_from_cc0_lists(
        sources_cfg.get("cc0_lists") or [],
        fetcher=fetcher,
        limit_per_list=cc0_limit,
    )
    gh_items, gh_errs = collect_from_github_search(
        queries_cfg.get("github_queries") or [],
        fetcher=fetcher,
        per_query=gh_per_q,
    )
    hn_items, hn_errs = collect_from_show_hn(
        queries_cfg.get("show_hn_queries") or [],
        fetcher=fetcher,
        hits_per_query=hn_per_q,
        by_date=not bootstrap,
    )
    itch_items, itch_errs = collect_from_itch_rss(
        sources_cfg.get("itch_rss_feeds") or [],
        fetcher=fetcher,
        limit_per_feed=itch_limit,
    )
    spawn_items, spawn_errs = collect_from_spawn(
        str(sources_cfg.get("spawn_url") or ""),
        fetcher=fetcher,
        limit=spawn_limit,
    )

    combined = cc0_items + gh_items + hn_items + itch_items + spawn_items
    report = {
        "cc0_found": len(cc0_items),
        "github_found": len(gh_items),
        "show_hn_found": len(hn_items),
        "itch_found": len(itch_items),
        "spawn_found": len(spawn_items),
        "total_found": len(combined),
        "errors": cc0_errs + gh_errs + hn_errs + itch_errs + spawn_errs,
    }
    return combined, report
