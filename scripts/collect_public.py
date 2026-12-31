from __future__ import annotations

import concurrent.futures
import datetime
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
    "websim.com",
    "websim.ai",
    "devinarcade.com",
    "huggingface.co",
    "hf.space",
    "rosebud.ai",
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
    "redd.it",
    "imgur.com",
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
    fetch = fetcher or (lambda u: default_http_fetch(u, timeout=15))

    def _one_query(q: str) -> tuple[list[dict[str, Any]], list[str]]:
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
            return [], [f"github:{q}: {exc}"]

        out: list[dict[str, Any]] = []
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

            out.append(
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
        return out, []

    results: list[dict[str, Any]] = []
    errors: list[str] = []
    if fetcher is None and len(queries) > 3:
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            for items_q, errs_q in ex.map(_one_query, queries):
                results.extend(items_q)
                errors.extend(errs_q)
    else:
        for q in queries:
            items_q, errs_q = _one_query(q)
            results.extend(items_q)
            errors.extend(errs_q)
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
    fetch = fetcher or (lambda u: default_http_fetch(u, timeout=12))

    def _one_feed(cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
        name = cfg.get("name", "itch_rss")
        url = cfg.get("url", "")
        tag = str(cfg.get("tag") or "").strip()
        if not url:
            return [], []
        try:
            raw_xml = fetch(url)
            safe_xml = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", raw_xml)
            root = ET.fromstring(safe_xml.encode("utf-8", errors="ignore"))
        except Exception as exc:
            return [], [f"itch:{name}: {exc}"]

        out: list[dict[str, Any]] = []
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

            out.append(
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
            if len(out) >= limit_per_feed:
                break
        return out, []

    results: list[dict[str, Any]] = []
    errors: list[str] = []
    if fetcher is None and len(feed_configs) > 3:
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            for items_f, errs_f in ex.map(_one_feed, feed_configs):
                results.extend(items_f)
                errors.extend(errs_f)
    else:
        for cfg in feed_configs:
            items_f, errs_f = _one_feed(cfg)
            results.extend(items_f)
            errors.extend(errs_f)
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


def _extract_meta_content(raw_html: str, prop: str) -> str:
    if not raw_html:
        return ""
    patterns = (
        rf'<meta[^>]+(?:property|name)=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']+)["\']',
        rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{re.escape(prop)}["\']',
    )
    for pat in patterns:
        m = re.search(pat, raw_html, flags=re.I)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def _pick_best_patch_mp4(raw_html: str) -> str:
    cleaned = (raw_html or "").replace("\\/", "/")
    mp4s = list(dict.fromkeys(re.findall(r"https://cdn\.patch\.gg/[^\s\"'<>\\]+\.mp4(?:\?[^\s\"'<>\\]*)?", cleaned, flags=re.I)))
    if not mp4s:
        return ""
    for pref in ("/960.mp4", "/1280.mp4", "/640.mp4"):
        for u in mp4s:
            if pref in u.lower():
                return u
    return mp4s[0]


def collect_from_patch_gg(
    patch_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 25,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not patch_url:
        return [], []
    fetch = fetcher or default_http_fetch
    errors: list[str] = []
    try:
        raw_html = fetch(patch_url)
    except Exception as exc:
        return [], [f"patch_gg: {exc}"]

    matches = re.findall(r'(?:https?://(?:www\.)?patch\.gg)?(/games/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)', raw_html)
    unique_paths: list[str] = []
    seen_paths: set[str] = set()
    for path in matches:
        clean = path.rstrip("/")
        if clean in seen_paths:
            continue
        parts = clean.strip("/").split("/")
        if len(parts) != 3 or len(parts[2]) < 2:
            continue
        seen_paths.add(clean)
        unique_paths.append(clean)
        if len(unique_paths) >= limit:
            break

    def _enrich_one(path: str) -> dict[str, Any]:
        _, author_slug, slug_part = path.strip("/").split("/")
        play_url = f"https://patch.gg/{path.lstrip('/')}"
        pretty_title = " ".join(w.capitalize() for w in re.split(r"[-_]+", slug_part) if w) or slug_part
        title = pretty_title
        desc = f"AI browser game hosted on Patch.gg by @{author_slug}: {pretty_title}"
        video_url = ""
        image_url = ""
        try:
            g_html = fetch(play_url)
            og_title = _extract_meta_content(g_html, "og:title")
            if og_title:
                title = re.sub(r"\s*[|·-]\s*patch(\.gg)?\s*$", "", og_title, flags=re.I).strip() or title
            og_desc = _extract_meta_content(g_html, "og:description") or _extract_meta_content(g_html, "description")
            if og_desc:
                desc = og_desc
            image_url = normalize_url(_extract_meta_content(g_html, "og:image"))
            video_url = _pick_best_patch_mp4(g_html)
        except Exception:
            pass
        return {
            "title": title,
            "title_zh": "",
            "play_url": play_url,
            "repo_url": None,
            "post_url": play_url,
            "author": f"@{author_slug}",
            "author_url": f"https://patch.gg/@{author_slug}",
            "raw_text": f"{title} | {desc} | Patch.gg AI game"[:550],
            "readme_excerpt": "",
            "video_url": video_url,
            "image_url": image_url,
            "likes": 24,
            "stars": 0,
            "posted_at": "",
            "source_channel": "patch_gg",
            "extra_links": [],
            "models_hint": ["AI 辅助编程"],
        }

    if fetcher is None and len(unique_paths) > 3:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            results = list(ex.map(_enrich_one, unique_paths))
    else:
        results = [_enrich_one(p) for p in unique_paths]
    return results, errors


WEBSIM_SPAM_TOKENS = (
    "add whatever you comment",
    "adds your comments",
    "comment =",
    "comment adder",
    "ban user",
    "discord.gg/",
)


def _map_websim_model(raw_model: str) -> list[str]:
    low = (raw_model or "").lower()
    if not low:
        return ["AI 辅助编程"]
    if "gemini-3" in low or "gemini 3" in low:
        return ["Gemini 3"]
    if "gemini" in low:
        return ["Gemini"]
    if "opus-5.6" in low or "opus 5.6" in low:
        return ["Claude Opus 5.6"]
    if "fable" in low:
        return ["Claude Fable 5.2"]
    if "claude" in low or "sonnet" in low or "opus" in low:
        return ["Claude"]
    if "gpt-6.3" in low or "astra" in low:
        return ["GPT-6.3 Astra"]
    if "gpt" in low or "o1" in low or "o3" in low or "codex" in low:
        return ["GPT / Codex"]
    return ["AI 辅助编程"]


def collect_from_websim(
    feed_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 25,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not feed_url:
        return [], []
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    try:
        payload = json.loads(fetch(feed_url))
        rows = (payload.get("feed") or {}).get("data") or []
    except Exception as exc:
        return [], [f"websim: {exc}"]

    for it in rows:
        if not isinstance(it, dict):
            continue
        proj = it.get("project") or {}
        site = it.get("site") or {}
        pid = str(proj.get("id") or "").strip()
        title = str(proj.get("title") or site.get("title") or "").strip()
        desc = str(proj.get("description") or proj.get("generated_description") or "").strip()
        if not pid or not title:
            continue
        blob = f"{title} {desc}".lower()
        if any(bad in blob for bad in WEBSIM_SPAM_TOKENS):
            continue
        if not _looks_like_actual_game_repo(title, desc, []):
            continue

        link_rel = str(site.get("link_url") or f"/p/{pid}").strip()
        play_url = link_rel if link_rel.startswith(("http://", "https://")) else f"https://websim.com/{link_rel.lstrip('/')}"
        play_url = normalize_url(play_url)
        if not play_url:
            continue

        user = str((proj.get("created_by") or {}).get("username") or "").strip()
        vid_obj = proj.get("video")
        video_url = str(vid_obj.get("url") or "").strip() if isinstance(vid_obj, dict) else ""
        thumb_obj = proj.get("thumbnail")
        image_url = str(thumb_obj.get("url") or "").strip() if isinstance(thumb_obj, dict) else ""
        prompt_obj = site.get("prompt")
        prompt_txt = str(prompt_obj.get("text") or "").strip() if isinstance(prompt_obj, dict) else str(prompt_obj or "").strip()
        if any(bad in prompt_txt.lower() for bad in WEBSIM_SPAM_TOKENS):
            prompt_txt = ""
        model_raw = str(site.get("model") or "").strip()
        likes = int(it.get("likes") or (proj.get("stats") or {}).get("likes") or 0)
        posted_at = str(proj.get("created_at") or site.get("created_at") or "")[:10]

        raw_parts = [title]
        if desc:
            raw_parts.append(desc)
        if model_raw:
            raw_parts.append(f"Built on Websim with {model_raw}")
        else:
            raw_parts.append("Built on Websim AI")

        results.append(
            {
                "title": title,
                "title_zh": "",
                "play_url": play_url,
                "repo_url": None,
                "post_url": play_url,
                "author": f"@{user}" if user else "",
                "author_url": f"https://websim.com/@{user}" if user else "",
                "raw_text": " | ".join(raw_parts)[:550],
                "readme_excerpt": "",
                "prompt_excerpt": prompt_txt[:360],
                "video_url": video_url,
                "image_url": image_url,
                "likes": likes,
                "stars": 0,
                "posted_at": posted_at,
                "source_channel": "websim",
                "extra_links": [],
                "models_hint": _map_websim_model(model_raw),
            }
        )
        if len(results) >= limit:
            break

    return results, errors


def collect_from_devin_arcade(
    sitemap_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 25,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not sitemap_url:
        return [], []
    fetch = fetcher or default_http_fetch
    errors: list[str] = []
    try:
        raw_xml = fetch(sitemap_url)
    except Exception as exc:
        return [], [f"devin_arcade: {exc}"]

    locs = re.findall(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", raw_xml, flags=re.I)
    game_urls: list[str] = []
    seen_u: set[str] = set()
    for loc in locs:
        u = normalize_url(loc)
        if not u or "/g/" not in u or u in seen_u:
            continue
        seen_u.add(u)
        game_urls.append(u)
        if len(game_urls) >= limit:
            break

    def _enrich_one(play_url: str) -> dict[str, Any]:
        slug = play_url.rstrip("/").rsplit("/", 1)[-1]
        pretty_title = " ".join(w.capitalize() for w in re.split(r"[-_]+", slug) if w) or slug
        title = pretty_title
        desc = f"Playable browser game built with Devin AI on Devin Arcade: {pretty_title}"
        image_url = ""
        try:
            g_html = fetch(play_url)
            og_title = _extract_meta_content(g_html, "og:title")
            if og_title:
                title = re.sub(r":\s*play free online.*$", "", og_title, flags=re.I).strip()
                title = re.sub(r"\s*[·|]\s*Devin Arcade\s*$", "", title, flags=re.I).strip() or title
            og_desc = _extract_meta_content(g_html, "og:description") or _extract_meta_content(g_html, "description")
            if og_desc:
                desc = og_desc
            thumb_m = re.search(r"https://play\.devinarcade\.com/[^\s\"'<>]+thumbnail\.(?:png|webp|jpg)", g_html, flags=re.I)
            if thumb_m:
                image_url = thumb_m.group(0)
        except Exception:
            pass
        return {
            "title": title,
            "title_zh": "",
            "play_url": play_url,
            "repo_url": None,
            "post_url": play_url,
            "author": "@DevinArcade",
            "author_url": "https://devinarcade.com/",
            "raw_text": f"{title} | {desc} | Built with Devin AI"[:550],
            "readme_excerpt": "",
            "video_url": "",
            "image_url": image_url,
            "likes": 22,
            "stars": 0,
            "posted_at": "",
            "source_channel": "devin_arcade",
            "extra_links": [],
            "models_hint": ["Devin / AI Agent"],
        }

    if fetcher is None and len(game_urls) > 3:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            results = list(ex.map(_enrich_one, game_urls))
    else:
        results = [_enrich_one(u) for u in game_urls]
    return results, errors


def collect_from_hf_spaces(
    queries: list[str],
    fetcher: Callable[[str], str] | None = None,
    limit_per_query: int = 12,
) -> tuple[list[dict[str, Any]], list[str]]:
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_ids: set[str] = set()

    for raw_q in queries:
        q = str(raw_q or "").strip()
        if not q:
            continue
        sort_by = "lastModified" if ("3d" in q.lower() or "new" in q.lower() or "vibe" in q.lower()) else "likes"
        api_url = (
            f"https://huggingface.co/api/spaces"
            f"?search={urllib.parse.quote(q)}&sort={sort_by}&direction=-1&limit={limit_per_query}&full=true"
        )
        try:
            arr = json.loads(fetch(api_url))
            if not isinstance(arr, list):
                continue
        except Exception as exc:
            errors.append(f"hf_spaces:{q}: {exc}")
            continue

        for sp in arr:
            if not isinstance(sp, dict):
                continue
            sid = str(sp.get("id") or "").strip()
            if not sid or "/" not in sid or sid in seen_ids:
                continue
            if sp.get("private") or sp.get("sdk") != "static":
                continue
            card = sp.get("cardData") or {}
            title = str(card.get("title") or sid.split("/", 1)[1]).strip()
            desc = str(card.get("short_description") or "").strip()
            tags = [str(t) for t in (card.get("tags") or sp.get("tags") or [])]
            if not _looks_like_actual_game_repo(title, desc, tags):
                continue
            # Reject generic asset generators / pipelines / multi-feature utilities
            low_blob = f"{sid} {title} {desc}".lower()
            if any(bad in low_blob for bad in ("pipeline", "asset studio", "voiceclone", "sentiment", "whisper", "tts", "generator only")):
                continue

            seen_ids.add(sid)
            owner = sid.split("/", 1)[0]
            play_url = f"https://huggingface.co/spaces/{sid}"
            raw_text = f"{title} | {desc} | Hugging Face static HTML5 Space (tags: {', '.join(tags[:6])})".strip(" |")
            results.append(
                {
                    "title": title,
                    "title_zh": "",
                    "play_url": play_url,
                    "repo_url": None,
                    "post_url": f"{play_url}/tree/main",
                    "author": f"@{owner}",
                    "author_url": f"https://huggingface.co/{owner}",
                    "raw_text": raw_text[:550],
                    "readme_excerpt": "",
                    "video_url": "",
                    "image_url": "",
                    "likes": int(sp.get("likes") or 0),
                    "stars": 0,
                    "posted_at": str(sp.get("lastModified") or sp.get("createdAt") or "")[:10],
                    "source_channel": "hf_spaces",
                    "extra_links": [f"{play_url}/tree/main"],
                    "models_hint": ["AI 辅助编程"],
                }
            )

    return results, errors


def _extract_reddit_playable_url(post: dict[str, Any]) -> tuple[str, str | None]:
    raw_u = normalize_url(post.get("url"))
    selftext = str(post.get("selftext") or "")
    repo_url: str | None = extract_github_repo(raw_u) if raw_u else None

    def _is_direct_playable(u: str) -> bool:
        if not u:
            return False
        if re.search(r"\.(?:png|jpe?g|gif|webp|mp4|mov|webm)(?:\?|$)", u, flags=re.I):
            return False
        host = urllib.parse.urlparse(u).netloc.lower()
        if host in ("github.com", "www.github.com"):
            return False
        if any(host == bad or host.endswith("." + bad) for bad in NON_PLAYABLE_HOSTS):
            return False
        return "." in host

    play_url = raw_u if _is_direct_playable(raw_u) else ""

    text_urls = [normalize_url(m.rstrip(".,);:!*\"'")) for m in URL_RE.findall(selftext)]
    for u in text_urls:
        if not u:
            continue
        if not repo_url:
            r = extract_github_repo(u)
            if r:
                repo_url = r
        if not play_url and _is_direct_playable(u):
            host = urllib.parse.urlparse(u).netloc.lower()
            if any(host == h or host.endswith("." + h) for h in PLAYABLE_HOST_HINTS) or "game" in u.lower():
                play_url = u

    if not play_url and repo_url:
        # Allow open-source game repo posts if no separate hosted demo URL was pasted
        play_url = repo_url
    return play_url, repo_url


def collect_from_reddit(
    feeds: list[dict[str, Any]],
    fetcher: Callable[[str], str] | None = None,
    limit_per_feed: int = 15,
) -> tuple[list[dict[str, Any]], list[str]]:
    fetch = fetcher or (lambda u: default_http_fetch(u, timeout=8))

    def _one_feed(cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
        sub = str(cfg.get("subreddit") or "").strip().lstrip("r/")
        if not sub:
            return [], []
        q = str(cfg.get("query") or "").strip()
        api_url = (
            f"https://api.pullpush.io/reddit/search/submission/"
            f"?subreddit={urllib.parse.quote(sub)}&sort=desc&sort_type=created_utc&size={limit_per_feed}"
        )
        if q:
            api_url += f"&q={urllib.parse.quote(q)}"
        try:
            payload = json.loads(fetch(api_url))
            posts = payload.get("data") or []
        except Exception as exc:
            return [], [f"reddit:{sub}: {exc}"]

        out: list[dict[str, Any]] = []
        for p in posts:
            if not isinstance(p, dict):
                continue
            title = html.unescape(str(p.get("title") or "")).strip()
            selftext = html.unescape(str(p.get("selftext") or "")).strip()
            if not title or selftext in ("[removed]", "[deleted]"):
                continue
            if sub.lower() != "webgames" and not _looks_like_actual_game_repo(title, selftext, [sub]):
                continue

            play_url, repo_url = _extract_reddit_playable_url(p)
            if not play_url:
                continue

            media = p.get("secure_media") or p.get("media") or {}
            rv = media.get("reddit_video") if isinstance(media, dict) else None
            video_url = html.unescape(str(rv.get("fallback_url") or "")).strip() if isinstance(rv, dict) else ""

            permalink = str(p.get("permalink") or "").strip()
            post_url = f"https://www.reddit.com{permalink}" if permalink.startswith("/") else normalize_url(permalink)
            author = str(p.get("author") or "").strip()
            if author in ("[deleted]", "AutoModerator"):
                author = ""
            ts = p.get("created_utc")
            posted_at = ""
            if ts:
                try:
                    posted_at = datetime.datetime.fromtimestamp(float(ts), datetime.timezone.utc).strftime("%Y-%m-%d")
                except Exception:
                    posted_at = ""

            raw_text = f"{title} | {selftext[:350]} | Reddit r/{sub}".strip(" |")
            out.append(
                {
                    "title": title[:140],
                    "title_zh": "",
                    "play_url": play_url,
                    "repo_url": repo_url,
                    "post_url": post_url,
                    "author": f"@{author}" if author else "",
                    "author_url": f"https://www.reddit.com/user/{author}" if author else "",
                    "raw_text": raw_text[:600],
                    "readme_excerpt": "",
                    "video_url": video_url,
                    "image_url": "",
                    "likes": max(1, int(p.get("score") or 0)),
                    "stars": 0,
                    "posted_at": posted_at,
                    "source_channel": f"reddit:{sub}",
                    "extra_links": [],
                    "models_hint": [],
                }
            )
        return out, []

    results: list[dict[str, Any]] = []
    errors: list[str] = []
    if fetcher is None and len(feeds) > 2:
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            for items_r, errs_r in ex.map(_one_feed, feeds):
                results.extend(items_r)
                errors.extend(errs_r)
    else:
        for cfg in feeds:
            items_r, errs_r = _one_feed(cfg)
            results.extend(items_r)
            errors.extend(errs_r)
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
    patch_limit = 35 if bootstrap else 20
    websim_limit = 35 if bootstrap else 20
    devin_limit = 35 if bootstrap else 20
    hf_per_q = 15 if bootstrap else 10
    reddit_per_f = 20 if bootstrap else 12

    source_jobs: list[tuple[str, Callable[[], tuple[list[dict[str, Any]], list[str]]]]] = [
        ("cc0", lambda: collect_from_cc0_lists(sources_cfg.get("cc0_lists") or [], fetcher=fetcher, limit_per_list=cc0_limit)),
        ("github", lambda: collect_from_github_search(queries_cfg.get("github_queries") or [], fetcher=fetcher, per_query=gh_per_q)),
        ("show_hn", lambda: collect_from_show_hn(queries_cfg.get("show_hn_queries") or [], fetcher=fetcher, hits_per_query=hn_per_q, by_date=not bootstrap)),
        ("itch", lambda: collect_from_itch_rss(sources_cfg.get("itch_rss_feeds") or [], fetcher=fetcher, limit_per_feed=itch_limit)),
        ("spawn", lambda: collect_from_spawn(str(sources_cfg.get("spawn_url") or ""), fetcher=fetcher, limit=spawn_limit)),
        ("patch_gg", lambda: collect_from_patch_gg(str(sources_cfg.get("patch_url") or ""), fetcher=fetcher, limit=patch_limit)),
        ("websim", lambda: collect_from_websim(str(sources_cfg.get("websim_feed_url") or ""), fetcher=fetcher, limit=websim_limit)),
        ("devin_arcade", lambda: collect_from_devin_arcade(str(sources_cfg.get("devin_arcade_sitemap_url") or ""), fetcher=fetcher, limit=devin_limit)),
        ("hf_spaces", lambda: collect_from_hf_spaces(sources_cfg.get("hf_space_queries") or [], fetcher=fetcher, limit_per_query=hf_per_q)),
        ("reddit", lambda: collect_from_reddit(sources_cfg.get("reddit_feeds") or [], fetcher=fetcher, limit_per_feed=reddit_per_f)),
    ]

    results_map: dict[str, tuple[list[dict[str, Any]], list[str]]] = {}
    if fetcher is None:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(source_jobs)) as ex:
            fut_map = {ex.submit(fn): name for name, fn in source_jobs}
            for fut in concurrent.futures.as_completed(fut_map):
                name = fut_map[fut]
                try:
                    results_map[name] = fut.result()
                except Exception as exc:
                    results_map[name] = ([], [f"{name}: {exc}"])
    else:
        for name, fn in source_jobs:
            results_map[name] = fn()

    combined: list[dict[str, Any]] = []
    all_errors: list[str] = []
    for name, _ in source_jobs:
        items_s, errs_s = results_map.get(name, ([], []))
        combined.extend(items_s)
        all_errors.extend(errs_s)

    report = {
        "cc0_found": len(results_map["cc0"][0]),
        "github_found": len(results_map["github"][0]),
        "show_hn_found": len(results_map["show_hn"][0]),
        "itch_found": len(results_map["itch"][0]),
        "spawn_found": len(results_map["spawn"][0]),
        "patch_gg_found": len(results_map["patch_gg"][0]),
        "websim_found": len(results_map["websim"][0]),
        "devin_arcade_found": len(results_map["devin_arcade"][0]),
        "hf_spaces_found": len(results_map["hf_spaces"][0]),
        "reddit_found": len(results_map["reddit"][0]),
        "total_found": len(combined),
        "errors": all_errors,
    }
    return combined, report
