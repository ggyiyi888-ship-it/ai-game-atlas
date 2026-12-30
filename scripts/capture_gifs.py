from __future__ import annotations

import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image

GIF_PRESETS = [
    (360, 8, 96),
    (320, 7, 64),
    (280, 6, 48),
    (240, 5, 32),
]


def _find_binary(name: str) -> str | None:
    return shutil.which(name)


def _encode_gif_with_pillow(frame_paths: list[Path], out_path: Path, width: int, fps: int, colors: int) -> None:
    imgs = []
    for p in frame_paths:
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            ratio = width / max(1, rgb.width)
            new_h = max(2, int(rgb.height * ratio))
            resized = rgb.resize((width, new_h), Image.Resampling.LANCZOS)
            pal = resized.convert("P", palette=Image.Palette.ADAPTIVE, colors=colors)
            imgs.append(pal)
    if not imgs:
        raise ValueError("No frames to encode")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    imgs[0].save(
        out_path,
        save_all=True,
        append_images=imgs[1:],
        duration=int(1000 / max(1, fps)),
        loop=0,
        optimize=True,
    )


def compress_frames_to_gif(
    frame_paths: list[Path],
    out_path: Path,
    max_bytes: int = 81920,
) -> Path:
    if not frame_paths:
        raise ValueError("frame_paths is empty")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = _find_binary("ffmpeg")

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        # Copy/link frames into contiguous sequence %03d.png for ffmpeg
        seq_frames: list[Path] = []
        for idx, fp in enumerate(frame_paths):
            dst = td_path / f"frame_{idx:03d}.png"
            shutil.copyfile(fp, dst)
            seq_frames.append(dst)

        for width, fps, colors in GIF_PRESETS:
            if ffmpeg:
                palette = td_path / "palette.png"
                vf_base = f"fps={fps},scale={width}:-2:flags=lanczos"
                cmd_pal = [
                    ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    "-framerate",
                    str(max(6, fps)),
                    "-i",
                    str(td_path / "frame_%03d.png"),
                    "-vf",
                    f"{vf_base},palettegen=max_colors={colors}:stats_mode=diff",
                    str(palette),
                ]
                cmd_gif = [
                    ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    "-framerate",
                    str(max(6, fps)),
                    "-i",
                    str(td_path / "frame_%03d.png"),
                    "-i",
                    str(palette),
                    "-lavfi",
                    f"{vf_base}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
                    "-loop",
                    "0",
                    str(out_path),
                ]
                r1 = subprocess.run(cmd_pal, capture_output=True, timeout=25)
                r2 = subprocess.run(cmd_gif, capture_output=True, timeout=25)
                if r1.returncode == 0 and r2.returncode == 0 and out_path.exists():
                    if out_path.stat().st_size <= max_bytes:
                        return out_path
                    continue
            _encode_gif_with_pillow(seq_frames, out_path, width=width, fps=fps, colors=colors)
            if out_path.exists() and out_path.stat().st_size <= max_bytes:
                return out_path

        # Adaptive shrinking loop to strictly guarantee <= max_bytes even on high-entropy frames
        extra_steps = [
            (seq_frames[::2] or seq_frames[:1], 220, 4, 24),
            (seq_frames[::3] or seq_frames[:1], 200, 3, 16),
            (seq_frames[:3], 180, 2, 16),
            (seq_frames[:2], 160, 2, 12),
            (seq_frames[:1], 240, 1, 24),
        ]
        for sub_frames, w, fps, cols in extra_steps:
            if out_path.exists() and out_path.stat().st_size <= max_bytes:
                break
            _encode_gif_with_pillow(sub_frames, out_path, width=w, fps=fps, colors=cols)
    return out_path


def compress_frames_to_mp4(
    frame_paths: list[Path],
    mp4_path: Path,
    poster_path: Path,
    fps: int = 10,
    max_bytes: int = 340000,
) -> bool:
    ffmpeg = _find_binary("ffmpeg")
    if not ffmpeg or not frame_paths:
        return False
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    poster_path.parent.mkdir(parents=True, exist_ok=True)

    mid_frame = frame_paths[min(len(frame_paths) // 3, len(frame_paths) - 1)]
    try:
        with Image.open(mid_frame) as im:
            rgb = im.convert("RGB")
            rgb.thumbnail((640, 360), Image.Resampling.LANCZOS)
            rgb.save(poster_path, format="WEBP", quality=82)
    except Exception:
        pass

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for idx, fp in enumerate(frame_paths):
            shutil.copyfile(fp, td_path / f"f_{idx:03d}.png")

        for width, crf in ((640, 27), (540, 31)):
            cmd = [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-framerate",
                str(max(6, fps)),
                "-i",
                str(td_path / "f_%03d.png"),
                "-an",
                "-vf",
                f"scale={width}:-2:flags=lanczos",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                str(crf),
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(mp4_path),
            ]
            r = subprocess.run(cmd, capture_output=True, timeout=30)
            if r.returncode == 0 and mp4_path.exists() and mp4_path.stat().st_size > 1500:
                if mp4_path.stat().st_size <= max_bytes:
                    return True
        if mp4_path.exists() and mp4_path.stat().st_size > 1500:
            return True
    return False


def clip_video_to_hd_preview(
    video_url: str,
    mp4_path: Path,
    poster_path: Path,
    max_bytes: int = 340000,
) -> bool:
    ffmpeg = _find_binary("ffmpeg")
    if not ffmpeg or not video_url:
        return False
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    poster_path.parent.mkdir(parents=True, exist_ok=True)

    input_target = video_url
    tmp_dir_ctx = None
    try:
        if ".mp4" not in video_url.lower():
            ytdlp = _find_binary("yt-dlp")
            if not ytdlp:
                return False
            tmp_dir_ctx = tempfile.TemporaryDirectory()
            src_video = Path(tmp_dir_ctx.name) / "src.mp4"
            r = subprocess.run(
                [
                    ytdlp,
                    "--no-playlist",
                    "-f",
                    "best[height<=720][ext=mp4]/worst[ext=mp4]/best",
                    "--max-filesize",
                    "25M",
                    "-o",
                    str(src_video),
                    video_url,
                ],
                capture_output=True,
                timeout=30,
            )
            if r.returncode != 0 or not src_video.exists():
                return False
            input_target = str(src_video)

        for start_sec in ("2.0", "0"):
            cmd = [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-ss",
                start_sec,
                "-t",
                "2.5",
                "-i",
                input_target,
                "-an",
                "-vf",
                "scale=640:-2:flags=lanczos,fps=20",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "28",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(mp4_path),
                "-vframes",
                "1",
                "-vf",
                "scale=640:-2:flags=lanczos",
                "-c:v",
                "libwebp",
                "-quality",
                "82",
                str(poster_path),
            ]
            r = subprocess.run(cmd, capture_output=True, timeout=35)
            if r.returncode == 0 and mp4_path.exists() and mp4_path.stat().st_size > 2000:
                if mp4_path.stat().st_size > max_bytes:
                    tmp_small = mp4_path.with_suffix(".tmp.mp4")
                    r2 = subprocess.run(
                        [
                            ffmpeg,
                            "-y",
                            "-loglevel",
                            "error",
                            "-i",
                            str(mp4_path),
                            "-an",
                            "-vf",
                            "scale=540:-2:flags=lanczos,fps=15",
                            "-c:v",
                            "libx264",
                            "-preset",
                            "veryfast",
                            "-crf",
                            "31",
                            "-pix_fmt",
                            "yuv420p",
                            "-movflags",
                            "+faststart",
                            str(tmp_small),
                        ],
                        capture_output=True,
                        timeout=25,
                    )
                    if r2.returncode == 0 and tmp_small.exists() and tmp_small.stat().st_size > 1500:
                        tmp_small.replace(mp4_path)
                    elif tmp_small.exists():
                        tmp_small.unlink()
                return True
    except Exception:
        pass
    finally:
        if tmp_dir_ctx is not None:
            tmp_dir_ctx.cleanup()

    if mp4_path.exists() and mp4_path.stat().st_size <= 2000:
        mp4_path.unlink()
    return False


def capture_page_to_hd_preview(
    play_url: str,
    mp4_path: Path,
    poster_path: Path,
    max_bytes: int = 340000,
    timeout_ms: int = 12000,
) -> tuple[bool, bool]:
    if not play_url:
        return False, False
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return False, False

    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    poster_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        frames: list[Path] = []
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    headless=True,
                    args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"],
                )
                try:
                    context = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
                    page = context.new_page()
                    page.goto(play_url, wait_until="domcontentloaded", timeout=timeout_ms)
                    page.wait_for_timeout(2600)
                    try:
                        page.mouse.click(640, 360)
                    except Exception:
                        pass
                    page.wait_for_timeout(400)

                    for i in range(12):
                        fp = td_path / f"cap_{i:02d}.png"
                        page.screenshot(path=str(fp), timeout=5000)
                        frames.append(fp)
                        page.wait_for_timeout(160)
                finally:
                    browser.close()
        except Exception:
            pass

        if len(frames) >= 4:
            ok_mp4 = compress_frames_to_mp4(frames, mp4_path, poster_path, fps=8, max_bytes=max_bytes)
            return ok_mp4, poster_path.exists() and poster_path.stat().st_size > 500
        if frames:
            try:
                with Image.open(frames[0]) as im:
                    rgb = im.convert("RGB")
                    rgb.thumbnail((640, 360), Image.Resampling.LANCZOS)
                    rgb.save(poster_path, format="WEBP", quality=82)
                return False, poster_path.exists() and poster_path.stat().st_size > 500
            except Exception:
                return False, False
    return False, False


def ensure_game_hd_media(game: dict[str, Any], assets_dir: Path) -> tuple[str, str]:
    gid = str(game.get("id") or "game").strip()
    media_dir = assets_dir / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    mp4_path = media_dir / f"{gid}.mp4"
    poster_path = media_dir / f"{gid}.webp"

    if mp4_path.exists() and mp4_path.stat().st_size > 2000:
        poster_rel = f"assets/media/{gid}.webp" if poster_path.exists() and poster_path.stat().st_size > 400 else ""
        return f"assets/media/{gid}.mp4", poster_rel

    video_url = str(game.get("video_url") or "").strip()
    if video_url and clip_video_to_hd_preview(video_url, mp4_path, poster_path):
        poster_rel = f"assets/media/{gid}.webp" if poster_path.exists() and poster_path.stat().st_size > 400 else ""
        return f"assets/media/{gid}.mp4", poster_rel

    image_url = str(game.get("image_url") or "").strip()
    if image_url and download_cover_to_webp(image_url, poster_path, max_bytes=120000):
        return "", f"assets/media/{gid}.webp"

    play_url = str(game.get("play_url") or "").strip()
    ok_mp4, ok_poster = capture_page_to_hd_preview(play_url, mp4_path, poster_path)
    vid_rel = f"assets/media/{gid}.mp4" if ok_mp4 else ""
    pos_rel = f"assets/media/{gid}.webp" if ok_poster else ""
    if vid_rel or pos_rel:
        return vid_rel, pos_rel

    return "", ensure_game_preview(game, assets_dir)


def clip_video_to_gif(video_url: str, out_path: Path, max_bytes: int = 81920) -> bool:
    ffmpeg = _find_binary("ffmpeg")
    if not ffmpeg or not video_url:
        return False
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        src_video = td_path / "src.mp4"
        try:
            if ".mp4" in video_url.lower():
                req = urllib.request.Request(video_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    src_video.write_bytes(resp.read(15 * 1024 * 1024))
            else:
                ytdlp = _find_binary("yt-dlp")
                if not ytdlp:
                    return False
                r = subprocess.run(
                    [
                        ytdlp,
                        "--no-playlist",
                        "-f",
                        "worst[ext=mp4]/worst",
                        "--max-filesize",
                        "15M",
                        "-o",
                        str(src_video),
                        video_url,
                    ],
                    capture_output=True,
                    timeout=25,
                )
                if r.returncode != 0 or not src_video.exists():
                    return False

            # Extract 10 frames over 1.5s starting at t=1.5s (fallback t=0s)
            for start_sec in ("1.5", "0"):
                for f in td_path.glob("vf_*.png"):
                    f.unlink()
                r = subprocess.run(
                    [
                        ffmpeg,
                        "-y",
                        "-loglevel",
                        "error",
                        "-ss",
                        start_sec,
                        "-t",
                        "1.5",
                        "-i",
                        str(src_video),
                        "-vf",
                        "fps=7,scale=480:-2:flags=lanczos",
                        str(td_path / "vf_%03d.png"),
                    ],
                    capture_output=True,
                    timeout=25,
                )
                frames = sorted(td_path.glob("vf_*.png"))
                if r.returncode == 0 and len(frames) >= 3:
                    compress_frames_to_gif(frames, out_path, max_bytes=max_bytes)
                    if out_path.exists() and out_path.stat().st_size <= max_bytes:
                        return True
                    if out_path.exists():
                        out_path.unlink()
        except Exception:
            if out_path.exists():
                out_path.unlink()
            return False
    return False


def capture_page_to_gif(
    play_url: str,
    out_path: Path,
    max_bytes: int = 81920,
    timeout_ms: int = 12000,
) -> tuple[bool, Path | None]:
    if not play_url:
        return False, None
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return False, None

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        frames: list[Path] = []
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    headless=True,
                    args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"],
                )
                try:
                    context = browser.new_context(viewport={"width": 960, "height": 540}, device_scale_factor=1)
                    page = context.new_page()
                    page.goto(play_url, wait_until="domcontentloaded", timeout=timeout_ms)
                    page.wait_for_timeout(2500)
                    # Try gentle center click once to advance simple splash screens
                    try:
                        page.mouse.click(480, 270)
                    except Exception:
                        pass
                    page.wait_for_timeout(400)

                    for i in range(9):
                        fp = td_path / f"cap_{i:02d}.png"
                        page.screenshot(path=str(fp), timeout=5000)
                        frames.append(fp)
                        page.wait_for_timeout(160)
                finally:
                    browser.close()
        except Exception:
            if frames:
                webp_path = out_path.with_suffix(".webp")
                try:
                    with Image.open(frames[0]) as im:
                        im.thumbnail((420, 240))
                        im.save(webp_path, format="WEBP", quality=72)
                    return True, webp_path
                except Exception:
                    return False, None
            return False, None

        if len(frames) >= 2:
            compress_frames_to_gif(frames, out_path, max_bytes=max_bytes)
            if out_path.exists() and out_path.stat().st_size <= max_bytes:
                return True, out_path
            if out_path.exists():
                out_path.unlink()
        if frames:
            webp_path = out_path.with_suffix(".webp")
            with Image.open(frames[0]) as im:
                im.thumbnail((420, 240))
                im.save(webp_path, format="WEBP", quality=72)
            return True, webp_path
    return False, None


def download_cover_to_webp(image_url: str, out_path: Path, max_bytes: int = 81920) -> bool:
    if not image_url:
        return False
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(image_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read(5 * 1024 * 1024)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "cover.img"
            src.write_bytes(raw)
            with Image.open(src) as im:
                rgb = im.convert("RGB")
                rgb.thumbnail((480, 270), Image.Resampling.LANCZOS)
                for q in (78, 62, 48):
                    rgb.save(out_path, format="WEBP", quality=q)
                    if out_path.exists() and out_path.stat().st_size <= max_bytes:
                        return True
        if out_path.exists() and out_path.stat().st_size > max_bytes:
            out_path.unlink()
    except Exception:
        if out_path.exists():
            out_path.unlink()
    return False


def download_or_shrink_gif(gif_url: str, out_path: Path, max_bytes: int = 81920) -> bool:
    if not gif_url:
        return False
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(gif_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read(2 * 1024 * 1024)
        if len(raw) < 200:
            return False
        # Direct fast path for already-compact valid GIFs
        if raw[:6] in (b"GIF87a", b"GIF89a") and len(raw) <= max_bytes:
            out_path.write_bytes(raw)
            return True
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            src = td_path / "src.img"
            src.write_bytes(raw)
            with Image.open(src) as im:
                n_frames = getattr(im, "n_frames", 1)
                if n_frames <= 1:
                    webp_out = out_path.with_suffix(".webp")
                    rgb = im.convert("RGB")
                    rgb.thumbnail((420, 240), Image.Resampling.LANCZOS)
                    rgb.save(webp_out, format="WEBP", quality=72)
                    if webp_out.exists() and webp_out.stat().st_size <= max_bytes:
                        return False  # let caller detect webp or handle separately
                step = max(1, n_frames // 10)
                frames: list[Path] = []
                for idx in range(0, n_frames, step):
                    if len(frames) >= 10:
                        break
                    im.seek(idx)
                    fp = td_path / f"f_{len(frames):02d}.png"
                    im.convert("RGBA").convert("RGB").save(fp)
                    frames.append(fp)
            if len(frames) >= 2:
                compress_frames_to_gif(frames, out_path, max_bytes=max_bytes)
                if out_path.exists() and out_path.stat().st_size <= max_bytes:
                    return True
                if out_path.exists():
                    out_path.unlink()
    except Exception:
        if out_path.exists():
            out_path.unlink()
    return False


def ensure_game_preview(game: dict[str, Any], assets_dir: Path, max_bytes: int = 81920) -> str:
    gid = str(game.get("id") or "game").strip()
    gifs_dir = assets_dir / "gifs"
    gifs_dir.mkdir(parents=True, exist_ok=True)

    gif_path = gifs_dir / f"{gid}.gif"
    webp_path = gifs_dir / f"{gid}.webp"
    if gif_path.exists() and gif_path.stat().st_size > 200:
        return f"assets/gifs/{gid}.gif"
    if webp_path.exists() and webp_path.stat().st_size > 200:
        return f"assets/gifs/{gid}.webp"

    preview_gif_url = str(game.get("preview_gif_url") or "").strip()
    if preview_gif_url:
        if download_or_shrink_gif(preview_gif_url, gif_path, max_bytes=max_bytes):
            return f"assets/gifs/{gid}.gif"
        if webp_path.exists() and webp_path.stat().st_size > 200:
            return f"assets/gifs/{gid}.webp"

    video_url = str(game.get("video_url") or "").strip()
    if video_url and clip_video_to_gif(video_url, gif_path, max_bytes=max_bytes):
        return f"assets/gifs/{gid}.gif"

    # If the source already supplies an official cover image (e.g. itch.io RSS), compress it cleanly
    image_url = str(game.get("image_url") or "").strip()
    if image_url and download_cover_to_webp(image_url, webp_path, max_bytes=max_bytes):
        return f"assets/gifs/{gid}.webp"

    play_url = str(game.get("play_url") or "").strip()
    ok, actual = capture_page_to_gif(play_url, gif_path, max_bytes=max_bytes)
    if ok and actual is not None and actual.exists():
        return f"assets/gifs/{actual.name}"

    return "assets/no-preview.svg"
