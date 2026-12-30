"""Repair all missing, static, undecodable, or Spawn-popup preview videos across data/games.json.

Every active game is audited for a decodable, genuinely animated MP4 preview.
Broken cards are repaired via Spawn.co official MP4 trailers, X post videos,
itch.io galleries, GitHub README media, or interactive Playwright capture.
Any game that still cannot yield a real animated preview video is cleanly archived
so 100% of visible cards on the site display real gameplay videos.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from scripts.capture_gifs import ensure_game_hd_media, is_valid_mp4  # noqa: E402


def inspect_video_health(mp4_path: Path | None) -> tuple[bool, str]:
    """Return (is_healthy, reason) for a preview MP4."""
    if mp4_path is None or not mp4_path.exists() or mp4_path.stat().st_size < 2000:
        return False, "missing"
    if not is_valid_mp4(mp4_path):
        return False, "undecodable"

    cap = cv2.VideoCapture(str(mp4_path))
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    frames = []
    if n_frames >= 2:
        for frac in (0.1, 0.35, 0.65, 0.9):
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(n_frames - 1, int(n_frames * frac)))
            ok, fr = cap.read()
            if ok:
                frames.append(cv2.resize(fr, (160, 90)))
    cap.release()
    if len(frames) < 2:
        return False, "undecodable_frames"

    diffs = [float(np.abs(frames[i].astype(np.float32) - frames[i + 1].astype(np.float32)).mean()) for i in range(len(frames) - 1)]
    max_diff = max(diffs)
    arr = frames[1]
    white_r = float(((arr[:, :, 0] > 240) & (arr[:, :, 1] > 240) & (arr[:, :, 2] > 240)).mean())
    black_r = float((arr.max(axis=2) < 26).mean())

    if max_diff < 0.8:
        return False, f"frozen(diff={max_diff:.2f})"
    if white_r > 0.90:
        return False, f"white({white_r:.2f})"
    if black_r > 0.82 and max_diff < 3.0:
        return False, f"dark_static({black_r:.2f})"
    return True, "ok"


def main() -> None:
    games_path = REPO / "data" / "games.json"
    docs_dir = REPO / "docs"
    assets_dir = docs_dir / "assets"
    games: list[dict[str, Any]] = json.loads(games_path.read_text(encoding="utf-8"))

    targets: list[tuple[int, dict[str, Any], str]] = []
    for idx, g in enumerate(games):
        if g.get("status") != "active":
            continue
        pv = str(g.get("preview_video") or "")
        mp4_p = (docs_dir / pv) if pv else None
        # Force-refresh any spawn.co game that doesn't yet have an official spawnfile video_url
        if "spawn.co" in str(g.get("play_url") or "").lower() and "spawnfile.io" not in str(g.get("video_url") or "").lower():
            targets.append((idx, g, "spawn_popup_replace"))
            continue
        ok, reason = inspect_video_health(mp4_p)
        if not ok:
            targets.append((idx, g, reason))

    print(f"FOUND {len(targets)} GAMES TO REPAIR", flush=True)

    repaired_spawn = 0
    repaired_other = 0
    archived = 0

    for n, (idx, g, reason) in enumerate(targets, start=1):
        gid = g["id"]
        is_spawn = "spawn.co" in str(g.get("play_url") or "").lower()
        print(f"[{n}/{len(targets)}] {gid} ({reason}) ...", end=" ", flush=True)

        mp4_rel, poster_rel = ensure_game_hd_media(g, assets_dir, force_refresh=True)
        mp4_p = (docs_dir / mp4_rel) if mp4_rel else None
        ok_after, after_reason = inspect_video_health(mp4_p)

        if ok_after and mp4_rel:
            g["preview_video"] = mp4_rel
            if poster_rel:
                g["preview_poster"] = poster_rel
                g["gif"] = poster_rel
            sz = mp4_p.stat().st_size if mp4_p else 0
            if is_spawn:
                repaired_spawn += 1
            else:
                repaired_other += 1
            print(f"REPAIRED ({sz // 1024} KB)", flush=True)
        else:
            # Remove broken preview files & archive so zero broken cards appear on the live site
            for rel in (mp4_rel, g.get("preview_video"), poster_rel):
                if rel and rel.startswith("assets/media/"):
                    fp = docs_dir / rel
                    if fp.exists():
                        fp.unlink()
            g["preview_video"] = ""
            g["status"] = "archived"
            g["archive_reason"] = f"no_playable_video_preview:{after_reason}"
            archived += 1
            print(f"ARCHIVED ({after_reason})", flush=True)

        # Checkpoint save every 10 games
        if n % 10 == 0:
            games_path.write_text(json.dumps(games, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    games_path.write_text(json.dumps(games, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    active_after = sum(1 for g in games if g.get("status") == "active")
    print(
        f"\nSUMMARY: repaired_spawn={repaired_spawn}, repaired_other={repaired_other}, archived={archived}, active_total={active_after}",
        flush=True,
    )


if __name__ == "__main__":
    main()
