from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

# Ensure package import works whether invoked as `python scripts/daily_pipeline.py` or `-m scripts.daily_pipeline`
_THIS_ROOT = Path(__file__).resolve().parent.parent
if str(_THIS_ROOT) not in sys.path:
    sys.path.insert(0, str(_THIS_ROOT))

from scripts.build_site import build_site
from scripts.capture_gifs import ensure_game_hd_media, ensure_game_preview, is_valid_mp4
from scripts.collect_public import collect_from_cc0_lists, collect_public_candidates
from scripts.collect_x import collect_x_candidates
from scripts.creator_library import already_handled, approval_fields, collect_maxblade
from scripts.common import (
    PROJECT_ROOT,
    extract_github_repo,
    extract_tweet_id,
    is_duplicate,
    load_json,
    mark_seen,
    normalize_url,
    save_json,
    slugify_id,
)
from scripts.deep_guide_helper import fetch_repo_dossier, pick_next_deep_guide_target, validate_and_save_deep_guide
from scripts.enrich_and_verify import (
    check_url_live,
    heuristic_enrich,
    patrol_existing_games,
    prepare_candidates,
)
from scripts.harvest_prompts import harvest_prompt_for_game

SAFE_GIT_STAGE_PATHS: tuple[str, ...] = (
    "data/games.json",
    "data/deep_guides.json",
    "data/collections.json",
    "data/pending.json",
    "data/seen.json",
    "data/run-log.json",
    "docs",
    "config/creators.json",
    "README.md",
)


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def detect_repo_slug(root: Path) -> str:
    try:
        r = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=10,
        )
        if r.returncode != 0:
            return ""
        url = r.stdout.strip()
        m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", url)
        return m.group(1) if m else ""
    except Exception:
        return ""


def _safe_git_sync_and_push(root: Path, message: str) -> dict[str, Any]:
    res = {"pushed": False, "committed": False, "message": ""}
    try:
        has_remote = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=10,
        ).returncode == 0

        existing_paths = [p for p in SAFE_GIT_STAGE_PATHS if (root / p).exists()]
        add = subprocess.run(
            ["git", "add", "--"] + existing_paths,
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if add.returncode != 0:
            res["message"] = f"git add 失败: {add.stderr.strip()}"
            return res

        diff = subprocess.run(
            ["git", "diff", "--cached", "--quiet"],
            cwd=str(root),
            capture_output=True,
            timeout=15,
        )
        if diff.returncode == 0:
            res["message"] = "无新增变更需要提交"
            return res

        commit = subprocess.run(
            ["git", "commit", "-m", message],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if commit.returncode != 0:
            res["message"] = f"git commit 失败: {commit.stderr.strip()}"
            return res
        res["committed"] = True

        if has_remote:
            pull = subprocess.run(
                ["git", "pull", "--rebase", "--autostash", "origin", "main"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=60,
            )
            if pull.returncode != 0:
                res["message"] = f"git pull --rebase 失败: {pull.stderr.strip()}"
                return res

            push = subprocess.run(
                ["git", "push", "origin", "main"],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=60,
            )
            if push.returncode != 0:
                res["message"] = f"git push 失败: {push.stderr.strip()}"
                return res
            res["pushed"] = True
            res["message"] = "已提交并推送到 GitHub"
        else:
            res["message"] = "已本地提交（未配置 origin 远端）"
    except Exception as exc:
        res["message"] = f"git 同步异常: {exc}"
    return res


def _fetch_showcases(root: Path) -> dict[str, Any]:
    """Isolate optional dependencies and enforce a wall-clock limit across all requests."""
    temp_root = root / ".tmp"
    temp_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=temp_root, prefix="showcase-") as staging:
        path = Path(staging) / "leads.json"
        # Include the original reference videos only when the archive is first created.
        seed = ["--references"] if not (root / "data/showcase_candidates.json").exists() else []
        subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-m", "scripts.collect_showcases",
             "--recent", "2", "--limit", "80", "--retry-archive", *seed, "-o", str(path.resolve())],
            cwd=root, capture_output=True, check=True, timeout=120,
        )
        return load_json(path, {})


def _showcase_key(item: dict[str, Any]) -> tuple:
    post = str(item.get("post_url") or "")
    tweet = extract_tweet_id(post)
    if tweet:
        part = re.search(r"/video/(\d+)", post)
        return ("post", tweet, part[1] if part else "1")
    for field in ("play_url", "repo_url"):
        link = normalize_url(item.get(field))
        if link:
            return (field, link)
    source = item["sources"][0]
    return ("chapter", source["video_id"], source["timestamp"])


def _showcase_review(root: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Keep leads separate from the batch used by --auto-heuristic, even on retries."""
    path = root / "data/showcase_candidates.json"
    summary = {
        "status": "error", "file": str(path), "videos_checked": 0, "errors": 0,
        "instruction": "先核验 showcase_review 的作者、原作、试玩入口、预览和许可，再将确认项与原候选去重合并审选。"
                       "对照 showcase_follow_up 中的章节、原帖和作者主页追查无直链作品，未经核验不得发布。",
    }
    leads = []
    try:
        previous = load_json(path, {"videos": [], "candidates": []})
        existing = {_showcase_key(row): row for row in previous["candidates"]}
        videos = {video["videoId"]: video for video in previous["videos"]}
        # Backlogged items may have been approved or queued after the previous run.
        catalogs = []
        for status, filename in (("collected", "games.json"), ("pending", "pending.json")):
            keys: dict[str, Any] = {}
            for game in load_json(root / "data" / filename, []):
                mark_seen(game, keys)
            catalogs.append((status, keys))
        catalogs.append(("seen", load_json(root / "data/seen.json", {})))

        def classify(row):
            for label, keys in catalogs:
                if is_duplicate(row, [], keys):
                    return label
            return row["status"]

        leads = [dict(row, status=classify(row), verified=False) for row in existing.values()]
        fresh = _fetch_showcases(root)
        if not fresh.get("videos") and not fresh.get("skipped"):
            raise ValueError("no videos")
        now = _now_iso()
        current = {}
        for row in fresh["candidates"]:
            key = _showcase_key(row)
            old = current.get(key) or existing.get(key, {})
            # Missing metadata on a retry must not erase an earlier attribution or link.
            merged = {**row, **{k: v for k, v in old.items() if row.get(k) in ("", None, [])}}
            for field in ("sources", "evidence", "links", "follow_up"):
                values = list(row.get(field, []))
                values.extend(x for x in old.get(field, []) if x not in values)
                merged[field] = values
            if merged["status"] == "demo_only" and (merged.get("play_url") or merged.get("repo_url")):
                merged["status"] = "needs_review"
            current[key] = dict(merged, status=classify(merged), verified=False,
                                first_seen=old.get("first_seen") or now, last_seen=now)
        videos.update((video["videoId"], video) for video in fresh["videos"])
        leads = list(current.values()) + [x for x in leads if _showcase_key(x) not in current]
        errors = len(fresh.get("errors", []))
        save_json(path, {**fresh, "generated_at": now, "videos": list(videos.values()), "candidates": leads})
        summary.update(status="partial" if errors else "ok", videos_checked=len(fresh["videos"]), errors=errors)
    except Exception as exc:
        # Do not include request URLs or a child's stdout/stderr in the public log.
        summary.update(errors=1, warning=type(exc).__name__)
    # Keep distinct attributions on disk, but ask for only one review per play URL.
    by_game = {}
    # A game can be identifiable only by its chapter title, as with the folding mower.
    game_topics = re.compile(
        r"\b(?:games?|gameplay|kart|racing|rally|golf|shooter|playable|multiplayer|"
        r"fishing|survival|platformer|fps|mower|skateboarding|rpg|roguelike|arcade|puzzles?)\b"
        r"|游戏|割草机|竞速|赛车|试玩|生存|钓鱼|闯关|シューティング|ゲーム", re.I
    )

    def game_hint(row):
        return bool(game_topics.search(" ".join(str(row.get(k) or "") for k in ("title", "text"))))

    for row in leads:
        if row["status"] != "needs_review":
            continue
        key = normalize_url(row.get("play_url")) or _showcase_key(row)
        if key not in by_game:
            by_game[key] = {**row, "sources": list(row.get("sources", []))}
        else:
            refs = by_game[key]["sources"]
            refs.extend(x for x in row.get("sources", []) if x not in refs)
    review = sorted(by_game.values(), key=game_hint, reverse=True)
    summary.update(needs_review=len(review), demo_only=sum(row.get("status") == "demo_only" for row in leads))
    summary["follow_up"] = [
        {field: row.get(field) for field in ("title", "poster", "author", "post_url", "sources", "follow_up", "note")}
        for row in leads if row["status"] == "demo_only" and game_hint(row)
    ]
    return summary, review


def run_collect_stage(
    root: Path,
    skip_x: bool = False,
    bootstrap: bool = False,
    max_candidates: int = 30,
) -> dict[str, Any]:
    sources_cfg = load_json(root / "config/sources.json", {})
    queries_cfg = load_json(root / "config/queries.json", {})
    creators = load_json(root / "config/creators.json", [])
    existing_games = load_json(root / "data/games.json", [])
    seen = load_json(root / "data/seen.json", {"urls": {}, "repos": {}, "tweets": {}})

    x_items: list[dict[str, Any]] = []
    x_report: dict[str, Any] = {"status": "skipped", "message": "已通过 --skip-x 跳过 X 通道", "found": 0}
    if not skip_x:
        author_slots = 6 if bootstrap else 10
        if load_json(root / "config/showcase_channels.json", {}).get("maxblade"):
            # The X collector only visits a prefix. Keep all regular slots.
            creators = ["_MaxBlade"] + [c for c in creators if c.lstrip("@").casefold() != "_maxblade"]
            author_slots += 1
        print("[stage1] connecting Brave CDP for X collection...", file=sys.stderr, flush=True)
        x_items, x_report = collect_x_candidates(
            sources_cfg,
            queries_cfg,
            creators,
            max_queries=6 if not bootstrap else 4,
            max_creators=author_slots,
        )
        print(f"[stage1] X done: status={x_report.get('status')} found={len(x_items)} msg={x_report.get('message','')}", file=sys.stderr, flush=True)

    print("[stage1] collecting public sources (CC0 + GitHub + Show HN + itch.io + Spawn + Patch.gg + Websim + Devin Arcade + HF Spaces + Reddit + Astra Games + Frontier Games + Vibe Jam + OpenGame + Roam Here)...", file=sys.stderr, flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        creator = pool.submit(collect_maxblade, root)
        showcase = pool.submit(_showcase_review, root)
        pub_items, pub_report = collect_public_candidates(sources_cfg, queries_cfg, bootstrap=bootstrap)
        showcase_report, showcase_review = showcase.result()
        creator_report = creator.result()
    creator_review = creator_report.pop("review")
    creator_watch = creator_report.pop("watch")
    creator_watch["x_leads"] = [
        {k: item.get(k) for k in ("title", "post_url", "play_url", "extra_links")}
        for item in x_items if str(item.get("author") or "").lstrip("@").casefold() == "_maxblade"
        and not is_duplicate(item, existing_games, seen)
    ] if creator_report["status"] != "disabled" else []
    creator_report["mower_status"] = creator_watch["state"]
    print(f"[stage1] Max Blade {creator_report['status']}，待实测 {len(creator_review)} 款，"
          f"Grok 5 割草机 {creator_watch['state']}。{creator_report['instruction']}", file=sys.stderr)
    follow_up = showcase_report.pop("follow_up", [])
    showcase_report["follow_up_count"] = len(follow_up)
    if showcase_report["status"] != "ok":
        print("[stage1] WARNING: 合集采集未完全成功，保留历史线索，继续常规采集。"
              f" {showcase_report.get('warning', '')} errors={showcase_report['errors']}", file=sys.stderr)
    print(f"[stage1] YouTube 合集待核验 {len(showcase_review)} 条，另有 {len(follow_up)} 条游戏线索需要追查原作。{showcase_report['instruction']}", file=sys.stderr)
    print(
        f"[stage1] public done: cc0={pub_report.get('cc0_found')} gh={pub_report.get('github_found')} "
        f"hn={pub_report.get('show_hn_found')} itch={pub_report.get('itch_found')} spawn={pub_report.get('spawn_found')} "
        f"patch={pub_report.get('patch_gg_found')} websim={pub_report.get('websim_found')} "
        f"devin={pub_report.get('devin_arcade_found')} hf={pub_report.get('hf_spaces_found')} "
        f"reddit={pub_report.get('reddit_found')} astra={pub_report.get('astra_games_found')} "
        f"frontier={pub_report.get('frontier_games_found')} vibejam={pub_report.get('vibejam_found')} "
        f"og={pub_report.get('opengame_found')} roam={pub_report.get('roamhere_found')} errs={len(pub_report.get('errors',[]))}",
        file=sys.stderr,
        flush=True,
    )
    raw = x_items + pub_items

    print(f"[stage1] verifying up to {max_candidates} candidates concurrently...", file=sys.stderr, flush=True)
    kept, rejected = prepare_candidates(
        raw,
        existing_games=existing_games,
        seen=seen,
        tracked_creators=set(creators),
        sources_cfg=sources_cfg,
        max_candidates=max_candidates,
        fetch_readme=True,
    )

    payload = {
        "generated_at": _now_iso(),
        "bootstrap": bootstrap,
        "maxblade_watch": creator_watch,
        "maxblade_report": creator_report,
        "maxblade_review": creator_review,
        "x_report": x_report,
        "public_report": pub_report,
        "showcase_report": showcase_report,
        "showcase_review": showcase_review,
        "showcase_follow_up": follow_up,
        "candidates": kept,
        "rejected_count": len(rejected),
        "rejected_sample": rejected[:20],
    }
    save_json(root / "data/candidates.json", payload)
    return {
        "candidates_count": len(kept),
        "maxblade_report": creator_report,
        "maxblade_watch": creator_watch,
        "rejected_count": len(rejected),
        "x_report": x_report,
        "public_report": pub_report,
        "showcase_report": showcase_report,
        "candidates_file": str(root / "data/candidates.json"),
    }


def _normalize_approved_entry(item: dict[str, Any], used_ids: set[str], today: str) -> dict[str, Any]:
    title = str(item.get("title") or "").strip() or str(item.get("play_url") or "")
    raw_id = str(item.get("id") or "").strip()
    gid = raw_id if (raw_id and raw_id not in used_ids) else slugify_id(title, used_ids)
    used_ids.add(gid)

    play_url = normalize_url(item.get("play_url"))
    repo_url = extract_github_repo(item.get("repo_url")) or extract_github_repo(play_url)
    post_url = normalize_url(item.get("post_url"))

    return {
        "id": gid,
        "title": title,
        "title_zh": str(item.get("title_zh") or title).strip(),
        "play_url": play_url,
        "repo_url": repo_url,
        "is_open_source": bool(item.get("is_open_source") or repo_url),
        "post_url": post_url,
        "source_channel": str(item.get("source_channel") or "public"),
        "author": str(item.get("author") or "").strip(),
        "author_url": str(item.get("author_url") or "").strip(),
        "models": list(item.get("models") or ["AI 辅助编程"]),
        "tech_stack": list(item.get("tech_stack") or ["HTML5 / JS"]),
        "genre": str(item.get("genre") or "其他"),
        "summary_zh": str(item.get("summary_zh") or "").strip(),
        "how_it_was_made": str(item.get("how_it_was_made") or "").strip(),
        "has_prompt_or_method": bool(item.get("has_prompt_or_method") or item.get("how_it_was_made") or item.get("prompt_excerpt")),
        "prompt_excerpt": str(item.get("prompt_excerpt") or "").strip(),
        "prompt_source": str(item.get("prompt_source") or "").strip(),
        "creator_note": str(item.get("creator_note") or "").strip(),
        "extra_links": list(item.get("extra_links") or []),
        "video_url": str(item.get("video_url") or "").strip(),
        "image_url": str(item.get("image_url") or "").strip(),
        "preview_gif_url": str(item.get("preview_gif_url") or "").strip(),
        "gif": str(item.get("gif") or ""),
        "preview_video": str(item.get("preview_video") or ""),
        "preview_poster": str(item.get("preview_poster") or ""),
        "likes": int(item.get("likes") or 0),
        "stars": int(item.get("stars") or 0),
        "posted_at": str(item.get("posted_at") or today)[:10],
        "added_at": str(item.get("added_at") or today)[:10],
        "last_checked_at": str(item.get("last_checked_at") or today)[:10],
        "http_status": int(item.get("http_status") or 200),
        "fail_count": int(item.get("fail_count") or 0),
        "status": str(item.get("status") or "active"),
        **approval_fields(item),
    }


def _has_valid_preview_video(root: Path, norm: dict[str, Any]) -> bool:
    vid_rel = str(norm.get("preview_video") or "").strip().lstrip("/")
    if not vid_rel:
        return False
    return is_valid_mp4(root / "docs" / vid_rel)


def _cleanup_skipped_media(root: Path, norm: dict[str, Any]) -> None:
    docs_root = (root / "docs").resolve()
    for key in ("preview_video", "preview_poster", "gif"):
        rel = str(norm.get(key) or "").strip().lstrip("/")
        if not rel or rel == "assets/no-preview.svg":
            continue
        target = (root / "docs" / rel).resolve()
        try:
            target.relative_to(docs_root)
        except ValueError:
            continue
        if target.exists() and target.is_file():
            try:
                target.unlink()
            except OSError:
                pass


def run_commit_batch(
    root: Path,
    batch_path: Path,
    review_mode: bool = False,
    max_new: int = 15,
    skip_gifs: bool = False,
    do_push: bool = False,
    patrol_batch: int = 0,
    x_status: str = "",
) -> dict[str, Any]:
    today = _today()
    raw_batch = load_json(batch_path, [])
    entries = raw_batch if isinstance(raw_batch, list) else raw_batch.get("games", [])

    games = load_json(root / "data/games.json", [])
    pending = load_json(root / "data/pending.json", [])
    seen = load_json(root / "data/seen.json", {"urls": {}, "repos": {}, "tweets": {}})
    creators = load_json(root / "config/creators.json", [])
    run_log = load_json(root / "data/run-log.json", [])

    used_ids = {str(g.get("id")) for g in games if g.get("id")} | {str(g.get("id")) for g in pending if g.get("id")}
    creators_lower = {c.lstrip("@").lower() for c in creators}

    if review_mode:
        pending_added = 0
        for item in entries:
            if pending_added >= max_new:
                break
            if already_handled(item, games + pending, seen):
                continue
            norm = _normalize_approved_entry(item, used_ids, today)
            if not norm["play_url"]:
                continue
            pending.append(norm)
            pending_added += 1
        save_json(root / "data/pending.json", pending)
        return {"pending_added": pending_added, "published_added": 0, "total_pending": len(pending)}

    published_added = 0
    open_source_added = 0
    skipped_no_video = 0
    assets_dir = root / "docs" / "assets"
    eligible: list[dict[str, Any]] = []
    creator_pending = {p["id"]: p for p in pending if p.get("id") and p.get("source_channel") == "maxblade"}
    for item in entries:
        if already_handled(item, games + eligible, seen):
            continue
        previous = creator_pending.get(item.get("id"))
        if previous and item.get("source_channel") == "maxblade":
            if normalize_url(previous.get("play_url")) != normalize_url(item.get("play_url")):
                continue
            used_ids.discard(previous["id"])
        norm = _normalize_approved_entry(item, used_ids, today)
        if not norm["play_url"]:
            continue
        eligible.append(norm)

    def _accept_entry(norm: dict[str, Any]) -> None:
        nonlocal published_added, open_source_added
        if not norm.get("gif"):
            norm["gif"] = "assets/no-preview.svg"
        games.append(norm)
        mark_seen(norm, seen, "accepted")
        published_added += 1
        if norm["is_open_source"]:
            open_source_added += 1
        # Grow tracked X creator list automatically
        if "x.com/" in norm.get("post_url", "") and norm.get("author"):
            handle = norm["author"].lstrip("@").strip()
            if handle and handle.lower() not in creators_lower:
                creators.append(handle)
                creators_lower.add(handle.lower())

    def _generate_wave_media(wave: list[dict[str, Any]]) -> None:
        fast_items = [
            n
            for n in wave
            if not n.get("preview_video") and not n.get("preview_poster") and (n.get("video_url") or n.get("image_url") or n.get("preview_gif_url") or "patch.gg" in str(n.get("play_url") or "").lower() or "spawn.co" in str(n.get("play_url") or "").lower())
        ]
        slow_items = [
            n
            for n in wave
            if not n.get("preview_video") and not n.get("preview_poster") and n not in fast_items
        ]
        if fast_items:
            print(f"[media] generating {len(fast_items)} HD previews (6 workers)...", file=sys.stderr, flush=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
                fut_map = {ex.submit(ensure_game_hd_media, n, assets_dir): n for n in fast_items}
                done_cnt = 0
                for fut in concurrent.futures.as_completed(fut_map):
                    n = fut_map[fut]
                    done_cnt += 1
                    try:
                        vid_rel, pos_rel = fut.result()
                        n["preview_video"] = vid_rel
                        n["preview_poster"] = pos_rel
                        if pos_rel:
                            n["gif"] = pos_rel
                    except Exception:
                        n["gif"] = "assets/no-preview.svg"
                    if done_cnt % 25 == 0 or done_cnt == len(fast_items):
                        print(f"[media] fast {done_cnt}/{len(fast_items)}", file=sys.stderr, flush=True)
        for idx, n in enumerate(slow_items, 1):
            print(f"[media] page {idx}/{len(slow_items)} {n['id']} ...", file=sys.stderr, flush=True)
            try:
                vid_rel, pos_rel = ensure_game_hd_media(n, assets_dir)
                n["preview_video"] = vid_rel
                n["preview_poster"] = pos_rel
                if pos_rel:
                    n["gif"] = pos_rel
            except Exception:
                n["preview_video"] = ""
                n["preview_poster"] = ""

    if skip_gifs:
        for norm in eligible:
            if published_added >= max_new:
                break
            if norm["source_channel"] == "maxblade" and not _has_valid_preview_video(root, norm):
                skipped_no_video += 1
                continue
            _accept_entry(norm)
    else:
        cursor = 0
        wave_idx = 0
        while published_added < max_new and cursor < len(eligible):
            needed = max_new - published_added
            wave = eligible[cursor : cursor + needed]
            cursor += len(wave)
            wave_idx += 1
            if wave_idx > 1:
                print(
                    f"[media] backfill wave {wave_idx}: trying {len(wave)} more candidates "
                    f"(published={published_added}/{max_new}, skipped={skipped_no_video})",
                    file=sys.stderr,
                    flush=True,
                )
            _generate_wave_media(wave)
            for norm in wave:
                if not _has_valid_preview_video(root, norm):
                    _cleanup_skipped_media(root, norm)
                    mark_seen(norm, seen, "no_video")
                    skipped_no_video += 1
                    print(f"[media] skip {norm['id']}: no valid preview video", file=sys.stderr, flush=True)
                    continue
                if norm["source_channel"] != "maxblade" and (not norm.get("prompt_excerpt") or not norm.get("creator_note")):
                    try:
                        h_res = harvest_prompt_for_game(norm)
                        if h_res.get("prompt_excerpt") and not norm.get("prompt_excerpt"):
                            norm["prompt_excerpt"] = h_res["prompt_excerpt"]
                            norm["prompt_source"] = h_res.get("prompt_source") or ""
                            norm["has_prompt_or_method"] = True
                        if h_res.get("creator_note") and not norm.get("creator_note"):
                            norm["creator_note"] = h_res["creator_note"]
                            norm["has_prompt_or_method"] = True
                    except Exception:
                        pass
                _accept_entry(norm)
                if published_added >= max_new:
                    break

    patrol_stats = {"checked": 0, "failed": 0, "archived": 0}
    if patrol_batch > 0 and games:
        patrol_stats = patrol_existing_games(games, today=today, batch_size=patrol_batch)

    save_json(root / "data/games.json", games)
    promoted = {g["id"] for g in games if g.get("source_channel") == "maxblade"
                and g.get("id") in creator_pending and g.get("status") == "active"
                and normalize_url(g["play_url"]) == normalize_url(creator_pending[g["id"]].get("play_url"))}
    if promoted:
        save_json(root / "data/pending.json", [p for p in pending if p.get("id") not in promoted])
    save_json(root / "data/seen.json", seen)
    save_json(root / "config/creators.json", creators)

    repo_slug = detect_repo_slug(root)
    site_stats = build_site(games, root / "docs", root / "README.md", run_log=run_log, repo_slug=repo_slug)

    entry_log = {
        "run_at": _now_iso(),
        "published_added": published_added,
        "open_source_added": open_source_added,
        "skipped_no_video": skipped_no_video,
        "total_active": site_stats["active_count"],
        "patrol": patrol_stats,
        "x_status": x_status or "unspecified",
    }
    run_log.append(entry_log)
    save_json(root / "data/run-log.json", run_log[-60:])

    git_result = {"pushed": False, "committed": False, "message": "未请求自动推送"}
    if do_push:
        msg = f"data({today}): +{published_added} games ({open_source_added} open-source), total {site_stats['active_count']}"
        git_result = _safe_git_sync_and_push(root, msg)

    return {
        "published_added": published_added,
        "open_source_added": open_source_added,
        "skipped_no_video": skipped_no_video,
        "pending_added": 0,
        "site_stats": site_stats,
        "patrol": patrol_stats,
        "git": git_result,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI Game Atlas daily collection and publishing pipeline")
    parser.add_argument("--collect", action="store_true", help="Stage 1: collect and verify candidates into data/candidates.json")
    parser.add_argument("--commit-batch", type=str, default="", help="Stage 3: commit reviewed JSON batch into site")
    parser.add_argument("--pick-deep-guide", action="store_true", help="Pick next uncovered open-source game and fetch GitHub source dossier into data/deep_guide_dossier.json")
    parser.add_argument("--save-deep-guide", type=str, default="", help="Validate and merge bilingual deep-dive guide JSON into data/deep_guides.json and rebuild site")
    parser.add_argument("--auto-heuristic", action="store_true", help="All-in-one script-only mode using rule-based summaries")
    parser.add_argument("--import-cc0-all", action="store_true", help="Import all remaining live games from all configured CC0 lists")
    parser.add_argument("--build-only", action="store_true", help="Rebuild docs/ and README.md from existing data/games.json")
    parser.add_argument("--bootstrap", action="store_true", help="Bootstrap seed collection mode (broader limits)")
    parser.add_argument("--review", action="store_true", help="Write approved batch to data/pending.json instead of publishing")
    parser.add_argument("--skip-x", action="store_true", help="Skip Brave CDP X collection")
    parser.add_argument("--skip-gifs", action="store_true", help="Skip GIF capture (use existing or placeholder)")
    parser.add_argument("--push", action="store_true", help="Commit and push safe paths to GitHub origin")
    parser.add_argument("--no-push", action="store_true", help="Explicitly disable git push")
    parser.add_argument("--max-new", type=int, default=15, help="Max newly added games per commit run")
    parser.add_argument("--max-candidates", type=int, default=55, help="Max verified candidates kept in Stage 1")
    parser.add_argument("--patrol", type=int, default=0, help="Number of existing active games to liveness-patrol")
    args = parser.parse_args(argv)

    root = PROJECT_ROOT
    do_push = bool(args.push and not args.no_push)

    if args.build_only:
        games = load_json(root / "data/games.json", [])
        run_log = load_json(root / "data/run-log.json", [])
        stats = build_site(games, root / "docs", root / "README.md", run_log=run_log, repo_slug=detect_repo_slug(root))
        git_res = {"pushed": False, "committed": False, "message": "未请求自动推送"}
        if do_push:
            git_res = _safe_git_sync_and_push(root, f"docs({_today()}): rebuild site ({stats['active_count']} games, {stats['deep_guide_count']} deep guides)")
        print(json.dumps({"action": "build_only", "site_stats": stats, "git": git_res}, ensure_ascii=False, indent=2))
        return 0

    if args.pick_deep_guide:
        games = load_json(root / "data/games.json", [])
        existing = load_json(root / "data/deep_guides.json", {})
        target = pick_next_deep_guide_target(games, existing, today=_today())
        if not target:
            print(json.dumps({"picked": False, "message": "所有开源游戏均已完成深度精读"}, ensure_ascii=False, indent=2))
            return 0
        dossier = fetch_repo_dossier(target)
        dossier_path = root / "data/deep_guide_dossier.json"
        save_json(dossier_path, dossier)
        print(
            json.dumps(
                {
                    "picked": True,
                    "game_id": target["id"],
                    "title": target.get("title"),
                    "repo_url": dossier["game"]["repo_url"],
                    "dossier_file": str(dossier_path),
                    "source_files": [s["path"] for s in dossier["source_samples"]],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.save_deep_guide:
        payload = load_json(Path(args.save_deep_guide), {})
        save_res = validate_and_save_deep_guide(root, payload)
        games = load_json(root / "data/games.json", [])
        run_log = load_json(root / "data/run-log.json", [])
        stats = build_site(games, root / "docs", root / "README.md", run_log=run_log, repo_slug=detect_repo_slug(root))
        git_res = {"pushed": False, "committed": False, "message": "未请求自动推送"}
        if do_push:
            msg = f"docs({_today()}): add bilingual deep-dive guide for {save_res['game_id']} (total {stats['deep_guide_count']} deep guides)"
            git_res = _safe_git_sync_and_push(root, msg)
        print(json.dumps({"deep_guide": save_res, "site_stats": stats, "git": git_res}, ensure_ascii=False, indent=2))
        return 0

    if args.collect:
        cap = args.max_candidates if not args.bootstrap else max(args.max_candidates, 60)
        res = run_collect_stage(root, skip_x=args.skip_x, bootstrap=args.bootstrap, max_candidates=cap)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.commit_batch:
        cand_meta = load_json(root / "data/candidates.json", {})
        x_status = str((cand_meta.get("x_report") or {}).get("status") or "")
        res = run_commit_batch(
            root,
            Path(args.commit_batch),
            review_mode=args.review,
            max_new=args.max_new,
            skip_gifs=args.skip_gifs,
            do_push=do_push,
            patrol_batch=args.patrol,
            x_status=x_status,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.import_cc0_all:
        sources_cfg = load_json(root / "config/sources.json", {})
        games = load_json(root / "data/games.json", [])
        seen = load_json(root / "data/seen.json", {"urls": {}, "repos": {}, "tweets": {}})
        blocked = list(sources_cfg.get("blocked_domains") or [])

        print("[cc0-all] fetching all configured CC0 lists...", file=sys.stderr, flush=True)
        raw_items, errs = collect_from_cc0_lists(sources_cfg.get("cc0_lists") or [], limit_per_list=1000)
        deduped: list[dict[str, Any]] = []
        batch_urls: set[str] = set()
        for item in raw_items:
            if is_duplicate(item, games, seen):
                continue
            p_url = normalize_url(item.get("play_url"))
            if not p_url or p_url in batch_urls:
                continue
            host = re.sub(r"^https?://", "", p_url).split("/", 1)[0].lower()
            if any(host == d or host.endswith("." + d) for d in blocked):
                continue
            batch_urls.add(p_url)
            deduped.append(item)

        print(f"[cc0-all] {len(raw_items)} raw -> {len(deduped)} new unique; checking HTTP liveness (16 workers)...", file=sys.stderr, flush=True)
        live_items: list[dict[str, Any]] = []
        dead_count = 0

        def _chk(it: dict[str, Any]) -> tuple[dict[str, Any], bool, int]:
            ok, code, _ = check_url_live(it["play_url"], timeout=8)
            return it, ok, code

        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
            done_chk = 0
            for it, ok, code in ex.map(_chk, deduped):
                done_chk += 1
                if ok:
                    it["http_status"] = code
                    live_items.append(it)
                else:
                    dead_count += 1
                if done_chk % 100 == 0 or done_chk == len(deduped):
                    print(f"[cc0-all] verified {done_chk}/{len(deduped)} (live={len(live_items)} dead={dead_count})", file=sys.stderr, flush=True)

        existing_ids = {str(g.get("id")) for g in games if g.get("id")}
        enriched = heuristic_enrich(live_items, existing_ids, _today())
        batch_file = root / "data/approved_batch.json"
        save_json(batch_file, enriched)
        p_res = run_commit_batch(
            root,
            batch_file,
            review_mode=False,
            max_new=len(enriched) + 10,
            skip_gifs=args.skip_gifs,
            do_push=do_push,
            patrol_batch=0,
            x_status="cc0_bulk_import",
        )
        print(
            json.dumps(
                {
                    "raw_cc0": len(raw_items),
                    "new_unique": len(deduped),
                    "live_verified": len(live_items),
                    "dead_skipped": dead_count,
                    "list_errors": errs,
                    "commit": p_res,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.auto_heuristic:
        cap = args.max_candidates if not args.bootstrap else max(args.max_candidates, 60)
        c_res = run_collect_stage(root, skip_x=args.skip_x, bootstrap=args.bootstrap, max_candidates=cap)
        cand_data = load_json(root / "data/candidates.json", {})
        games = load_json(root / "data/games.json", [])
        existing_ids = {str(g.get("id")) for g in games if g.get("id")}
        enriched = heuristic_enrich(cand_data.get("candidates", []), existing_ids, _today())
        batch_file = root / "data/approved_batch.json"
        save_json(batch_file, enriched)
        p_res = run_commit_batch(
            root,
            batch_file,
            review_mode=args.review,
            max_new=args.max_new,
            skip_gifs=args.skip_gifs,
            do_push=do_push,
            patrol_batch=args.patrol,
            x_status=str((c_res.get("x_report") or {}).get("status") or ""),
        )
        print(json.dumps({"collect": c_res, "commit": p_res}, ensure_ascii=False, indent=2))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
