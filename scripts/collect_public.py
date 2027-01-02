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
    "opengame.io",
    "chatgpt.site",
    "arena.site",
    "ai.studio",
    "worldengine.space",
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


def _post_json_fetch(url: str, payload: dict[str, Any], timeout: int = 20) -> str:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": "ai-game-atlas/1.0 (+https://github.com/ai-game-atlas)",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _parse_mcp_tool_json(raw: str) -> dict[str, Any]:
    text = str(raw or "").strip()
    if text.startswith("event:") or "\ndata:" in text:
        for line in text.splitlines():
            if line.startswith("data:"):
                candidate = line[5:].strip()
                if candidate.startswith("{"):
                    text = candidate
                    break
    obj = json.loads(text)
    if isinstance(obj, dict) and isinstance(obj.get("games"), list):
        return obj
    if isinstance(obj, dict) and isinstance(obj.get("result"), dict):
        content = obj["result"].get("content") or []
        if content and isinstance(content[0], dict) and content[0].get("text"):
            inner = json.loads(str(content[0]["text"]))
            if isinstance(inner, dict):
                return inner
    return {}


def collect_from_astra_games(
    mcp_url: str,
    fetcher: Callable[[str], str] | None = None,
    post_fetcher: Callable[[str, dict[str, Any]], str] | None = None,
    limit: int = 60,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not mcp_url:
        return [], []
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_urls: set[str] = set()
    sorts = ("newest", "rising", "top") if limit > 80 else ("newest", "rising")

    for idx, sort_mode in enumerate(sorts, 1):
        if len(results) >= limit:
            break
        rpc_body = {
            "jsonrpc": "2.0",
            "id": idx,
            "method": "tools/call",
            "params": {"name": "list_games", "arguments": {"sort": sort_mode}},
        }
        try:
            if post_fetcher is not None:
                raw = post_fetcher(mcp_url, rpc_body)
            elif fetcher is not None:
                raw = fetcher(f"{mcp_url}?sort={sort_mode}")
            else:
                raw = _post_json_fetch(mcp_url, rpc_body)
            data = _parse_mcp_tool_json(raw)
        except Exception as exc:
            errors.append(f"astra_games:{sort_mode}: {exc}")
            continue

        for g in data.get("games") or []:
            if len(results) >= limit:
                break
            if not isinstance(g, dict):
                continue
            if str(g.get("kind") or "game").lower() != "game":
                continue
            play_url = normalize_url(g.get("play_url"))
            if not play_url or play_url in seen_urls:
                continue
            seen_urls.add(play_url)
            repo_url = extract_github_repo(g.get("source_url")) or extract_github_repo(play_url)
            page_url = normalize_url(g.get("page_url"))
            x_post_url = normalize_url(g.get("x_post_url"))
            post_url = x_post_url or page_url
            extra_links = [page_url] if (x_post_url and page_url and page_url != x_post_url) else []
            maker = str(g.get("maker") or "").strip()
            author = maker if (not maker or maker.startswith("@")) else f"@{maker}"
            author_url = f"https://x.com/{author.lstrip('@')}" if (maker.startswith("@") and " " not in maker) else page_url
            has_prompt = bool(g.get("has_prompt"))
            parts = [
                str(g.get("title") or "").strip(),
                "Astra Games (YC) browser game",
                "prompt available" if has_prompt else "",
                f"page: {page_url}" if page_url else "",
            ]
            results.append(
                {
                    "title": str(g.get("title") or "").strip() or play_url,
                    "title_zh": "",
                    "play_url": play_url,
                    "repo_url": repo_url,
                    "post_url": post_url,
                    "author": author,
                    "author_url": author_url,
                    "raw_text": " | ".join(p for p in parts if p),
                    "video_url": "",
                    "image_url": str(g.get("thumbnail_url") or "").strip(),
                    "likes": int(g.get("likes") or 0),
                    "stars": 0,
                    "posted_at": "",
                    "source_channel": "astra_games",
                    "extra_links": extra_links,
                    "models_hint": ["GPT-6.3 Astra"],
                }
            )
    return results, errors


def _normalize_frontier_model(raw: str) -> str:
    slug = str(raw or "").strip().lower()
    if not slug:
        return "AI 辅助编程"
    known = {
        "claude-opus-5.5": "Claude Opus 5.5",
        "claude-opus-5.6": "Claude Opus 5.6",
        "claude-fable-5.2": "Claude Fable 5.2",
        "claude-sonnet-5.5": "Claude Sonnet 5.5",
        "claude-haiku-5.5": "Claude Haiku 5.5",
        "gpt-6.3-astra": "GPT-6.3 Astra",
        "gpt-6.2-astra": "GPT-6.2 Astra",
        "gpt-6-astra": "GPT-6 Astra",
        "grok-5": "Grok 5",
        "grok-4.7": "Grok 4.7",
        "gemini-4-neon": "Gemini 4 Neon",
        "gemini-4-helium": "Gemini 4 Helium",
        "gemini-4-carbon": "Gemini 4 Carbon",
        "gemini-4-hydrogen": "Gemini 4 Hydrogen",
        "gemini-4-argon": "Gemini 4 Argon",
    }
    if slug in known:
        return known[slug]
    tokens = []
    for part in re.split(r"[-_\s]+", slug):
        if part == "gpt":
            tokens.append("GPT")
        elif part == "glm":
            tokens.append("GLM")
        elif part in ("ai", "llm"):
            tokens.append(part.upper())
        else:
            tokens.append(part.capitalize())
    return " ".join(tokens)


def collect_from_frontier_games(
    yaml_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 250,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not yaml_url:
        return [], []
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    try:
        import yaml

        raw = fetch(yaml_url)
        rows = yaml.safe_load(raw) or []
    except Exception as exc:
        return [], [f"frontier_games: {exc}"]

    if not isinstance(rows, list):
        return [], ["frontier_games: unexpected YAML root type"]

    playable_rows = [
        r for r in rows
        if isinstance(r, dict) and str(r.get("tier") or "").strip().lower() == "play" and r.get("play_url")
    ]
    playable_rows.sort(
        key=lambda r: (str(r.get("date") or r.get("added") or ""), int(r.get("post_likes") or 0)),
        reverse=True,
    )

    seen_urls: set[str] = set()
    for row in playable_rows:
        if len(results) >= limit:
            break
        play_url = normalize_url(row.get("play_url"))
        if not play_url or play_url in seen_urls:
            continue
        seen_urls.add(play_url)
        repo_url = extract_github_repo(row.get("repo_url")) or extract_github_repo(play_url)
        post_url = normalize_url(row.get("post_url") or row.get("credits_url") or "")
        prompt_url = normalize_url(row.get("prompt_url") or "")
        extra_links = [prompt_url] if (prompt_url and prompt_url not in (play_url, repo_url, post_url)) else []
        handle = str(row.get("creator_handle") or row.get("creator_name") or "").strip()
        author = handle if (not handle or handle.startswith("@")) else f"@{handle}"
        author_url = f"https://x.com/{author.lstrip('@')}" if (author and " " not in author) else ""
        post_video = str(row.get("post_video") or "").strip()
        video_url = post_video if ".mp4" in post_video.lower() else ""
        model_label = _normalize_frontier_model(str(row.get("model") or ""))
        parts = [
            str(row.get("description") or "").strip(),
            f"Controls: {row['controls']}" if row.get("controls") else "",
            str(row.get("model_evidence") or "").strip(),
            f"Engine: {row['engine']}" if row.get("engine") else "",
            f"Genre: {row['genre']}" if row.get("genre") else "",
            f"Prompt: {prompt_url}" if prompt_url else "",
        ]
        results.append(
            {
                "title": str(row.get("title") or "").strip() or play_url,
                "title_zh": "",
                "play_url": play_url,
                "repo_url": repo_url,
                "post_url": post_url,
                "author": author,
                "author_url": author_url,
                "raw_text": " | ".join(p for p in parts if p),
                "video_url": video_url,
                "image_url": "",
                "likes": int(row.get("post_likes") or 0),
                "stars": 0,
                "posted_at": str(row.get("date") or row.get("added") or "")[:10],
                "source_channel": "frontier_games",
                "extra_links": extra_links,
                "models_hint": [model_label],
            }
        )
    return results, errors


def _extract_models_from_text(text: str) -> list[str]:
    low = str(text or "").lower()
    found: list[str] = []
    checks = [
        ("claude", "Claude"),
        ("gpt", "GPT / Codex"),
        ("codex", "GPT / Codex"),
        ("chatgpt", "GPT / Codex"),
        ("astra", "GPT-6.3 Astra"),
        ("gemini", "Gemini"),
        ("grok", "Grok"),
        ("cursor", "Cursor"),
        ("antigravity", "Antigravity"),
    ]
    for tok, label in checks:
        if tok in low and label not in found:
            found.append(label)
    return found or ["AI 辅助编程"]


def collect_from_vibejam(
    json_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 1500,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not json_url:
        return [], []
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    try:
        rows = json.loads(fetch(json_url))
    except Exception as exc:
        return [], [f"vibejam: {exc}"]

    if not isinstance(rows, list):
        return [], ["vibejam: unexpected JSON root type"]

    valid_rows = [
        r for r in rows
        if isinstance(r, dict)
        and r.get("is_up") is True
        and str(r.get("ai_written") or "").strip().lower() == "yes"
        and str(r.get("free_web_accessible") or "").strip().lower() == "yes"
        and r.get("game_url")
    ]
    valid_rows.sort(
        key=lambda r: (bool(str(r.get("made_with") or "").strip()), str(r.get("timestamp") or "")),
        reverse=True,
    )

    seen_urls: set[str] = set()
    for row in valid_rows:
        if len(results) >= limit:
            break
        play_url = normalize_url(row.get("game_url"))
        if not play_url or play_url in seen_urls:
            continue
        seen_urls.add(play_url)
        repo_url = extract_github_repo(play_url)
        raw_handle = str(row.get("x_username") or "").strip().lstrip("@")
        clean_handle = re.sub(r"[^A-Za-z0-9_]", "", raw_handle)
        author = f"@{clean_handle}" if clean_handle else ""
        author_url = f"https://x.com/{clean_handle}" if clean_handle else ""
        made_with = str(row.get("made_with") or "").strip()
        engine = str(row.get("engine") or "").strip()
        parts = [
            str(row.get("pitch") or "").strip(),
            f"Inspiration: {row['inspiration']}" if row.get("inspiration") else "",
            f"Made with: {made_with}" if made_with else "",
            f"Engine: {engine}" if engine else "",
            f"Genre: {row['genre']}" if row.get("genre") else "",
            "Vibe Jam competition entry",
        ]
        results.append(
            {
                "title": str(row.get("game_name") or "").strip() or play_url,
                "title_zh": "",
                "play_url": play_url,
                "repo_url": repo_url,
                "post_url": author_url,
                "author": author,
                "author_url": author_url,
                "raw_text": " | ".join(p for p in parts if p),
                "video_url": "",
                "image_url": "",
                "likes": 0,
                "stars": 0,
                "posted_at": str(row.get("timestamp") or "")[:10],
                "source_channel": "vibejam",
                "extra_links": [],
                "models_hint": _extract_models_from_text(made_with),
            }
        )
    return results, []


def collect_from_opengame(
    opengame_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 140,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not opengame_url:
        return [], []
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    try:
        raw = fetch(opengame_url)
    except Exception as exc:
        return [], [f"opengame: {exc}"]

    base = opengame_url.rstrip("/")
    seen_urls: set[str] = set()

    # Pass 1: Grid game cards (<a class="og-case" ... href="/@user/slug">...</a>)
    for m in re.finditer(r'<a\b[^>]*class="[^"]*og-case[^"]*"[^>]*>.*?</a>', raw, flags=re.S | re.I):
        if len(results) >= limit:
            break
        block = m.group(0)
        hm = re.search(r'href="(/@([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+))"', block)
        if not hm:
            continue
        rel_path, user, slug = hm.group(1), hm.group(2), hm.group(3)
        # Max Blade has its own dedicated verified creator pipeline (specs/maxblade.md)
        if user.lower() == "maxblade":
            continue
        play_url = normalize_url(f"{base}{rel_path}")
        if not play_url or play_url in seen_urls:
            continue
        seen_urls.add(play_url)
        tm = re.search(r'data-admin-title="([^"]+)"', block)
        title = html.unescape(tm.group(1)).strip() if tm else slug.replace("-", " ").title()
        cm = re.search(r'data-clip="(https://[^"]+\.mp4[^"]*)"', block)
        video_url = html.unescape(cm.group(1)).strip() if cm else ""
        im = re.search(r'/_next/image\?url=([^&"\s]+)', block)
        image_url = urllib.parse.unquote(im.group(1)) if im else ""
        bm = re.search(r'<span[^>]*class="[^"]*og-badge__label[^"]*"[^>]*>([^<]+)</span>', block)
        badge = html.unescape(bm.group(1)).strip() if bm else ""
        parts = [f"OpenGame browser game by @{user}: {title}", f"Genre: {badge}" if badge else ""]
        results.append(
            {
                "title": title,
                "title_zh": "",
                "play_url": play_url,
                "repo_url": None,
                "post_url": play_url,
                "author": f"@{user}",
                "author_url": f"{base}/@{user}",
                "raw_text": " | ".join(p for p in parts if p),
                "video_url": video_url,
                "image_url": image_url,
                "likes": 20,
                "stars": 0,
                "posted_at": "",
                "source_channel": "opengame",
                "extra_links": [],
                "models_hint": ["AI 辅助编程"],
            }
        )

    # Pass 2: Spotlight hero entries embedded in Next.js RSC payload
    unescaped = raw.replace('\\"', '"')
    for m in re.finditer(r'"href":"(/@([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+))"[^}]{0,220}?"title":"([^"]+)"', unescaped):
        if len(results) >= limit:
            break
        rel_path, user, slug, raw_title = m.group(1), m.group(2), m.group(3), m.group(4)
        if user.lower() == "maxblade":
            continue
        play_url = normalize_url(f"{base}{rel_path}")
        if not play_url or play_url in seen_urls:
            continue
        seen_urls.add(play_url)
        window = unescaped[max(0, m.start() - 500) : m.end() + 400]
        vm = re.search(r'(https://media\.opengamesandbox\.com/[^"\s\\]+\.mp4)', window)
        pm = re.search(r'(https://media\.opengamesandbox\.com/[^"\s\\]+poster[^"\s\\]*\.jpg)', window)
        plays_m = re.search(r'"plays":(\d+)', window)
        plays_cnt = int(plays_m.group(1)) if plays_m else 0
        title = html.unescape(raw_title).strip() or slug.replace("-", " ").title()
        results.append(
            {
                "title": title,
                "title_zh": "",
                "play_url": play_url,
                "repo_url": None,
                "post_url": play_url,
                "author": f"@{user}",
                "author_url": f"{base}/@{user}",
                "raw_text": f"OpenGame featured browser game by @{user}: {title}" + (f" ({plays_cnt} plays)" if plays_cnt else ""),
                "video_url": vm.group(1) if vm else "",
                "image_url": pm.group(1) if pm else "",
                "likes": max(20, min(5000, plays_cnt // 10)) if plays_cnt else 20,
                "stars": 0,
                "posted_at": "",
                "source_channel": "opengame",
                "extra_links": [],
                "models_hint": ["AI 辅助编程"],
            }
        )
    return results, []


def collect_from_roamhere(
    news_url: str,
    fetcher: Callable[[str], str] | None = None,
    limit: int = 200,
) -> tuple[list[dict[str, Any]], list[str]]:
    if not news_url:
        return [], []
    fetch = fetcher or default_http_fetch
    results: list[dict[str, Any]] = []
    try:
        raw = fetch(news_url)
    except Exception as exc:
        return [], [f"roamhere: {exc}"]

    seen_urls: set[str] = set()
    for m in re.finditer(r'<li\s+class="story[^"]*"[^>]*>.*?</li>', raw, flags=re.S | re.I):
        if len(results) >= limit:
            break
        block = m.group(0)
        em = (
            re.search(r'<a\b[^>]*class="[^"]*\benter\b[^"]*"[^>]*href="(https?://[^"]+)"', block, flags=re.I)
            or re.search(r'<a\b[^>]*href="(https?://[^"]+)"[^>]*class="[^"]*\benter\b[^"]*"', block, flags=re.I)
        )
        if not em:
            continue
        play_url = normalize_url(html.unescape(em.group(1)))
        if not play_url or play_url in seen_urls:
            continue
        seen_urls.add(play_url)

        h3_m = re.search(r"<h3>(.*?)</h3>", block, flags=re.S | re.I)
        headline = html.unescape(re.sub(r"<[^>]+>", "", h3_m.group(1))).strip() if h3_m else ""
        from_m = re.search(r'<p\s+class="from">(.*?)</p>', block, flags=re.S | re.I)
        from_html = from_m.group(1) if from_m else ""
        from_plain = html.unescape(re.sub(r"<[^>]+>", "", from_html)).strip()
        title = from_plain.split("·")[0].strip() if "·" in from_plain else (headline or play_url)
        if not title:
            title = headline or play_url

        xm = re.search(r'href="(https?://(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/\d+[^"]*)"', block, flags=re.I)
        post_url = normalize_url(html.unescape(xm.group(1))) if xm else news_url
        author = f"@{xm.group(2)}" if xm else ""
        author_url = f"https://x.com/{xm.group(2)}" if xm else ""

        tm = re.search(r'<time\s+datetime="(\d{4}-\d{2}-\d{2})"', block, flags=re.I)
        posted_at = tm.group(1) if tm else ""

        im = re.search(r'<img\b[^>]*src="([^"]+)"', block, flags=re.I)
        image_url = urllib.parse.urljoin(news_url, html.unescape(im.group(1))) if im else ""

        place_m = re.search(r'<p\s+class="when">.*?<b>(.*?)</b>', block, flags=re.S | re.I)
        place = html.unescape(re.sub(r"<[^>]+>", "", place_m.group(1))).strip() if place_m else ""
        desc_m = re.search(r"</h3>\s*<p>(.*?)</p>", block, flags=re.S | re.I)
        desc = html.unescape(re.sub(r"<[^>]+>", "", desc_m.group(1))).strip() if desc_m else ""

        parts = [headline, desc, f"Place: {place}" if place else "", "Roam Here open-world browser game"]
        results.append(
            {
                "title": title,
                "title_zh": "",
                "play_url": play_url,
                "repo_url": extract_github_repo(play_url),
                "post_url": post_url,
                "author": author,
                "author_url": author_url,
                "raw_text": " | ".join(p for p in parts if p),
                "video_url": "",
                "image_url": image_url,
                "likes": 15,
                "stars": 0,
                "posted_at": posted_at,
                "source_channel": "roamhere",
                "extra_links": [],
                "models_hint": ["AI 辅助编程"],
            }
        )
    return results, []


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
    astra_limit = 120 if bootstrap else 60
    frontier_limit = 385 if bootstrap else 250
    vibejam_limit = 1500 if bootstrap else 1500
    opengame_limit = 160 if bootstrap else 140
    roamhere_limit = 250 if bootstrap else 200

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
        ("astra_games", lambda: collect_from_astra_games(str(sources_cfg.get("astra_games_mcp_url") or ""), fetcher=fetcher, limit=astra_limit)),
        ("frontier_games", lambda: collect_from_frontier_games(str(sources_cfg.get("frontier_games_yaml_url") or ""), fetcher=fetcher, limit=frontier_limit)),
        ("vibejam", lambda: collect_from_vibejam(str(sources_cfg.get("vibejam_json_url") or ""), fetcher=fetcher, limit=vibejam_limit)),
        ("opengame", lambda: collect_from_opengame(str(sources_cfg.get("opengame_url") or ""), fetcher=fetcher, limit=opengame_limit)),
        ("roamhere", lambda: collect_from_roamhere(str(sources_cfg.get("roamhere_news_url") or ""), fetcher=fetcher, limit=roamhere_limit)),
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
        "astra_games_found": len(results_map["astra_games"][0]),
        "frontier_games_found": len(results_map["frontier_games"][0]),
        "vibejam_found": len(results_map["vibejam"][0]),
        "opengame_found": len(results_map["opengame"][0]),
        "roamhere_found": len(results_map["roamhere"][0]),
        "total_found": len(combined),
        "errors": all_errors,
    }
    return combined, report
