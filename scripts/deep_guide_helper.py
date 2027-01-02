"""Select open-source games for daily deep-dive engineering articles, fetch real GitHub source dossiers, and validate/save bilingual articles."""
from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.build_seo_pages import FLAGSHIP_ARTICLES
from scripts.common import extract_github_repo, load_json, save_json
from scripts.i18n_en import has_cjk

_CODE_EXTS = {
    ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".glsl", ".wgsl", ".vert", ".frag",
    ".html", ".py", ".rs", ".cs", ".gd", ".cpp", ".c", ".h", ".hpp", ".rb",
}
_SKIP_PARTS = {
    "node_modules", "dist", "build", "vendor", "third_party", ".git", ".github",
    "__pycache__", "target", "bin", "obj", "assets", "public/assets", "docs",
}
_PRIORITY_KEYWORDS = (
    "render", "shader", "engine", "game", "world", "audio", "synth", "sound",
    "physics", "combat", "dungeon", "proc", "gen", "loop", "canvas", "webgl",
    "webgpu", "voxel", "cloud", "ai", "agent", "main", "index", "core", "rig",
)


def _days_ago(date_str: str, today: str) -> int:
    try:
        d1 = datetime.strptime(str(date_str)[:10], "%Y-%m-%d")
        d2 = datetime.strptime(str(today)[:10], "%Y-%m-%d")
        return max(0, (d2 - d1).days)
    except Exception:
        return 9999


def pick_next_deep_guide_target(
    games: list[dict[str, Any]],
    existing_deep: dict[str, Any] | None = None,
    today: str | None = None,
) -> dict[str, Any] | None:
    """Pick the next active open-source game with a GitHub repo that lacks a deep-dive article."""
    today_str = today or datetime.now().strftime("%Y-%m-%d")
    covered = set(FLAGSHIP_ARTICLES.keys()) | set((existing_deep or {}).keys())

    candidates: list[dict[str, Any]] = []
    for g in games:
        if g.get("status", "active") != "active":
            continue
        gid = str(g.get("id") or "").strip()
        if not gid or gid in covered:
            continue
        if not g.get("is_open_source"):
            continue
        repo = extract_github_repo(g.get("repo_url")) or extract_github_repo(g.get("play_url"))
        if not repo:
            continue
        candidates.append(g)

    if not candidates:
        return None

    def _sort_key(g: dict[str, Any]) -> tuple[int, int, int]:
        age = _days_ago(str(g.get("added_at") or ""), today_str)
        is_recent = 1 if age <= 3 else 0
        pop = int(g.get("stars") or 0) * 5 + int(g.get("likes") or 0)
        return (is_recent, pop, -age)

    candidates.sort(key=_sort_key, reverse=True)
    return candidates[0]


def _github_headers() -> dict[str, str]:
    headers = {
        "User-Agent": "AI-Game-Atlas-DeepGuide/1.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        try:
            r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=4)
            if r.returncode == 0 and r.stdout.strip():
                token = r.stdout.strip()
        except Exception:
            pass
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _http_get_text(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "AI-Game-Atlas-DeepGuide/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _score_source_file(path: str, size: int) -> int:
    low = path.lower()
    parts = set(low.split("/"))
    if parts & _SKIP_PARTS:
        return -999
    name = low.rsplit("/", 1)[-1]
    if ".min." in name or name.endswith(".lock") or name.startswith("test_") or ".test." in name or ".spec." in name:
        return -999
    if name in ("agents.md", "claude.md", "architecture.md"):
        return 120
    ext = Path(name).suffix.lower()
    if ext not in _CODE_EXTS:
        return -999
    if size < 400 or size > 180_000:
        return -200
    score = 20
    if "/src/" in f"/{low}" or low.startswith("src/"):
        score += 25
    if 2000 <= size <= 35000:
        score += 18
    for kw in _PRIORITY_KEYWORDS:
        if kw in low:
            score += 12
    return score


def fetch_repo_dossier(game: dict[str, Any], max_files: int = 5) -> dict[str, Any]:
    """Fetch repo metadata, README, file tree, and top core source files from GitHub."""
    repo_url = extract_github_repo(game.get("repo_url")) or extract_github_repo(game.get("play_url")) or ""
    m = re.search(r"github\.com/([^/]+)/([^/]+)", repo_url)
    if not m:
        raise ValueError(f"Invalid GitHub repo URL: {repo_url}")
    owner, repo = m.group(1), m.group(2)
    headers = _github_headers()

    meta_raw = _http_get_text(f"https://api.github.com/repos/{owner}/{repo}", headers=headers)
    meta = json.loads(meta_raw)
    branch = str(meta.get("default_branch") or "main")

    tree_entries: list[dict[str, Any]] = []
    try:
        tree_raw = _http_get_text(
            f"https://api.github.com/repos/{owner}/{repo}/git/trees/{urllib.parse.quote(branch)}?recursive=1",
            headers=headers,
        )
        tree_entries = [e for e in json.loads(tree_raw).get("tree", []) if e.get("type") == "blob"]
    except Exception:
        tree_entries = []

    raw_base = f"https://raw.githubusercontent.com/{owner}/{repo}/{urllib.parse.quote(branch)}"

    readme_text = ""
    readme_candidates = [e["path"] for e in tree_entries if e["path"].lower() in ("readme.md", "readme.txt", "readme")]
    for rp in (readme_candidates or ["README.md", "readme.md"]):
        try:
            readme_text = _http_get_text(f"{raw_base}/{urllib.parse.quote(rp)}")[:7000]
            if readme_text:
                break
        except Exception:
            continue

    scored: list[tuple[int, str, int]] = []
    for e in tree_entries:
        p = str(e.get("path") or "")
        sz = int(e.get("size") or 0)
        sc = _score_source_file(p, sz)
        if sc > 0:
            scored.append((sc, p, sz))
    scored.sort(key=lambda x: (x[0], -x[2]), reverse=True)

    source_samples: list[dict[str, Any]] = []
    for _, rel_path, sz in scored[:max_files]:
        try:
            content = _http_get_text(f"{raw_base}/{urllib.parse.quote(rel_path)}")
            lines = content.splitlines()
            snippet = "\n".join(lines[:260])[:7000]
            source_samples.append({
                "path": rel_path,
                "size_bytes": sz,
                "total_lines": len(lines),
                "excerpt": snippet,
            })
        except Exception:
            continue

    return {
        "fetched_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "game": {
            "id": game.get("id"),
            "title": game.get("title"),
            "title_zh": game.get("title_zh"),
            "author": game.get("author"),
            "genre": game.get("genre"),
            "models": game.get("models") or [],
            "tech_stack": game.get("tech_stack") or [],
            "play_url": game.get("play_url"),
            "repo_url": repo_url,
            "post_url": game.get("post_url"),
            "summary_zh": game.get("summary_zh"),
            "how_it_was_made": game.get("how_it_was_made"),
        },
        "repo_meta": {
            "full_name": f"{owner}/{repo}",
            "default_branch": branch,
            "description": meta.get("description") or "",
            "language": meta.get("language") or "",
            "stars": meta.get("stargazers_count") or 0,
            "license": (meta.get("license") or {}).get("spdx_id") or "",
            "total_files": len(tree_entries),
        },
        "file_tree": [e["path"] for e in tree_entries[:160]],
        "readme_excerpt": readme_text,
        "source_samples": source_samples,
    }


def _validate_locale_article(block: dict[str, Any], locale: str) -> dict[str, Any]:
    if not isinstance(block, dict):
        raise ValueError(f"Missing '{locale}' article block")
    headline = str(block.get("headline") or "").strip()
    lead = str(block.get("lead") or "").strip()
    raw_sections = block.get("sections") or []
    raw_takeaways = block.get("takeaways") or []

    min_head = 20 if locale == "en" else 10
    min_lead = 60 if locale == "en" else 30
    if len(headline) < min_head:
        raise ValueError(f"{locale}.headline too short ({len(headline)} < {min_head})")
    if len(lead) < min_lead:
        raise ValueError(f"{locale}.lead too short ({len(lead)} < {min_lead})")

    sections: list[list[str]] = []
    for item in raw_sections:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError(f"{locale}.sections entries must be [heading, body] pairs")
        sh = str(item[0] or "").strip()
        sb = str(item[1] or "").strip()
        if not sh or len(sb) < (120 if locale == "en" else 60):
            raise ValueError(f"{locale}.sections body too thin for '{sh}'")
        sections.append([sh, sb])
    if len(sections) < 3:
        raise ValueError(f"{locale}.sections must have at least 3 sections (got {len(sections)})")

    takeaways = [str(t or "").strip() for t in raw_takeaways if str(t or "").strip()]
    if len(takeaways) < 3:
        raise ValueError(f"{locale}.takeaways must have at least 3 items (got {len(takeaways)})")

    total_chars = len(headline) + len(lead) + sum(len(h) + len(b) for h, b in sections) + sum(len(t) for t in takeaways)
    min_total = 900 if locale == "en" else 450
    if total_chars < min_total:
        raise ValueError(f"{locale} article too short ({total_chars} < {min_total} chars)")

    # Optional structured beginner step-by-step tutorial fields
    extra_texts: list[str] = []
    clean_quick: dict[str, str] | None = None
    raw_quick = block.get("quick_start")
    if isinstance(raw_quick, dict):
        clean_quick = {
            k: str(raw_quick.get(k) or "").strip()
            for k in ("difficulty", "time_estimate", "tools", "run_cmd")
            if str(raw_quick.get(k) or "").strip()
        }
        extra_texts.extend(clean_quick.values())

    clean_file_map: list[list[str]] = []
    for row in block.get("file_map") or []:
        if isinstance(row, (list, tuple)) and len(row) >= 2:
            fp = str(row[0] or "").strip()
            role = str(row[1] or "").strip()
            detail = str(row[2] or "").strip() if len(row) >= 3 else ""
            if fp and role:
                clean_file_map.append([fp, role, detail])
                extra_texts.extend([fp, role, detail])

    clean_steps: list[dict[str, str]] = []
    for st in block.get("build_steps") or []:
        if not isinstance(st, dict):
            raise ValueError(f"{locale}.build_steps entries must be objects")
        st_title = str(st.get("title") or "").strip()
        st_goal = str(st.get("goal") or "").strip()
        st_exp = str(st.get("explanation") or "").strip()
        st_prompt = str(st.get("prompt") or "").strip()
        st_verify = str(st.get("verify") or "").strip()
        st_img = str(st.get("image") or "").strip()
        st_cap = str(st.get("image_caption") or "").strip()
        if not st_title or not st_exp:
            raise ValueError(f"{locale}.build_steps entry missing title or explanation")
        step_obj: dict[str, str] = {
            "title": st_title,
            "goal": st_goal,
            "explanation": st_exp,
            "prompt": st_prompt,
            "verify": st_verify,
        }
        if st_img:
            step_obj["image"] = st_img
        if st_cap:
            step_obj["image_caption"] = st_cap
        clean_steps.append(step_obj)
        extra_texts.extend([st_title, st_goal, st_exp, st_prompt, st_verify, st_cap])

    clean_pitfalls: list[list[str]] = []
    for pf in block.get("pitfalls") or []:
        if isinstance(pf, (list, tuple)) and len(pf) >= 2:
            prob = str(pf[0] or "").strip()
            fix = str(pf[1] or "").strip()
            if prob and fix:
                clean_pitfalls.append([prob, fix])
                extra_texts.extend([prob, fix])

    if locale == "en":
        all_en = " ".join([headline, lead, *(h + " " + b for h, b in sections), *takeaways, *extra_texts])
        if has_cjk(all_en):
            raise ValueError("English deep-dive article contains CJK characters")

    out: dict[str, Any] = {
        "headline": headline,
        "lead": lead,
        "sections": sections,
        "takeaways": takeaways,
    }
    if clean_quick:
        out["quick_start"] = clean_quick
    if clean_file_map:
        out["file_map"] = clean_file_map
    if clean_steps:
        out["build_steps"] = clean_steps
    if clean_pitfalls:
        out["pitfalls"] = clean_pitfalls
    return out


def validate_and_save_deep_guide(root: Path, payload: dict[str, Any]) -> dict[str, Any]:
    """Validate a newly authored bilingual deep-dive guide and merge it into data/deep_guides.json."""
    gid = str(payload.get("game_id") or payload.get("id") or "").strip()
    if not gid:
        raise ValueError("Missing game_id in deep guide payload")

    games = load_json(root / "data/games.json", [])
    game = next((g for g in games if str(g.get("id") or "") == gid and g.get("status", "active") == "active"), None)
    if not game:
        raise ValueError(f"Active game '{gid}' not found in data/games.json")

    reviewed = [str(p).strip() for p in (payload.get("source_files_reviewed") or []) if str(p).strip()]
    if not reviewed:
        raise ValueError("source_files_reviewed must list at least 1 real source file")

    zh_clean = _validate_locale_article(payload.get("zh"), "zh")
    en_clean = _validate_locale_article(payload.get("en"), "en")

    deep_path = root / "data/deep_guides.json"
    store = load_json(deep_path, {})
    if not isinstance(store, dict):
        store = {}

    store[gid] = {
        "created_at": str(payload.get("created_at") or datetime.now().strftime("%Y-%m-%d"))[:10],
        "repo_url": str(payload.get("repo_url") or game.get("repo_url") or ""),
        "source_files_reviewed": reviewed[:12],
        "zh": zh_clean,
        "en": en_clean,
    }
    save_json(deep_path, store)
    return {"saved": True, "game_id": gid, "total_deep_guides": len(store)}
