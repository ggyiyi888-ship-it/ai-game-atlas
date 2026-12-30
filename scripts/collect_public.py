from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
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
    "surge.sh",
    "fly.dev",
    "onrender.com",
)


def default_http_fetch(url: str, timeout: int = 20) -> str:
    headers = {"User-Agent": "ai-game-atlas/1.0 (+https://github.com)"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    if "api.github.com" in url:
        headers["Accept"] = "application/vnd.github+json"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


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
    limit_per_list: int = 80,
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
    if host in ("github.com", "www.github.com", "x.com", "twitter.com", "youtube.com", "youtu.be"):
        return False
    if any(host == h or host.endswith("." + h) for h in PLAYABLE_HOST_HINTS):
        return True
    # Custom domain homepage on a game repo is usually the live game demo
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
        api_url = (
            f"https://api.github.com/search/repositories"
            f"?q={encoded}&sort=updated&order=desc&per_page={per_query}"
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
                    "title": str(repo.get("name") or repo.get("full_name") or "").strip(),
                    "title_zh": "",
                    "play_url": play_url,
                    "repo_url": repo_url,
                    "post_url": "",
                    "author": f"@{login}" if login else "",
                    "author_url": str(owner.get("html_url") or ""),
                    "raw_text": raw_text,
                    "readme_excerpt": "",
                    "video_url": "",
                    "likes": 0,
                    "stars": int(repo.get("stargazers_count") or 0),
                    "posted_at": str(repo.get("pushed_at") or "")[:10],
                    "source_channel": "github_search",
                    "extra_links": [],
                    "models_hint": [],
                }
            )

    return results, errors


def collect_public_candidates(
    sources_cfg: dict[str, Any],
    queries_cfg: dict[str, Any],
    bootstrap: bool = False,
    fetcher: Callable[[str], str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cc0_limit = 160 if bootstrap else 60
    gh_per_q = 20 if bootstrap else 10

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

    combined = cc0_items + gh_items
    report = {
        "cc0_found": len(cc0_items),
        "github_found": len(gh_items),
        "total_found": len(combined),
        "errors": cc0_errs + gh_errs,
    }
    return combined, report
