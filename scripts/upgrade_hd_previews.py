from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
from pathlib import Path
from typing import Any

_THIS_ROOT = Path(__file__).resolve().parent.parent
if str(_THIS_ROOT) not in sys.path:
    sys.path.insert(0, str(_THIS_ROOT))

from scripts.build_site import build_site
from scripts.capture_gifs import (
    capture_page_to_hd_preview,
    clip_video_to_hd_preview,
    download_cover_to_webp,
    ensure_game_hd_media,
    is_blank_or_uniform_image,
)
from scripts.common import PROJECT_ROOT, extract_github_repo, load_json, save_json
from scripts.daily_pipeline import _safe_git_sync_and_push, detect_repo_slug


def upgrade_all_to_hd(
    root: Path,
    video_workers: int = 8,
    upgrade_pages: bool = True,
    do_push: bool = False,
) -> dict[str, Any]:
    games = load_json(root / "data/games.json", [])
    assets_dir = root / "docs" / "assets"
    media_dir = assets_dir / "media"
    media_dir.mkdir(parents=True, exist_ok=True)

    active = [g for g in games if g.get("status", "active") == "active"]
    with_video = [g for g in active if str(g.get("video_url") or "").strip()]
    with_cover = [g for g in active if not str(g.get("video_url") or "").strip() and str(g.get("image_url") or "").strip()]
    page_only = [g for g in active if not str(g.get("video_url") or "").strip() and not str(g.get("image_url") or "").strip()]

    print(
        f"[hd-upgrade] active={len(active)} video_games={len(with_video)} cover_games={len(with_cover)} page_games={len(page_only)}",
        file=sys.stderr,
        flush=True,
    )

    upgraded_vid = 0
    failed_vid = 0

    def _do_video(g: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        gid = str(g["id"])
        mp4_p = media_dir / f"{gid}.mp4"
        pos_p = media_dir / f"{gid}.webp"
        if mp4_p.exists() and mp4_p.stat().st_size > 2000 and pos_p.exists() and pos_p.stat().st_size > 400:
            return g, True
        ok = clip_video_to_hd_preview(str(g["video_url"]), mp4_p, pos_p)
        return g, ok

    with concurrent.futures.ThreadPoolExecutor(max_workers=video_workers) as ex:
        futs = [ex.submit(_do_video, g) for g in with_video]
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            done += 1
            g, ok = fut.result()
            gid = str(g["id"])
            if ok:
                upgraded_vid += 1
                g["preview_video"] = f"assets/media/{gid}.mp4"
                if (media_dir / f"{gid}.webp").exists():
                    g["preview_poster"] = f"assets/media/{gid}.webp"
                    g["gif"] = f"assets/media/{gid}.webp"
            else:
                failed_vid += 1
            if done % 50 == 0 or done == len(with_video):
                print(
                    f"[hd-upgrade] videos {done}/{len(with_video)} (ok={upgraded_vid} fail={failed_vid})",
                    file=sys.stderr,
                    flush=True,
                )

    upgraded_cover = 0
    for g in with_cover:
        gid = str(g["id"])
        pos_p = media_dir / f"{gid}.webp"
        if pos_p.exists() and pos_p.stat().st_size > 400:
            ok = True
        else:
            ok = download_cover_to_webp(str(g["image_url"]), pos_p, max_bytes=120000)
        if ok:
            upgraded_cover += 1
            g["preview_poster"] = f"assets/media/{gid}.webp"
            g["gif"] = f"assets/media/{gid}.webp"

    upgraded_pages = 0
    if upgrade_pages and page_only:
        print(f"[hd-upgrade] capturing {len(page_only)} browser-only games at 640p (2 workers)...", file=sys.stderr, flush=True)

        def _do_page(g: dict[str, Any]) -> tuple[dict[str, Any], bool, bool]:
            gid = str(g["id"])
            mp4_p = media_dir / f"{gid}.mp4"
            pos_p = media_dir / f"{gid}.webp"
            if mp4_p.exists() and mp4_p.stat().st_size > 2000:
                return g, True, pos_p.exists()
            ok_m, ok_p = capture_page_to_hd_preview(str(g.get("play_url") or ""), mp4_p, pos_p)
            return g, ok_m, ok_p

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            futs = [ex.submit(_do_page, g) for g in page_only]
            done = 0
            for fut in concurrent.futures.as_completed(futs):
                done += 1
                g, ok_m, ok_p = fut.result()
                gid = str(g["id"])
                if ok_m:
                    g["preview_video"] = f"assets/media/{gid}.mp4"
                if ok_p:
                    g["preview_poster"] = f"assets/media/{gid}.webp"
                    g["gif"] = f"assets/media/{gid}.webp"
                if ok_m or ok_p:
                    upgraded_pages += 1
                if done % 20 == 0 or done == len(page_only):
                    print(f"[hd-upgrade] pages {done}/{len(page_only)} (ok={upgraded_pages})", file=sys.stderr, flush=True)

    referenced = set()
    for g in active:
        for k in ("gif", "preview_poster", "preview_video"):
            val = str(g.get(k) or "")
            if val:
                referenced.add((root / "docs" / val).resolve())

    removed_legacy = 0
    gifs_dir = assets_dir / "gifs"
    if gifs_dir.exists():
        for old_file in list(gifs_dir.glob("*")):
            if old_file.resolve() not in referenced:
                old_file.unlink()
                removed_legacy += 1

    save_json(root / "data/games.json", games)
    run_log = load_json(root / "data/run-log.json", [])
    stats = build_site(games, root / "docs", root / "README.md", run_log=run_log, repo_slug=detect_repo_slug(root))

    media_files = list(media_dir.glob("*"))
    gif_files = list(gifs_dir.glob("*")) if gifs_dir.exists() else []
    total_mb = (sum(p.stat().st_size for p in media_files) + sum(p.stat().st_size for p in gif_files)) / 1024 / 1024

    git_res = {"pushed": False, "committed": False, "message": "未请求推送"}
    if do_push:
        git_res = _safe_git_sync_and_push(
            root,
            f"feat: upgrade previews to crisp 640p H.264 MP4 + WebP posters ({upgraded_vid + upgraded_pages} HD videos)",
        )

    return {
        "upgraded_video_games": upgraded_vid,
        "failed_video_games": failed_vid,
        "upgraded_cover_games": upgraded_cover,
        "upgraded_page_games": upgraded_pages,
        "removed_legacy_gifs": removed_legacy,
        "total_assets_mb": round(total_mb, 2),
        "site_stats": stats,
        "git": git_res,
    }


def repair_missing_and_suspect_media(
    root: Path,
    workers: int = 4,
    do_push: bool = False,
) -> dict[str, Any]:
    games = load_json(root / "data/games.json", [])
    assets_dir = root / "docs" / "assets"
    media_dir = assets_dir / "media"
    active = [g for g in games if g.get("status", "active") == "active"]

    targets: list[dict[str, Any]] = []
    reasons: dict[str, str] = {}
    for g in active:
        gid = str(g["id"])
        p_rel = str(g.get("preview_poster") or g.get("gif") or "")
        p_file = root / "docs" / p_rel if p_rel else None
        is_gh_play = bool(extract_github_repo(g.get("play_url")))
        if not g.get("preview_video"):
            targets.append(g)
            reasons[gid] = "no_video"
        elif is_gh_play and not g.get("video_url"):
            targets.append(g)
            reasons[gid] = "github_code_page"
        elif not g.get("video_url") and (p_file is None or not p_file.exists() or p_file.suffix == ".svg" or is_blank_or_uniform_image(p_file)):
            targets.append(g)
            reasons[gid] = "suspect_blank_or_cloudflare"

    print(f"[repair] repairing {len(targets)} games (reasons={dict((r, sum(1 for v in reasons.values() if v==r)) for r in set(reasons.values()))})", file=sys.stderr, flush=True)

    fixed_video = 0
    fixed_poster_only = 0
    still_fallback = 0

    def _fix_one(g: dict[str, Any]) -> tuple[dict[str, Any], str, str]:
        vid_rel, pos_rel = ensure_game_hd_media(g, assets_dir, force_refresh=True)
        return g, vid_rel, pos_rel

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_fix_one, g) for g in targets]
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            done += 1
            g, vid_rel, pos_rel = fut.result()
            g["preview_video"] = vid_rel
            g["preview_poster"] = pos_rel
            if pos_rel:
                g["gif"] = pos_rel
            if vid_rel:
                fixed_video += 1
            elif pos_rel and not pos_rel.endswith("no-preview.svg"):
                fixed_poster_only += 1
            else:
                still_fallback += 1
            if done % 10 == 0 or done == len(targets):
                print(
                    f"[repair] {done}/{len(targets)} (new_video={fixed_video} poster_only={fixed_poster_only} fallback={still_fallback})",
                    file=sys.stderr,
                    flush=True,
                )

    # Clean up unreferenced files in gifs/ and media/
    referenced = set()
    for g in active:
        for k in ("gif", "preview_poster", "preview_video"):
            val = str(g.get(k) or "")
            if val:
                referenced.add((root / "docs" / val).resolve())
    for d in (assets_dir / "gifs", media_dir):
        if d.exists():
            for f in list(d.glob("*")):
                if f.resolve() not in referenced:
                    f.unlink()

    save_json(root / "data/games.json", games)
    run_log = load_json(root / "data/run-log.json", [])
    stats = build_site(games, root / "docs", root / "README.md", run_log=run_log, repo_slug=detect_repo_slug(root))
    total_with_vid = sum(1 for g in active if g.get("preview_video"))

    git_res = {"pushed": False, "committed": False, "message": "未请求推送"}
    if do_push:
        git_res = _safe_git_sync_and_push(
            root,
            f"fix: guard against Cloudflare/blank captures and repair {len(targets)} missing/suspect previews ({total_with_vid}/{len(active)} videos)",
        )

    return {
        "repaired_targets": len(targets),
        "new_hd_videos": fixed_video,
        "clean_poster_only": fixed_poster_only,
        "fallback_svg": still_fallback,
        "total_active": len(active),
        "total_with_video": total_with_vid,
        "site_stats": stats,
        "git": git_res,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Upgrade existing game previews to crisp 640p HD MP4 + WebP posters")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--skip-pages", action="store_true")
    parser.add_argument("--repair-gaps", action="store_true", help="Repair missing videos and Cloudflare/blank/white captures")
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    if args.repair_gaps:
        res = repair_missing_and_suspect_media(PROJECT_ROOT, workers=min(args.workers, 4), do_push=args.push)
    else:
        res = upgrade_all_to_hd(PROJECT_ROOT, video_workers=args.workers, upgrade_pages=not args.skip_pages, do_push=args.push)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
