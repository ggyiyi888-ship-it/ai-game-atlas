from __future__ import annotations

import concurrent.futures
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

from scripts.common import extract_github_repo, is_duplicate, normalize_url, slugify_id

SOFT_404_MARKERS = (
    "deployment_not_found",
    "there isn't a github pages site here",
    "page not found · github pages",
    "404: not_found",
    "this deployment cannot be found",
    "site not found",
    "page not found</title>",
    "404 not found</title>",
    "domain is not connected",
    "nothing here yet",
    "this artifact could not be found",
)

PROMPT_METHOD_KEYWORDS = (
    "prompt",
    "提示词",
    "one-shot",
    "one shot",
    "how i built",
    "how i made",
    "made with",
    "built with",
    "shader",
    "glsl",
    "procedural",
    "no assets",
    "无素材",
    "纯代码",
    "single-file",
    "single file",
    "blender",
    "mcp",
    "agent",
    "claude code",
    "workflow",
)

GENRE_RULES = [
    ("射击 FPS", ("fps", "first-person shooter", "shooter", "射击", "bullet", "gun", "sniper", "pew", "doom", "quake", "tank", "laser", "invader", "shmups", "shmup", "firefight", "弹幕", "枪战", "坦克")),
    ("RPG/冒险", ("rpg", "metroidvania", "dungeon", "open-world", "open world", "adventure", "quest", "knight", "dragon", "fantasy", "story", "narrative", "tale", "mmo", "冒险", "银河恶魔城", "地下城", "叙事", "剧情", "奇幻")),
    ("动作/平台", ("platformer", "fighting", "brawler", "action", "roguelike", "roguelite", "survivor", "runner", "arcade", "rhythm", "beat", "pinball", "jump", "dodge", "ninja", "musou", "boss", "动作", "格斗", "平台跳跃", "肉鸽", "跑酷", "街机", "节奏", "音游")),
    ("竞速/物理", ("racing", "rally", "drift", "flight", "simulator", "physics", "jelly", "buggy", "car", "rider", "drive", "driving", "boat", "fly", "golf", "basketball", "soccer", "football", "curling", "tennis", "sport", "bike", "motor", "destruc", "竞速", "赛车", "飞行", "物理", "篮球", "足球", "摩托", "划船", "破坏")),
    ("策略/模拟", ("strategy", "tower defense", "tycoon", "city", "farm", "sim", "rts", "deckbuilder", "card", "chess", "manage", "builder", "colony", "empire", "tactic", "war", "trading", "metro", "train", "策略", "模拟", "卡牌", "塔防", "经营", "地铁", "战棋", "战术")),
    ("益智/解谜", ("puzzle", "tetris", "match", "word", "maze", "sokoban", "mahjong", "sudoku", "2048", "minesweeper", "logic", "chess", "gravity", "quiz", "trivia", "vim", "typing", "益智", "解谜", "消除", "俄罗斯方块", "麻将", "数独", "推理")),
    ("沙盒/3D 探索", ("sandbox", "3d world", "voxel", "minecraft", "explore", "exploration", "planet", "space", "earth", "city", "portal", "world", "gta", "shibuya", "shenzhen", "沙盒", "探索", "星球", "体素", "开放世界", "城市")),
]

TECH_RULES = [
    ("Three.js", ("three.js", "threejs")),
    ("WebGL2", ("webgl2", "webgl", "glsl", "shader")),
    ("WebGPU", ("webgpu",)),
    ("Canvas 2D", ("canvas", "2d", "pixel", "像素")),
    ("WASM / Rust", ("wasm", "webassembly", "rust")),
    ("js13k 极限代码", ("js13k", "13kb", "13k")),
    ("Phaser", ("phaser",)),
    ("Babylon.js", ("babylon",)),
    ("纯代码无素材", ("no assets", "no sprites", "procedural", "all generated in code", "no libraries", "no image", "无素材", "纯代码", "全部代码生成", "程序化", "不用任何库")),
    ("单文件", ("single-file", "single file", "one html", "单文件")),
]

MODEL_RULES = [
    ("Claude Fable 5.2", ("fable 5.2", "fable5.2", "claude fable")),
    ("Claude Opus 5.6", ("opus 5.6", "opus5.6")),
    ("Claude Opus 5.5", ("opus 5.5", "opus5.5")),
    ("Claude", ("claude", "sonnet", "opus", "fable")),
    ("GPT-6.3 Astra", ("gpt-6.3", "gpt 6.3", "astra")),
    ("GPT / Codex", ("gpt-5", "gpt-4", "gpt", "codex", "openai")),
    ("Gemini 3", ("gemini-3", "gemini 3")),
    ("Gemini", ("gemini",)),
    ("Devin / AI Agent", ("devinarcade", "built with devin", "devin ai")),
    ("Cursor", ("cursor",)),
]


def _default_url_opener(url: str, timeout: int) -> tuple[int, str, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            code = int(getattr(resp, "status", 200))
            final_url = str(resp.geturl() or url)
            body = resp.read(32768).decode("utf-8", errors="replace")
            return code, body, final_url
    except urllib.error.HTTPError as e:
        return int(e.code), "", url
    except Exception as e:
        return 0, str(e), url


def check_url_live(
    url: str,
    timeout: int = 8,
    opener: Callable[[str, int], tuple[int, str, str]] | None = None,
) -> tuple[bool, int, str]:
    norm = normalize_url(url)
    if not norm:
        return False, 0, "invalid_url"
    fn = opener or _default_url_opener
    code, body, _final = fn(norm, timeout)
    # claude.ai artifacts sometimes return 403 to raw urllib due to bot protection while valid in browser
    host = urllib.parse.urlparse(norm).netloc.lower()
    if code == 403 and host in ("claude.ai", "www.claude.ai"):
        return True, 200, "claude_artifact_allow"
    if code < 200 or code >= 400:
        return False, code, f"http_{code}"
    low = (body or "").lower()
    for marker in SOFT_404_MARKERS:
        if marker in low:
            return False, code, "soft_404"
    return True, code, "ok"


def _host_matches(host: str, domains: list[str]) -> bool:
    h = (host or "").lower()
    return any(h == d.lower() or h.endswith("." + d.lower()) for d in domains)


def _has_prompt_or_method_signal(candidate: dict[str, Any]) -> bool:
    text = " ".join(
        str(candidate.get(k) or "")
        for k in ("raw_text", "readme_excerpt", "prompt_excerpt", "how_it_was_made")
    ).lower()
    return any(k in text for k in PROMPT_METHOD_KEYWORDS)


def passes_quality_gate(
    candidate: dict[str, Any],
    tracked_creators: set[str],
    blocked_domains: list[str],
) -> tuple[bool, str]:
    play_url = normalize_url(candidate.get("play_url"))
    if not play_url:
        return False, "missing_play_url"
    host = urllib.parse.urlparse(play_url).netloc.lower()
    if _host_matches(host, blocked_domains):
        return False, "blocked_domain"

    repo_url = extract_github_repo(candidate.get("repo_url")) or extract_github_repo(play_url)
    likes = int(candidate.get("likes") or 0)
    stars = int(candidate.get("stars") or 0)
    author = str(candidate.get("author") or "").lstrip("@").lower()
    tracked_low = {c.lstrip("@").lower() for c in tracked_creators}

    if repo_url:
        return True, "open_source"
    src = str(candidate.get("source_channel") or "")
    if src.startswith("itch:") or src in (
        "spawn", "patch_gg", "devin_arcade", "hf_spaces",
        "astra_games", "frontier_games", "vibejam", "opengame", "roamhere",
    ):
        return True, "curated_platform"
    if src.startswith("reddit:") and likes >= 1:
        return True, "reddit_playable"
    if likes >= 15 or stars >= 5:
        return True, "community_signal"
    if author and author in tracked_low:
        return True, "tracked_creator"
    if _has_prompt_or_method_signal(candidate) and likes >= 5:
        return True, "method_shared"
    return False, "low_signal"


def clean_readme_text(raw: str) -> str:
    txt = html.unescape(str(raw or ""))
    txt = re.sub(r"<!--.*?-->", " ", txt, flags=re.S)
    txt = re.sub(r"<style.*?</style>|<script.*?</script>", " ", txt, flags=re.S | re.I)
    txt = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
    txt = re.sub(r"[#*_`~>]+", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def fetch_github_repo_meta(repo_url: str, timeout: int = 12) -> tuple[int, str]:
    norm = extract_github_repo(repo_url)
    if not norm:
        return 0, ""
    owner_repo = norm.replace("https://github.com/", "")
    headers = {"User-Agent": "ai-game-atlas/1.0", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    stars = 0
    readme_excerpt = ""
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{owner_repo}", headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            meta = json.loads(resp.read().decode("utf-8", errors="replace"))
            stars = int(meta.get("stargazers_count") or 0)
            default_branch = meta.get("default_branch") or "main"
    except Exception:
        default_branch = "main"

    for fname in ("README.md", "readme.md"):
        try:
            raw_url = f"https://raw.githubusercontent.com/{owner_repo}/{default_branch}/{fname}"
            req = urllib.request.Request(raw_url, headers={"User-Agent": "ai-game-atlas/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                txt = resp.read(6000).decode("utf-8", errors="replace")
                readme_excerpt = clean_readme_text(txt)[:800]
                break
        except Exception:
            continue
    return stars, readme_excerpt


def _priority_score(c: dict[str, Any]) -> tuple[int, int, int, int]:
    is_os = 1 if (extract_github_repo(c.get("repo_url")) or extract_github_repo(c.get("play_url"))) else 0
    has_method = 1 if _has_prompt_or_method_signal(c) else 0
    likes = int(c.get("likes") or 0)
    stars = int(c.get("stars") or 0)
    return (is_os, has_method, likes + stars * 10, stars)


def _source_family(c: dict[str, Any]) -> str:
    sc = str(c.get("source_channel") or "").lower()
    if sc.startswith("x_"):
        return "x"
    if sc.startswith("github"):
        return "github"
    if sc == "show_hn":
        return "show_hn"
    if sc.startswith("itch"):
        return "itch"
    if sc == "spawn":
        return "spawn"
    if sc == "patch_gg":
        return "patch_gg"
    if sc == "websim":
        return "websim"
    if sc == "devin_arcade":
        return "devin_arcade"
    if sc == "hf_spaces":
        return "hf_spaces"
    if sc == "astra_games":
        return "astra_games"
    if sc == "frontier_games":
        return "frontier_games"
    if sc == "vibejam":
        return "vibejam"
    if sc == "opengame":
        return "opengame"
    if sc == "roamhere":
        return "roamhere"
    if sc.startswith("reddit"):
        return "reddit"
    return "cc0"


def _stratify_by_source(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        fam = _source_family(it)
        buckets.setdefault(fam, []).append(it)
    for fam in buckets:
        buckets[fam].sort(key=_priority_score, reverse=True)
    # Round-robin across sources so every platform contributes fairly each day
    order = [
        "x", "astra_games", "frontier_games", "github", "opengame",
        "patch_gg", "websim", "devin_arcade", "vibejam", "roamhere",
        "hf_spaces", "reddit", "show_hn", "itch", "spawn", "cc0",
    ]
    keys = [k for k in order if k in buckets] + [k for k in buckets if k not in order]
    out: list[dict[str, Any]] = []
    idx = 0
    while True:
        progressed = False
        for k in keys:
            arr = buckets[k]
            if idx < len(arr):
                out.append(arr[idx])
                progressed = True
        if not progressed:
            break
        idx += 1
    return out


def prepare_candidates(
    raw_candidates: list[dict[str, Any]],
    existing_games: list[dict[str, Any]],
    seen: dict[str, Any],
    tracked_creators: set[str],
    sources_cfg: dict[str, Any],
    max_candidates: int = 30,
    url_checker: Callable[[str], tuple[bool, int, str]] | None = None,
    fetch_readme: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    blocked = list(sources_cfg.get("blocked_domains") or [])
    checker = url_checker or (lambda u: check_url_live(u))

    # Deduplicate raw batch internally first + filter against existing/seen
    filtered: list[dict[str, Any]] = []
    batch_seen_urls: set[str] = set()
    batch_seen_repos: set[str] = set()
    batch_seen_tweets: set[str] = set()
    rejected: list[dict[str, Any]] = []

    for c in raw_candidates:
        if is_duplicate(c, existing_games, seen):
            continue
        p_url = normalize_url(c.get("play_url"))
        r_url = extract_github_repo(c.get("repo_url")) or extract_github_repo(p_url)
        t_id = str(c.get("post_url") or "")
        if (p_url and p_url in batch_seen_urls) or (r_url and r_url in batch_seen_repos):
            continue
        ok_gate, gate_reason = passes_quality_gate(c, tracked_creators, blocked)
        if not ok_gate:
            rejected.append({"play_url": p_url, "title": c.get("title", ""), "reason": gate_reason})
            continue
        if p_url:
            batch_seen_urls.add(p_url)
        if r_url:
            batch_seen_repos.add(r_url)
        if t_id:
            batch_seen_tweets.add(t_id)
        item = dict(c)
        item["play_url"] = p_url
        item["repo_url"] = r_url
        item["gate_reason"] = gate_reason
        filtered.append(item)

    ordered = _stratify_by_source(filtered)
    probe_pool = ordered[: max_candidates * 2]

    def _probe_one(item: dict[str, Any]) -> tuple[dict[str, Any], bool, int, str]:
        ok_live, http_code, live_reason = checker(item["play_url"])
        if ok_live and fetch_readme and item.get("repo_url") and not item.get("readme_excerpt"):
            stars, excerpt = fetch_github_repo_meta(item["repo_url"], timeout=8)
            if stars > int(item.get("stars") or 0):
                item["stars"] = stars
            if excerpt:
                item["readme_excerpt"] = excerpt
        return item, ok_live, http_code, live_reason

    kept: list[dict[str, Any]] = []
    if len(probe_pool) <= 3:
        probed = [_probe_one(it) for it in probe_pool]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            probed = list(ex.map(_probe_one, probe_pool))

    for item, ok_live, http_code, live_reason in probed:
        if len(kept) >= max_candidates:
            break
        if not ok_live:
            rejected.append({"play_url": item["play_url"], "title": item.get("title", ""), "reason": live_reason})
            continue
        item["http_status"] = http_code
        kept.append(item)

    return kept, rejected


def _detect_genre(text: str) -> str:
    low = text.lower()
    for label, kws in GENRE_RULES:
        if any(k in low for k in kws):
            return label
    return "其他"


def _detect_tech_stack(text: str) -> list[str]:
    low = text.lower()
    found = [label for label, kws in TECH_RULES if any(k in low for k in kws)]
    return found or ["HTML5 / JS"]


def _detect_models(text: str, hints: list[str] | None = None) -> list[str]:
    found: list[str] = list(hints or [])
    low = text.lower()
    for label, kws in MODEL_RULES:
        if label in found:
            continue
        # Avoid adding generic "Claude" if a specific Claude variant is already present
        if label == "Claude" and any(m.startswith("Claude ") for m in found):
            continue
        if label == "GPT / Codex" and any(m.startswith("GPT-") for m in found):
            continue
        if label == "Gemini" and any(m.startswith("Gemini ") for m in found):
            continue
        if any(k in low for k in kws):
            found.append(label)
    return found or ["AI 辅助编程"]


def heuristic_enrich(
    candidates: list[dict[str, Any]],
    existing_ids: set[str],
    today: str,
) -> list[dict[str, Any]]:
    used_ids = set(existing_ids)
    out: list[dict[str, Any]] = []

    for c in candidates:
        title = str(c.get("title") or "").strip() or str(c.get("play_url") or "")
        gid = slugify_id(title, used_ids)
        used_ids.add(gid)

        blob = " ".join(
            str(c.get(k) or "")
            for k in ("title", "title_zh", "raw_text", "readme_excerpt", "play_url", "repo_url")
        )
        repo_url = extract_github_repo(c.get("repo_url")) or extract_github_repo(c.get("play_url"))
        models = _detect_models(blob, c.get("models_hint"))
        tech = _detect_tech_stack(blob)
        genre = _detect_genre(blob)
        has_method = _has_prompt_or_method_signal(c) or bool(c.get("readme_excerpt"))

        raw_desc = str(c.get("raw_text") or "").strip()
        summary_zh = str(c.get("title_zh") or "").strip()
        if "|" in raw_desc:
            parts = [p.strip() for p in raw_desc.split("|") if p.strip()]
            zh_parts = [p for p in parts if re.search(r"[\u4e00-\u9fff]", p)]
            summary_zh = zh_parts[0][:160] if zh_parts else parts[0][:160]
        elif raw_desc:
            summary_zh = raw_desc[:160]
        elif not summary_zh:
            summary_zh = f"使用 {' / '.join(models)} 编写的可玩浏览器{genre}游戏。"

        if c.get("how_it_was_made"):
            how = str(c["how_it_was_made"])
        elif c.get("readme_excerpt"):
            how = f"开源项目（详见 GitHub README）：{str(c['readme_excerpt'])[:180]}"
        elif has_method and raw_desc:
            how = f"作者公开了制作说明/技术特点：{raw_desc[:180]}"
        else:
            how = f"基于 {' + '.join(tech)} 构建，借助 {' / '.join(models)} 生成核心玩法与场景代码。"

        out.append(
            {
                "id": gid,
                "title": title,
                "title_zh": str(c.get("title_zh") or title).strip(),
                "play_url": normalize_url(c.get("play_url")),
                "repo_url": repo_url,
                "is_open_source": bool(repo_url),
                "post_url": normalize_url(c.get("post_url")),
                "source_channel": str(c.get("source_channel") or "public"),
                "author": str(c.get("author") or "").strip(),
                "author_url": str(c.get("author_url") or "").strip(),
                "models": models,
                "tech_stack": tech,
                "genre": genre,
                "summary_zh": summary_zh,
                "how_it_was_made": how,
                "has_prompt_or_method": bool(has_method),
                "prompt_excerpt": str(c.get("prompt_excerpt") or "").strip(),
                "extra_links": list(c.get("extra_links") or []),
                "video_url": str(c.get("video_url") or "").strip(),
                "image_url": str(c.get("image_url") or "").strip(),
                "preview_gif_url": str(c.get("preview_gif_url") or "").strip(),
                "gif": str(c.get("gif") or ""),
                "likes": int(c.get("likes") or 0),
                "stars": int(c.get("stars") or 0),
                "posted_at": str(c.get("posted_at") or today)[:10],
                "added_at": today,
                "last_checked_at": today,
                "http_status": int(c.get("http_status") or 200),
                "fail_count": 0,
                "status": "active",
            }
        )
    return out


def patrol_existing_games(
    games: list[dict[str, Any]],
    today: str,
    batch_size: int = 20,
    url_checker: Callable[[str], tuple[bool, int, str]] | None = None,
) -> dict[str, int]:
    checker = url_checker or (lambda u: check_url_live(u))
    active = [g for g in games if g.get("status", "active") == "active"]
    active.sort(key=lambda g: str(g.get("last_checked_at") or ""))
    targets = active[:batch_size]

    checked = 0
    failed = 0
    archived = 0
    for g in targets:
        checked += 1
        ok, code, _reason = checker(str(g.get("play_url") or ""))
        g["last_checked_at"] = today
        g["http_status"] = code
        if ok:
            g["fail_count"] = 0
        else:
            failed += 1
            g["fail_count"] = int(g.get("fail_count") or 0) + 1
            if g["fail_count"] >= 3:
                g["status"] = "offline"
                archived += 1

    return {"checked": checked, "failed": failed, "archived": archived}
