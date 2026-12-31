"""Pure-Python helpers for YouTube 15-20 item showcase production, TikTok 9:16 slicing, and collection syncing."""
from __future__ import annotations

import hashlib
import shutil
import urllib.request
from pathlib import Path
from typing import Any, Callable


def should_show_cta(idx: int, total: int) -> bool:
    """Show the website CTA pill only on intro (first), midpoint, and outro (last)."""
    if total <= 0:
        return False
    if idx == 0 or idx == total - 1:
        return True
    if total >= 4 and idx == total // 2:
        return True
    return False


def fmt_mmss(seconds: float) -> str:
    sec = max(0, int(round(seconds)))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


def build_showcase_video_filter(
    src_w: int,
    src_h: int,
    duration: float,
    has_overlay: bool = True,
    fade_in: float = 0.0,
) -> str:
    """Build FFmpeg filtergraph normalizing any aspect ratio cleanly to 1920x1080@30fps."""
    w = max(1, int(src_w or 1920))
    h = max(1, int(src_h or 1080))
    aspect = w / h
    target_aspect = 16.0 / 9.0
    is_non_16x9 = abs(aspect - target_aspect) > 0.14

    parts: list[str] = []
    if is_non_16x9:
        parts.append(
            f"[0:v]trim=duration={duration:.3f},setpts=PTS-STARTPTS,fps=30,split=2[bg0][fg0];"
            f"[bg0]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,gblur=sigma=28,eq=brightness=-0.12[bg];"
            f"[fg0]scale=1920:1080:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=rgba[base]"
        )
    else:
        parts.append(
            f"[0:v]trim=duration={duration:.3f},setpts=PTS-STARTPTS,fps=30,"
            f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,format=rgba[base]"
        )

    cur = "[base]"
    if has_overlay:
        parts.append(f"{cur}[1:v]overlay=0:0:shortest=1[ov]")
        cur = "[ov]"

    post = "format=yuv420p"
    if fade_in > 0.01:
        post = f"fade=t=in:st=0:d={fade_in:.2f}," + post
    parts.append(f"{cur}{post}[vout]")
    return ";".join(parts)


def build_vertical_short_filter(duration: float, has_overlay: bool = True, ass_path: str = "") -> str:
    """Build FFmpeg filtergraph turning a 16:9 gameplay clip into a 1080x1920 TikTok/Shorts vertical clip."""
    parts = [
        f"[0:v]trim=duration={duration:.3f},setpts=PTS-STARTPTS,fps=30,split=2[bg0][fg0];"
        f"[bg0]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=30,eq=brightness=-0.16[bg];"
        f"[fg0]scale=1080:-2:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=rgba[base]"
    ]
    cur = "[base]"
    if has_overlay:
        parts.append(f"{cur}[1:v]overlay=0:0:shortest=1[ov]")
        cur = "[ov]"
    if ass_path:
        esc = ass_path.replace("\\", "/").replace(":", "\\:")
        parts.append(f"{cur}ass='{esc}'[subbed]")
        cur = "[subbed]"
    parts.append(f"{cur}format=yuv420p[vout]")
    return ";".join(parts)


def _default_download(url: str, dst: Path) -> bool:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"},
        )
        tmp = dst.with_suffix(".part")
        with urllib.request.urlopen(req, timeout=25) as resp, tmp.open("wb") as f:
            shutil.copyfileobj(resp, f)
        if tmp.exists() and tmp.stat().st_size >= 15000:
            tmp.replace(dst)
            return True
        tmp.unlink(missing_ok=True)
        return False
    except Exception:
        return False


def resolve_item_media_source(
    item: dict[str, Any],
    games_by_id: dict[str, dict[str, Any]],
    docs_dir: Path,
    cache_dir: Path,
    downloader: Callable[[str, Path], bool] | None = None,
) -> Path:
    """Resolve the highest-quality local MP4 path for a showcase item, downloading video_url with local fallback."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    dl = downloader or _default_download

    if item.get("local_video"):
        lp = Path(str(item["local_video"]))
        if lp.exists() and lp.stat().st_size > 2000:
            return lp

    gid = str(item.get("game_id") or "").strip()
    game = games_by_id.get(gid, {}) if gid else {}
    remote_url = str(item.get("video_url") or game.get("video_url") or "").strip()
    if remote_url:
        h = hashlib.sha1(remote_url.encode("utf-8")).hexdigest()[:12]
        slug = gid or f"ext_{h}"
        cached = cache_dir / f"{slug}_{h}.mp4"
        if cached.exists() and cached.stat().st_size >= 15000:
            return cached
        if dl(remote_url, cached) and cached.exists() and cached.stat().st_size >= 15000:
            return cached

    rel_preview = str(item.get("preview_video") or game.get("preview_video") or "").strip().lstrip("/")
    if rel_preview:
        local_preview = docs_dir / rel_preview
        if local_preview.exists() and local_preview.stat().st_size > 2000:
            return local_preview

    raise FileNotFoundError(f"No playable MP4 source found for item '{gid or item.get('title')}'")


def build_showcase_publish_pack(
    ep: dict[str, Any],
    timelines: list[dict[str, Any]],
    collection_url: str,
) -> str:
    """Generate copy-paste YouTube upload pack: titles, exact chapters, description, pinned comment, and tags."""
    title_main = str(ep.get("title_en") or ep.get("title") or "AI Browser Games Showcase")
    alt_titles = list(ep.get("alt_titles") or [])
    titles = [title_main, *alt_titles][:3]

    chapters: list[str] = []
    for tl in timelines:
        ts = fmt_mmss(float(tl.get("start", 0.0)))
        ch_title = str(tl.get("chapter_title") or tl.get("title") or tl.get("id") or "Showcase")
        chapters.append(f"{ts} - {ch_title}")

    total_dur = timelines[-1]["end"] if timelines else 0.0
    lead = str(ep.get("lead_en") or f"Play all {len(timelines)} browser games featured in this video on one clean page.")

    credits: list[str] = []
    for idx, it in enumerate(ep.get("items") or [], start=1):
        name = str(it.get("title") or it.get("game_id") or f"Pick #{idx}")
        author = str(it.get("author") or "").strip()
        credits.append(f"#{idx:02d} {name}" + (f" by {author}" if author else ""))

    tags = ", ".join(
        ep.get("tags")
        or [
            "AI games",
            "browser games",
            "vibe coding",
            "GPT-6.3 Astra",
            "Claude Opus",
            "open source games",
            "Three.js games",
            "WebGL games",
            "AI coding",
        ]
    )

    lines = [
        f"# YouTube Publish Pack — {ep.get('slug', 'ep01').upper()}",
        "",
        f"- **Runtime**: `{fmt_mmss(total_dur)}` ({total_dur:.1f}s)",
        f"- **Landing Page Funnel URL**: {collection_url}",
        "- **Auto-Dubbing Reminder**: Enable YouTube Auto-Dubbing in Studio (keep soft `subtitles_en.srt` uploaded; no burnt-in text on video).",
        "",
        "## Title Options (A/B Test)",
        *[f"{i}. {t}" for i, t in enumerate(titles, start=1)],
        "",
        "## Video Description (Copy & Paste)",
        "```text",
        f"▶ Play all {len(timelines)} games & browse open-source repos from this video in one place:",
        collection_url,
        "",
        lead,
        "",
        "Chapters",
        *chapters,
        "",
        "Featured Creators:",
        *credits,
        "",
        "Explore 780+ playable AI-coded browser games & GitHub source breakdowns:",
        "https://xiayxi.com/en/",
        "```",
        "",
        "## Pinned Comment (Copy & Paste)",
        "```text",
        f"🎮 Want to play the games from this video? Every playable link + GitHub repo is organized by chapter here: {collection_url}",
        "Which one impressed you the most? Drop the number below!",
        "```",
        "",
        "## Tags",
        f"`{tags}`",
        "",
    ]
    return "\n".join(lines)


def build_collection_entry(ep: dict[str, Any], timelines: list[dict[str, Any]]) -> dict[str, Any]:
    """Convert an episode spec + measured timelines into a data/collections.json record."""
    ts_by_idx = {i: fmt_mmss(float(tl.get("start", 0.0))) for i, tl in enumerate(timelines)}
    out_items: list[dict[str, Any]] = []
    for idx, it in enumerate(ep.get("items") or []):
        rec: dict[str, Any] = {
            "num": idx + 1,
            "timestamp": ts_by_idx.get(idx, "00:00"),
        }
        for k in (
            "game_id",
            "title",
            "title_zh",
            "kind",
            "author",
            "models",
            "play_url",
            "repo_url",
            "post_url",
            "highlight_en",
            "highlight_zh",
        ):
            if it.get(k) not in (None, ""):
                rec[k] = it[k]
        out_items.append(rec)

    return {
        "slug": str(ep.get("slug") or "ep01").strip(),
        "published_at": str(ep.get("published_at") or "")[:10],
        "youtube_url": str(ep.get("youtube_url") or ""),
        "title_en": str(ep.get("title_en") or ep.get("title") or ""),
        "title_zh": str(ep.get("title_zh") or ep.get("title_en") or ""),
        "lead_en": str(ep.get("lead_en") or ""),
        "lead_zh": str(ep.get("lead_zh") or ep.get("lead_en") or ""),
        "items": out_items,
    }
