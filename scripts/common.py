from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent

TRACKING_QUERY_KEYS = frozenset(
    {"ref", "s", "t", "fbclid", "gclid", "si", "feature", "igshid", "mc_cid", "mc_eid"}
)
GITHUB_RESERVED_OWNERS = frozenset(
    {
        "topics",
        "search",
        "explore",
        "orgs",
        "settings",
        "marketplace",
        "sponsors",
        "features",
        "pricing",
        "login",
        "join",
        "notifications",
        "issues",
        "pulls",
        "trending",
        "collections",
        "events",
        "about",
        "site",
        "security",
        "enterprise",
        "apps",
    }
)


def normalize_url(url: str | None) -> str:
    if not url or not isinstance(url, str):
        return ""
    raw = url.strip()
    if not raw:
        return ""
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    if netloc.endswith(":80") and scheme == "http":
        netloc = netloc[:-3]
    elif netloc.endswith(":443") and scheme == "https":
        netloc = netloc[:-4]

    path = re.sub(r"/{2,}", "/", parsed.path or "")
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    if path == "/":
        path = ""

    kept_params = []
    for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=False):
        kl = k.lower()
        if kl.startswith("utm_") or kl in TRACKING_QUERY_KEYS:
            continue
        kept_params.append((k, v))
    kept_params.sort()
    query = urllib.parse.urlencode(kept_params)

    return urllib.parse.urlunparse((scheme, netloc, path, "", query, ""))


def extract_github_repo(url: str | None) -> str | None:
    norm = normalize_url(url)
    if not norm:
        return None
    parsed = urllib.parse.urlparse(norm)
    host = parsed.netloc.lower()
    if host not in ("github.com", "www.github.com"):
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        return None
    owner, repo = parts[0].lower(), parts[1].lower()
    if owner in GITHUB_RESERVED_OWNERS:
        return None
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not owner or not repo:
        return None
    return f"https://github.com/{owner}/{repo}"


def extract_tweet_id(url: str | None) -> str | None:
    norm = normalize_url(url)
    if not norm:
        return None
    parsed = urllib.parse.urlparse(norm)
    host = parsed.netloc.lower()
    if host not in ("x.com", "www.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"):
        return None
    m = re.search(r"/status/(\d+)", parsed.path)
    return m.group(1) if m else None


def slugify_id(title: str, existing_ids: set[str] | None = None) -> str:
    existing = existing_ids or set()
    ascii_part = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")
    if len(ascii_part) < 4:
        digest = hashlib.sha1((title or "game").encode("utf-8")).hexdigest()[:8]
        base = f"{ascii_part}-{digest}" if ascii_part else f"game-{digest}"
    else:
        base = ascii_part[:48].rstrip("-")

    candidate = base
    n = 2
    while candidate in existing:
        candidate = f"{base}-{n}"
        n += 1
    return candidate


def _ensure_seen_shape(seen: dict[str, Any]) -> dict[str, dict[str, str]]:
    seen.setdefault("urls", {})
    seen.setdefault("repos", {})
    seen.setdefault("tweets", {})
    return seen


def is_duplicate(entry: dict[str, Any], games: list[dict[str, Any]], seen: dict[str, Any]) -> bool:
    seen = _ensure_seen_shape(seen)
    e_url = normalize_url(entry.get("play_url"))
    e_repo = extract_github_repo(entry.get("repo_url")) or extract_github_repo(entry.get("play_url"))
    e_tweet = extract_tweet_id(entry.get("post_url"))

    if e_url and e_url in seen["urls"]:
        return True
    if e_repo and e_repo in seen["repos"]:
        return True
    if e_tweet and e_tweet in seen["tweets"]:
        return True

    for g in games:
        g_url = normalize_url(g.get("play_url"))
        g_repo = extract_github_repo(g.get("repo_url")) or extract_github_repo(g.get("play_url"))
        g_tweet = extract_tweet_id(g.get("post_url"))
        if e_url and g_url and e_url == g_url:
            return True
        if e_repo and g_repo and e_repo == g_repo:
            return True
        if e_tweet and g_tweet and e_tweet == g_tweet:
            return True
    return False


def mark_seen(entry: dict[str, Any], seen: dict[str, Any], reason: str = "accepted") -> None:
    seen = _ensure_seen_shape(seen)
    e_url = normalize_url(entry.get("play_url"))
    e_repo = extract_github_repo(entry.get("repo_url")) or extract_github_repo(entry.get("play_url"))
    e_tweet = extract_tweet_id(entry.get("post_url"))
    if e_url:
        seen["urls"][e_url] = reason
    if e_repo:
        seen["repos"][e_repo] = reason
    if e_tweet:
        seen["tweets"][e_tweet] = reason


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
