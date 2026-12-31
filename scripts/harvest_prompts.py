from __future__ import annotations

import argparse
import concurrent.futures
import html
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any, Callable

_THIS_ROOT = Path(__file__).resolve().parent.parent
if str(_THIS_ROOT) not in sys.path:
    sys.path.insert(0, str(_THIS_ROOT))

from scripts.common import PROJECT_ROOT, extract_github_repo, load_json, save_json

TCO_URL_RE = re.compile(r"https?://t\.co/\S+", flags=re.I)
ANY_URL_RE = re.compile(r"https?://\S+", flags=re.I)

NON_PROMPT_POINTER_PATTERNS = (
    r"^(?:see\s+|check\s+|posted\s+)?(?:in\s+)?(?:the\s+)?(?:comments?|repl(?:y|ies)|thread|below|bio|alt\s*text)(?:\s+(?:below|above))?[\s!.\u3002\uff01]*$",
    r"^(?:见|在|放|看)?(?:评论区|回复|楼下|置顶|下方|链接)[\s!.\u3002\uff01]*$",
    r"^(?:dm\s+me|link\s+in\s+bio|coming\s+soon|will\s+share)[\s!.\u3002\uff01]*$",
)

BUILD_NOTE_SIGNALS = (
    "prompt",
    "one-shot",
    "one shot",
    "1-shot",
    "1 shot",
    "lines of code",
    "loc",
    "kb",
    "three.js",
    "threejs",
    "webgl",
    "webgpu",
    "shader",
    "glsl",
    "tsl",
    "procedural",
    "no libraries",
    "no libs",
    "sem nenhuma lib",
    "no assets",
    "from scratch",
    "single-file",
    "single file",
    "claude",
    "opus",
    "fable",
    "astra",
    "gpt-6",
    "gpt-5",
    "codex",
    "gemini",
    "cursor",
    "devin",
    "mins",
    "minutes",
    "hours",
    "built with",
    "made with",
    "built in",
    "made in",
    "vibe cod",
    "blender",
    "physics",
    "multiplayer",
    "提示词",
    "轮对话",
    "一句话",
    "纯代码",
    "单文件",
    "无素材",
    "手搓",
    "开源",
    "源码",
    "做出来",
    "做的",
    "用 ai",
    "用ai",
    "ブラウザ",
    "作っ",
    "게임",
)

WEBSIM_NOISE_TOKENS = (
    "add whatever you comment",
    "adds your comments",
    "comment =",
    "ban user",
    "discord.gg/",
)


def _default_fetch(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ai-game-atlas/1.4",
            "Accept": "application/json, text/plain, text/markdown, */*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(300000).decode("utf-8", errors="ignore")


def _clean_text(text: str) -> str:
    s = html.unescape(str(text or "")).replace("\r\n", "\n").replace("\r", "\n")
    s = TCO_URL_RE.sub("", s)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n")]
    out_lines: list[str] = []
    blank = False
    for ln in lines:
        if not ln:
            if not blank and out_lines:
                out_lines.append("")
            blank = True
        else:
            out_lines.append(ln)
            blank = False
    return "\n".join(out_lines).strip()


def _is_valid_prompt_body(candidate: str) -> bool:
    s = candidate.strip().strip('"\'“”「」`')
    s_no_url = ANY_URL_RE.sub("", s).strip()
    if len(s_no_url) < 12:
        return False
    low = s_no_url.lower()
    for pat in NON_PROMPT_POINTER_PATTERNS:
        if re.match(pat, low):
            return False
    if any(tok in low for tok in WEBSIM_NOISE_TOKENS):
        return False
    return True


def _strip_markdown_noise(md: str) -> str:
    txt = _clean_text(md)
    txt = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", txt)
    txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"^```[a-zA-Z0-9_-]*\n?", "", txt, flags=re.M)
    txt = txt.replace("```", "")
    return _clean_text(txt)


def extract_explicit_prompt(text: str, max_len: int = 600) -> str:
    """Extract an explicit verbatim prompt quoted or labeled by the original author."""
    cleaned = _clean_text(text)
    if not cleaned:
        return ""

    # 1. Markdown heading section: ## Prompt / ## Initial Prompt / ## 提示词
    md_m = re.search(
        r"(?:^|\n)#{1,3}\s*(?:the\s+|my\s+|initial\s+|original\s+|exact\s+|full\s+|1-shot\s+|one-shot\s+)?(?:prompts?|提示词|原提示词)\b[^\n]*\n+(.+?)(?=\n#{1,3}\s|\Z)",
        cleaned,
        flags=re.I | re.S,
    )
    if md_m:
        body = _strip_markdown_noise(md_m.group(1))
        if _is_valid_prompt_body(body):
            return body[:max_len].strip()

    # 2. Quoted explicit prompt: Prompt: "..." / Prompt: “...” / my initial prompt was, “...”
    quoted_pats = (
        r'(?:(?:my|the|exact|full|initial|original|same|1-shot|one-shot|single)\s+)?prompt(?:\s+(?:was|used|is))?\s*[:：,]?\s*"([^"]{12,900})"',
        r"(?:(?:my|the|exact|full|initial|original|same|1-shot|one-shot|single)\s+)?prompt(?:\s+(?:was|used|is))?\s*[:：,]?\s*“([^”]{12,900})”",
        r"(?:(?:my|the|exact|full|initial|original|same|1-shot|one-shot|single)\s+)?prompt(?:\s+(?:was|used|is))?\s*[:：,]?\s*「([^」]{12,900})」",
        r"(?:(?:原始|完整|核心|一句话|我的|初始)?提示词)\s*(?:如下|是|为)?\s*[:：]?\s*[“\"「]([^”\"」]{10,900})[”\"」]",
    )
    for pat in quoted_pats:
        m = re.search(pat, cleaned, flags=re.I | re.S)
        if m:
            cand = _clean_text(m.group(1))
            if _is_valid_prompt_body(cand):
                return cand[:max_len].strip()

    # 3. Unquoted labeled prompt block up to blank line
    unquoted_pats = (
        r"(?:^|\n)(?:(?:my|the|exact|full|initial|original|same|1-shot|one-shot|single)\s+)?prompt(?:\s+(?:was|used|below|is))?\s*[:：]\s*(.+?)(?=\n\n|\Z)",
        r"(?:^|\n)(?:here(?:'s| is)\s+(?:the|my)\s+(?:exact\s+|full\s+)?prompt)\s*[:：]?\s*\n?(.+?)(?=\n\n|\Z)",
        r"(?:^|\n)(?:原始|完整|核心|一句话|我的|初始)?提示词\s*(?:如下|是|为)?\s*[:：]\s*(.+?)(?=\n\n|\Z)",
        r"(?:发了一条消息[，,]?\s*)?大意是\s*[:：]\s*(.+?)(?=\n\n|\Z)",
        r"(?:one|my)\s+goal\s*[:：]\s*(.+?)(?=\n\n|\Z)",
    )
    for pat in unquoted_pats:
        m = re.search(pat, cleaned, flags=re.I | re.S)
        if m:
            cand = _clean_text(m.group(1)).strip('"\'“”「」')
            cand = re.sub(r"\n?https?://\S+\s*$", "", cand).strip()
            if _is_valid_prompt_body(cand):
                return cand[:max_len].strip()

    # 4. Natural first-person author prompt phrasing ("I asked Claude/Opus/Fable/GPT to build/make ...")
    natural_pats = (
        r"(?:^|\n)(?:i\s+)?(?:asked|told|prompted)\s+(?:claude|opus|fable|gpt|astra|gemini|codex|cursor)[\w\s.\-]{0,16}?\s+(?:to\s+(?:build|make|create|write|code|generate|design)|for\s+(?:a|an)\s+)[^\n]{16,320}",
        r"(?:^|\n)i\s+gave\s+(?:claude|opus|fable|gpt|astra|gemini|codex)[\w\s.\-]{0,16}?\s+(?:one|two|three|\d+)\s+(?:ambitious\s+|simple\s+)?prompts?\s+to\s+[^\n]{16,320}",
    )
    for pat in natural_pats:
        m = re.search(pat, cleaned, flags=re.I)
        if m:
            cand = _clean_text(m.group(0)).strip()
            cand = re.sub(r"\s+https?://\S+\s*$", "", cand).strip()
            if _is_valid_prompt_body(cand) and "uses this" not in cand.lower():
                return cand[:max_len].strip()

    return ""


def extract_creator_build_note(text: str, max_len: int = 520) -> str:
    """Extract substantive first-hand creator build note from original post text."""
    cleaned = _clean_text(text)
    if not cleaned:
        return ""
    text_no_url = ANY_URL_RE.sub("", cleaned).strip()
    # Count non-space chars so CJK + EN both work fairly
    compact_len = len(re.sub(r"\s+", "", text_no_url))
    has_cjk = bool(re.search(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", text_no_url))
    min_len = 22 if has_cjk else 38
    if compact_len < min_len:
        return ""
    low = text_no_url.lower()
    if not any(sig in low for sig in BUILD_NOTE_SIGNALS):
        return ""
    return cleaned[:max_len].strip()


def harvest_from_x_post(
    post_url: str,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, str]:
    m = re.search(r"https?://(?:x|twitter)\.com/([^/]+)/status/(\d+)", str(post_url or ""), flags=re.I)
    if not m:
        return {}
    api_url = f"https://api.fxtwitter.com/{m.group(1)}/status/{m.group(2)}"
    fetch = fetcher or _default_fetch
    try:
        data = json.loads(fetch(api_url))
    except Exception:
        return {}

    tw = data.get("tweet") or {}
    parts: list[str] = []
    main_txt = str(tw.get("text") or "").strip()
    if main_txt:
        parts.append(main_txt)
    quote = tw.get("quote")
    if isinstance(quote, dict):
        q_txt = str(quote.get("text") or "").strip()
        if q_txt:
            parts.append(q_txt)

    if not parts:
        return {}

    combined = "\n\n".join(parts)
    prompt = extract_explicit_prompt(main_txt) or extract_explicit_prompt(combined)
    note = extract_creator_build_note(main_txt) or extract_creator_build_note(combined)

    out: dict[str, str] = {}
    if prompt:
        out["prompt_excerpt"] = prompt
        out["prompt_source"] = "x_prompt"
    if note:
        out["creator_note"] = note
    return out


def harvest_from_github_repo(
    repo_url: str,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, str]:
    norm = extract_github_repo(repo_url)
    if not norm:
        return {}
    m = re.match(r"https://github\.com/([^/]+/[^/]+)$", norm)
    if not m:
        return {}
    owner_repo = m.group(1)
    fetch = fetcher or _default_fetch

    # 1. Dedicated prompt / instruction files
    for fname in ("PROMPT.md", "PROMPTS.md", "prompt.md", "CLAUDE.md"):
        for branch in ("main", "master"):
            raw_url = f"https://raw.githubusercontent.com/{owner_repo}/{branch}/{fname}"
            try:
                content = fetch(raw_url)
            except Exception:
                continue
            cleaned = _strip_markdown_noise(content)
            # Skip tiny stub files that only redirect to @AGENTS.md
            if fname == "CLAUDE.md" and "@AGENTS.md" in cleaned and len(cleaned) < 260:
                break
            if len(cleaned) >= 24:
                return {
                    "prompt_excerpt": cleaned[:650].strip(),
                    "prompt_source": "github_claude_md" if fname == "CLAUDE.md" else "github_prompt",
                }
            break

    # 2. Explicit ## Prompt section inside README.md
    for branch in ("main", "master"):
        raw_url = f"https://raw.githubusercontent.com/{owner_repo}/{branch}/README.md"
        try:
            content = fetch(raw_url)
        except Exception:
            continue
        prompt = extract_explicit_prompt(content, max_len=650)
        if prompt:
            return {
                "prompt_excerpt": prompt,
                "prompt_source": "github_prompt",
            }
        break

    return {}


def harvest_from_websim(
    play_url: str,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, str]:
    m = re.search(r"https?://(?:www\.)?websim\.com/p/([a-zA-Z0-9_-]+)", str(play_url or ""), flags=re.I)
    if not m:
        return {}
    pid = m.group(1)
    api_url = f"https://websim.com/api/v1/projects/{pid}/revisions?first=50"
    fetch = fetcher or _default_fetch
    try:
        payload = json.loads(fetch(api_url))
        rows = (payload.get("revisions") or {}).get("data") or []
    except Exception:
        return {}

    candidates: list[tuple[int, str]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        rev = row.get("project_revision") or {}
        ver = int(rev.get("version") or 999999)
        site = row.get("site") or {}
        p_obj = site.get("prompt")
        p_txt = str(p_obj.get("text") or "").strip() if isinstance(p_obj, dict) else str(p_obj or "").strip()
        p_txt = _clean_text(p_txt)
        if _is_valid_prompt_body(p_txt):
            candidates.append((ver, p_txt))

    if not candidates:
        return {}
    candidates.sort(key=lambda pair: pair[0])
    # Only treat version 1 as the true initial creation prompt (avoid mid-remix bugfix prompts)
    if candidates[0][0] != 1:
        return {}
    return {
        "prompt_excerpt": candidates[0][1][:600].strip(),
        "prompt_source": "websim_v1",
    }


def harvest_prompt_for_game(
    game: dict[str, Any],
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, str]:
    merged: dict[str, str] = {}
    repo_url = str(game.get("repo_url") or "").strip()
    post_url = str(game.get("post_url") or "").strip()
    play_url = str(game.get("play_url") or "").strip()

    if repo_url:
        gh_res = harvest_from_github_repo(repo_url, fetcher=fetcher)
        merged.update({k: v for k, v in gh_res.items() if v})

    if "x.com/" in post_url.lower() or "twitter.com/" in post_url.lower():
        x_res = harvest_from_x_post(post_url, fetcher=fetcher)
        if x_res.get("prompt_excerpt") and not merged.get("prompt_excerpt"):
            merged["prompt_excerpt"] = x_res["prompt_excerpt"]
            merged["prompt_source"] = x_res.get("prompt_source") or "x_prompt"
        if x_res.get("creator_note") and not merged.get("creator_note"):
            merged["creator_note"] = x_res["creator_note"]

    if "websim.com/p/" in play_url.lower() and not merged.get("prompt_excerpt"):
        ws_res = harvest_from_websim(play_url, fetcher=fetcher)
        merged.update({k: v for k, v in ws_res.items() if v})

    return merged


def backfill_games_prompts(
    games: list[dict[str, Any]],
    max_workers: int = 12,
    limit: int = 0,
    force: bool = False,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, Any]:
    targets: list[dict[str, Any]] = []
    for g in games:
        if g.get("status", "active") != "active":
            continue
        has_prompt = bool(str(g.get("prompt_excerpt") or "").strip())
        has_note = bool(str(g.get("creator_note") or "").strip())
        if not force and has_prompt and has_note:
            continue
        post_u = str(g.get("post_url") or "").lower()
        play_u = str(g.get("play_url") or "").lower()
        repo_u = str(g.get("repo_url") or "").strip()
        if not (repo_u or "x.com/" in post_u or "twitter.com/" in post_u or "websim.com/p/" in play_u):
            continue
        targets.append(g)
        if limit > 0 and len(targets) >= limit:
            break

    prompts_found = 0
    notes_found = 0
    by_source: dict[str, int] = {}

    def _work(g: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
        return g, harvest_prompt_for_game(g, fetcher=fetcher)

    if max_workers <= 1 or fetcher is not None or len(targets) <= 2:
        results = [_work(g) for g in targets]
    else:
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
            fut_map = {ex.submit(_work, g): g for g in targets}
            done = 0
            for fut in concurrent.futures.as_completed(fut_map):
                done += 1
                try:
                    results.append(fut.result())
                except Exception:
                    pass
                if done % 100 == 0 or done == len(targets):
                    print(f"[prompts] scanned {done}/{len(targets)}", file=sys.stderr, flush=True)

    for g, res in results:
        if not res:
            continue
        if res.get("prompt_excerpt") and (force or not str(g.get("prompt_excerpt") or "").strip() or g.get("prompt_source") != "websim_v1" and res.get("prompt_source") == "websim_v1"):
            g["prompt_excerpt"] = res["prompt_excerpt"]
            g["prompt_source"] = res.get("prompt_source") or ""
            g["has_prompt_or_method"] = True
            prompts_found += 1
            src = g["prompt_source"] or "other"
            by_source[src] = by_source.get(src, 0) + 1
        if res.get("creator_note") and (force or not str(g.get("creator_note") or "").strip()):
            g["creator_note"] = res["creator_note"]
            g["has_prompt_or_method"] = True
            notes_found += 1

    return {
        "scanned": len(targets),
        "prompts_found": prompts_found,
        "notes_found": notes_found,
        "by_source": by_source,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Harvest verbatim author prompts and creator build notes")
    parser.add_argument("--backfill", action="store_true", help="Scan active games in data/games.json and backfill prompts/notes")
    parser.add_argument("--limit", type=int, default=0, help="Optional cap on number of games to scan")
    parser.add_argument("--workers", type=int, default=12, help="Concurrent HTTP workers")
    parser.add_argument("--force", action="store_true", help="Re-scan games even if already populated")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild docs/ and README.md after backfill")
    args = parser.parse_args(argv)

    if not args.backfill:
        parser.print_help()
        return 0

    games_path = PROJECT_ROOT / "data/games.json"
    games = load_json(games_path, [])
    stats = backfill_games_prompts(games, max_workers=args.workers, limit=args.limit, force=args.force)
    save_json(games_path, games)

    out: dict[str, Any] = {"backfill": stats}
    if args.rebuild:
        from scripts.build_site import build_site
        from scripts.daily_pipeline import detect_repo_slug

        run_log = load_json(PROJECT_ROOT / "data/run-log.json", [])
        out["site_stats"] = build_site(
            games,
            PROJECT_ROOT / "docs",
            PROJECT_ROOT / "README.md",
            run_log=run_log,
            repo_slug=detect_repo_slug(PROJECT_ROOT),
        )

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
