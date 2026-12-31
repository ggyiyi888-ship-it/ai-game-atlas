"""Sync a produced YouTube showcase episode into data/collections.json and optionally rebuild & push xiayxi.com."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

STUDIO_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = STUDIO_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_site import build_site
from scripts.common import load_json, save_json
from scripts.daily_pipeline import _safe_git_sync_and_push, detect_repo_slug
from video_studio.showcase_core import build_collection_entry


def sync_episode_collection(
    ep_path: Path,
    timeline_path: Path | None = None,
    root: Path = PROJECT_ROOT,
    do_build: bool = False,
    do_push: bool = False,
) -> dict:
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    timelines = json.loads(timeline_path.read_text(encoding="utf-8")) if (timeline_path and timeline_path.exists()) else []
    entry = build_collection_entry(ep, timelines)

    cols_path = root / "data" / "collections.json"
    existing = load_json(cols_path, [])
    if not isinstance(existing, list):
        existing = []
    filtered = [c for c in existing if isinstance(c, dict) and c.get("slug") != entry["slug"]]
    updated = [entry, *filtered]
    save_json(cols_path, updated)

    result: dict = {"synced_slug": entry["slug"], "item_count": len(entry["items"]), "total_collections": len(updated)}
    if do_build or do_push:
        games = load_json(root / "data" / "games.json", [])
        run_log = load_json(root / "data" / "run-log.json", [])
        stats = build_site(
            games,
            root / "docs",
            root / "README.md",
            run_log=run_log,
            repo_slug=detect_repo_slug(root),
            collections_path=cols_path,
        )
        result["site_stats"] = stats
    if do_push:
        msg = f"feat(collections): publish bilingual landing page for {entry['slug']} ({len(entry['items'])} picks)"
        result["git"] = _safe_git_sync_and_push(root, msg)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync showcase episode to data/collections.json and rebuild site")
    parser.add_argument("episode_json", type=str)
    parser.add_argument("timeline_json", type=str, nargs="?", default="")
    parser.add_argument("--build", action="store_true", help="Rebuild docs/ bilingual site")
    parser.add_argument("--push", action="store_true", help="Rebuild, commit safe paths, and push to GitHub Pages")
    args = parser.parse_args()

    tl_path = Path(args.timeline_json) if args.timeline_json else None
    res = sync_episode_collection(Path(args.episode_json), tl_path, do_build=args.build, do_push=args.push)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
