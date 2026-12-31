from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from PIL import Image

from scripts.common import extract_github_repo

BAD_CAPTURE_MARKERS = (
    "performing security verification",
    "just a moment...",
    "attention required! | cloudflare",
    "verify you are human",
    "checking your browser",
    "enable javascript and cookies to continue",
    "ray id:",
    "sign in to claude",
    "log in to claude",
    "continue with google",
    "deployment_not_found",
    "404 not found",
    "page not found",
    "access denied",
    "play this game in the spawn app",
    "chrome is drawing without a graphics chip",
    "this game needs a reload",
    "opened by an automated tool",
    "webgl is not supported",
    "your browser does not support webgl",
)

BADGE_HOST_TOKENS = (
    "shields.io",
    "badgen.net",
    "badge.fury.io",
    "codecov.io",
    "travis-ci.",
    "github.com/workflows",
    "star-history.com",
    "buymeacoffee.com",
    "ko-fi.com",
    "patreon.com",
    "discord.com",
    "opencollective.com",
)


def is_bad_capture_page(title: str, body_text: str) -> bool:
    blob = f"{title or ''} {body_text or ''}".lower()
    if any(m in blob for m in BAD_CAPTURE_MARKERS):
        return True
    if "cloudflare" in blob and ("security" in blob or "bot" in blob or "ray id" in blob):
        return True
    return False


def is_blank_or_uniform_image(img_path: Path) -> bool:
    if not img_path.exists():
        return True
    try:
        with Image.open(img_path) as im:
            rgb = im.convert("RGB").resize((80, 45))
            px = list(rgb.get_flattened_data() if hasattr(rgb, "get_flattened_data") else rgb.getdata())
            total = max(1, len(px))
            white_ratio = sum(1 for r, g, b in px if r > 242 and g > 242 and b > 242) / total
            black_ratio = sum(1 for r, g, b in px if r < 14 and g < 14 and b < 14) / total
            return white_ratio > 0.95 or black_ratio > 0.95
    except Exception:
        return True


def has_frame_motion(frame_paths: list[Path], min_mean_diff: float = 0.9) -> bool:
    """Return True if sampled frames exhibit real visual motion (rejects frozen title/error screens)."""
    if len(frame_paths) < 2:
        return False
    samples: list[bytes] = []
    # Pick up to 5 evenly spaced frames
    step = max(1, len(frame_paths) // 5)
    for fp in frame_paths[::step][:5]:
        try:
            with Image.open(fp) as im:
                samples.append(im.convert("RGB").resize((80, 45)).tobytes())
        except Exception:
            continue
    if len(samples) < 2:
        return False
    max_diff = 0.0
    for i in range(len(samples) - 1):
        a, b = samples[i], samples[i + 1]
        diff = sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))
        if diff > max_diff:
            max_diff = diff
    return max_diff >= min_mean_diff


def is_valid_mp4(mp4_path: Path) -> bool:
    """Verify MP4 is decodable and has real playable duration via ffprobe."""
    if not mp4_path.exists() or mp4_path.stat().st_size < 2000:
        return False
    ffprobe = _find_binary("ffprobe")
    if not ffprobe:
        return True
    try:
        r = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height:format=duration",
                "-of",
                "default=noprint_wrappers=1",
                str(mp4_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if r.returncode != 0:
            return False
        kv = {}
        for line in r.stdout.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                kv[k.strip()] = v.strip()
        w = int(kv.get("width", "0") or 0)
        h = int(kv.get("height", "0") or 0)
        dur = float(kv.get("duration", "0") or 0)
        return w >= 160 and h >= 90 and dur >= 0.4
    except Exception:
        return False


def extract_spawn_media(
    play_url: str,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, list[str]]:
    """Extract official spawnfile.io MP4 trailers and artwork directly from a Spawn.co game page."""
    out: dict[str, list[str]] = {"videos": [], "gifs": [], "images": []}
    if not play_url or "spawn.co" not in play_url.lower():
        return out

    def _default_fetch(url: str) -> str:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"},
        )
        with urllib.request.urlopen(req, timeout=14) as resp:
            return resp.read(600000).decode("utf-8", errors="ignore")

    try:
        raw_html = (fetcher or _default_fetch)(play_url)
    except Exception:
        return out

    # Normalize JSON-escaped slashes if present
    cleaned = raw_html.replace("\\/", "/")
    mp4s = list(dict.fromkeys(re.findall(r"https://spawnfile\.io/[^\s\"'<>\\]+\.mp4(?:\?[^\s\"'<>\\]*)?", cleaned, flags=re.I)))
    # Prioritize landscape magic-assets desktop trailers over portrait phone moment-films
    desktop_mp4s = [u for u in mp4s if "/magic-assets/" in u]
    other_mp4s = [u for u in mp4s if u not in desktop_mp4s]
    out["videos"] = desktop_mp4s + other_mp4s

    imgs = list(
        dict.fromkeys(
            re.findall(
                r"https://spawnfile\.io/[^\s\"'<>\\]+(?:\.webp|\.jpg|\.jpeg|\.png)",
                cleaned,
                flags=re.I,
            )
        )
    )
    good_imgs = [
        u
        for u in imgs
        if any(tok in u.lower() for tok in ("box-art", "og-image", "trailer/", "seo-preview", "inside-spread"))
        and "pfp" not in u.lower()
        and "avatar" not in u.lower()
    ]
    out["images"] = good_imgs[:6]
    return out


def extract_patch_gg_media(
    play_url: str,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, list[str]]:
    """Extract official cdn.patch.gg MP4 trailers and artwork directly from a Patch.gg game page."""
    out: dict[str, list[str]] = {"videos": [], "gifs": [], "images": []}
    if not play_url or "patch.gg" not in play_url.lower():
        return out

    def _default_fetch(url: str) -> str:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"},
        )
        with urllib.request.urlopen(req, timeout=14) as resp:
            return resp.read(600000).decode("utf-8", errors="ignore")

    try:
        raw_html = (fetcher or _default_fetch)(play_url)
    except Exception:
        return out

    cleaned = raw_html.replace("\\/", "/")
    mp4s = list(dict.fromkeys(re.findall(r"https://cdn\.patch\.gg/[^\s\"'<>\\]+\.mp4(?:\?[^\s\"'<>\\]*)?", cleaned, flags=re.I)))
    p960 = [u for u in mp4s if "/960.mp4" in u.lower()]
    p1280 = [u for u in mp4s if "/1280.mp4" in u.lower()]
    p640 = [u for u in mp4s if "/640.mp4" in u.lower()]
    rest = [u for u in mp4s if u not in p960 and u not in p1280 and u not in p640]
    out["videos"] = p960 + p1280 + p640 + rest

    imgs = list(dict.fromkeys(re.findall(r"https://cdn\.patch\.gg/[^\s\"'<>\\]+\.(?:webp|png|jpg|jpeg)", cleaned, flags=re.I)))
    hi_imgs = [u for u in imgs if any(s in u.lower() for s in ("/800.", "/1024.", "/1376."))]
    og_m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', raw_html, flags=re.I)
    if og_m:
        hi_imgs.append(og_m.group(1).strip())
    out["images"] = list(dict.fromkeys(hi_imgs + imgs))[:6]
    return out


def extract_x_post_media(
    post_url: str,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, list[str]]:
    """Query public fxtwitter JSON metadata to recover official X gameplay video/images."""
    import json as _json

    out: dict[str, list[str]] = {"videos": [], "gifs": [], "images": []}
    m = re.search(r"https?://(?:x|twitter)\.com/([^/]+)/status/(\d+)", str(post_url or ""), flags=re.I)
    if not m:
        return out
    api_url = f"https://api.fxtwitter.com/{m.group(1)}/status/{m.group(2)}"

    def _default_fetch(url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": "ai-game-atlas/1.3"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            return resp.read(200000).decode("utf-8", errors="ignore")

    try:
        data = _json.loads((fetcher or _default_fetch)(api_url))
    except Exception:
        return out
    media = ((data.get("tweet") or {}).get("media") or {})
    for v in media.get("videos") or []:
        u = str(v.get("url") or "").strip()
        if u:
            out["videos"].append(u)
    for ph in media.get("photos") or []:
        u = str(ph.get("url") or "").strip()
        if u:
            out["images"].append(u)
    return out


def _resolve_repo_url(raw_src: str, owner_repo: str, branch: str) -> str:
    s = (raw_src or "").strip().strip("<>\"'")
    if not s or s.startswith("data:") or s.startswith("#"):
        return ""
    if s.startswith(("http://", "https://")):
        # Convert github.com/u/r/blob/branch/path -> raw.githubusercontent.com
        m = re.match(r"^https?://github\.com/([^/]+/[^/]+)/blob/([^/]+)/(.+)$", s)
        if m:
            return f"https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}/{m.group(3)}"
        return s
    cleaned = s.lstrip("./").lstrip("/")
    return f"https://raw.githubusercontent.com/{owner_repo}/{branch}/{cleaned}"


def extract_github_readme_media(
    repo_url: str | None,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, Any]:
    norm = extract_github_repo(repo_url)
    empty = {"videos": [], "gifs": [], "images": [], "og_image": ""}
    if not norm:
        return empty
    owner_repo = norm.replace("https://github.com/", "")
    og_image = f"https://opengraph.githubassets.com/1/{owner_repo}"

    def _default_fetch(url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": "ai-game-atlas/1.2"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            return resp.read(120000).decode("utf-8", errors="ignore")

    fetch = fetcher or _default_fetch
    md = ""
    used_branch = "main"
    for branch in ("main", "master"):
        for fname in ("README.md", "readme.md"):
            try:
                md = fetch(f"https://raw.githubusercontent.com/{owner_repo}/{branch}/{fname}")
                if md:
                    used_branch = branch
                    break
            except Exception:
                continue
        if md:
            break

    if not md:
        return {"videos": [], "gifs": [], "images": [], "og_image": og_image}

    raw_urls: list[str] = []
    # Markdown images ![alt](url)
    for m in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", md):
        raw_urls.append(m)
    # HTML <img src="..."> and <video src="..."> / <source src="...">
    for m in re.findall(r"<(?:img|video|source)[^>]+src=[\"']([^\"']+)[\"']", md, flags=re.I):
        raw_urls.append(m)
    # Bare GitHub user-attachments or direct video/gif URLs
    for m in re.findall(r"https?://github\.com/user-attachments/assets/[a-zA-Z0-9-]+", md):
        raw_urls.append(m)
    for m in re.findall(r"https?://[^\s)\"'>]+\.(?:mp4|webm|gif)(?:\?[^\s)\"'>]*)?", md, flags=re.I):
        raw_urls.append(m)

    videos: list[str] = []
    gifs: list[str] = []
    images: list[str] = []
    seen_u: set[str] = set()

    for r in raw_urls:
        full = _resolve_repo_url(r, owner_repo, used_branch)
        if not full or full in seen_u:
            continue
        low = full.lower()
        if any(b in low for b in BADGE_HOST_TOKENS) or low.endswith(".svg") or "badge" in low:
            continue
        seen_u.add(full)
        if "user-attachments/assets/" in low or re.search(r"\.(?:mp4|webm)(?:\?|$)", low):
            videos.append(full)
        elif re.search(r"\.gif(?:\?|$)", low):
            gifs.append(full)
        elif re.search(r"\.(?:png|jpe?g|webp)(?:\?|$)", low):
            images.append(full)

    return {"videos": videos, "gifs": gifs, "images": images, "og_image": og_image}


def extract_itch_gallery_media(
    itch_url: str,
    fetcher: Callable[[str], str] | None = None,
) -> dict[str, Any]:
    out: dict[str, Any] = {"gifs": [], "images": []}
    if not itch_url or "itch.io" not in itch_url.lower():
        return out
    try:
        if fetcher:
            raw_html = fetcher(itch_url)
        else:
            req = urllib.request.Request(itch_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw_html = resp.read(300000).decode("utf-8", errors="ignore")
    except Exception:
        return out

    # Extract screenshot gallery links & large itch.zone images
    seen: set[str] = set()
    # Full screenshot links inside screenshot_list
    for u in re.findall(r'href="(https://img\.itch\.zone/[^"]+)"', raw_html):
        if u not in seen and "avatar" not in u.lower():
            seen.add(u)
            if ".gif" in u.lower():
                out["gifs"].append(u)
            else:
                out["images"].append(u)
    for u in re.findall(r'src="(https://img\.itch\.zone/[^"]+)"', raw_html):
        if u not in seen and "avatar" not in u.lower() and "/32x32" not in u and "/50x50" not in u:
            seen.add(u)
            if ".gif" in u.lower():
                out["gifs"].append(u)
            else:
                out["images"].append(u)
    return out


def build_slideshow_mp4(
    image_paths: list[Path],
    mp4_path: Path,
    poster_path: Path,
    seconds_per_slide: float = 1.1,
    max_bytes: int = 340000,
) -> bool:
    ffmpeg = _find_binary("ffmpeg")
    if not ffmpeg or len(image_paths) < 2:
        return False
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    poster_path.parent.mkdir(parents=True, exist_ok=True)

    # Normalize slides to clean 640x360 letterboxed/cropped frames
    slides = image_paths[:4]
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        norm_slides: list[Path] = []
        for idx, sp in enumerate(slides):
            try:
                with Image.open(sp) as im:
                    rgb = im.convert("RGB")
                    # Center-crop to 16:9 and resize to 640x360
                    tw, th = 640, 360
                    src_ratio = rgb.width / max(1, rgb.height)
                    dst_ratio = tw / th
                    if src_ratio > dst_ratio:
                        new_w = int(rgb.height * dst_ratio)
                        left = max(0, (rgb.width - new_w) // 2)
                        rgb = rgb.crop((left, 0, left + new_w, rgb.height))
                    else:
                        new_h = int(rgb.width / dst_ratio)
                        top = max(0, (rgb.height - new_h) // 2)
                        rgb = rgb.crop((0, top, rgb.width, top + new_h))
                    rgb = rgb.resize((tw, th), Image.Resampling.LANCZOS)
                    out_slide = td_path / f"s_{idx:02d}.png"
                    rgb.save(out_slide)
                    norm_slides.append(out_slide)
                    if idx == 0:
                        rgb.save(poster_path, format="WEBP", quality=82)
            except Exception:
                continue

        if len(norm_slides) < 2:
            return False

        # Build ffmpeg xfade slideshow filtergraph
        inputs: list[str] = []
        for sp in norm_slides:
            inputs.extend(["-loop", "1", "-t", str(seconds_per_slide + 0.3), "-i", str(sp)])

        fade_dur = 0.3
        filters: list[str] = []
        for i in range(len(norm_slides)):
            filters.append(f"[{i}:v]fps=15,format=yuv420p,setsar=1[v{i}]")

        cur = "[v0]"
        for i in range(1, len(norm_slides)):
            offset = round(i * seconds_per_slide, 2)
            nxt = f"[x{i}]" if i < len(norm_slides) - 1 else "[vout]"
            filters.append(f"{cur}[v{i}]xfade=transition=fade:duration={fade_dur}:offset={offset}{nxt}")
            cur = nxt

        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[vout]",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "27",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(mp4_path),
        ]
        r = subprocess.run(cmd, capture_output=True, timeout=35)
        if r.returncode == 0 and mp4_path.exists() and mp4_path.stat().st_size > 2000:
            return True
    return False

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
        lower_url = video_url.lower()
        if ".gif" in lower_url and ".mp4" not in lower_url:
            tmp_dir_ctx = tempfile.TemporaryDirectory()
            src_gif = Path(tmp_dir_ctx.name) / "src.gif"
            req = urllib.request.Request(video_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=18) as resp:
                src_gif.write_bytes(resp.read(18 * 1024 * 1024))
            ok_gif = upscale_gif_to_hd_mp4(src_gif, mp4_path, poster_path)
            if ok_gif and is_valid_mp4(mp4_path):
                return True
            if mp4_path.exists():
                mp4_path.unlink()
            return False

        if ".mp4" not in lower_url:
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
                "3.0",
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
            if r.returncode == 0 and is_valid_mp4(mp4_path):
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


def clip_youtube_search_to_hd_preview(
    query: str,
    mp4_path: Path,
    poster_path: Path,
    max_bytes: int = 340000,
) -> bool:
    ytdlp = _find_binary("yt-dlp")
    ffmpeg = _find_binary("ffmpeg")
    if not ytdlp or not ffmpeg or not query:
        return False
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    poster_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "yt.mp4"
        try:
            r = subprocess.run(
                [
                    ytdlp,
                    "--no-playlist",
                    "-f",
                    "best[height<=720][ext=mp4]/worst[ext=mp4]/best",
                    "--download-sections",
                    "*00:00:10-00:00:15",
                    "--max-filesize",
                    "15M",
                    "-o",
                    str(src),
                    f"ytsearch1:{query}",
                ],
                capture_output=True,
                timeout=45,
            )
            if r.returncode != 0 or not src.exists():
                return False
            return clip_video_to_hd_preview(str(src), mp4_path, poster_path, max_bytes=max_bytes)
        except Exception:
            return False


def upscale_gif_to_hd_mp4(gif_path: Path, mp4_path: Path, poster_path: Path) -> bool:
    ffmpeg = _find_binary("ffmpeg")
    if not ffmpeg or not gif_path.exists():
        return False
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    poster_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(gif_path),
            "-an",
            "-vf",
            "scale=640:-2:flags=lanczos,fps=15",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "26",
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
        r = subprocess.run(cmd, capture_output=True, timeout=25)
        return r.returncode == 0 and mp4_path.exists() and mp4_path.stat().st_size > 2000
    except Exception:
        return False


def capture_page_to_hd_preview(
    play_url: str,
    mp4_path: Path,
    poster_path: Path,
    max_bytes: int = 340000,
    timeout_ms: int = 20000,
) -> tuple[bool, bool]:
    if not play_url:
        return False, False
    # Never screenshot a raw GitHub code repository page as a gameplay preview
    if extract_github_repo(play_url):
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
                    page.wait_for_timeout(3200)

                    # Guard: refuse Cloudflare / anti-bot / login wall pages immediately (never bypass)
                    title = ""
                    body_txt = ""
                    try:
                        title = page.title() or ""
                        body_txt = (page.inner_text("body") or "")[:1200]
                    except Exception:
                        pass
                    if is_bad_capture_page(title, body_txt):
                        return False, False

                    # Try clicking common Play/Start buttons to enter active gameplay
                    clicked_play = False
                    for sel in (
                        "button:has-text('Play')",
                        "button:has-text('Start')",
                        "button:has-text('PLAY')",
                        "button:has-text('START')",
                        "button:has-text('Begin')",
                        "button:has-text('Run game')",
                        "button:has-text('开始')",
                        "a:has-text('Play')",
                    ):
                        try:
                            loc = page.locator(sel).first
                            if loc.is_visible(timeout=250):
                                loc.click(timeout=1000)
                                clicked_play = True
                                break
                        except Exception:
                            continue
                    if not clicked_play:
                        try:
                            page.mouse.click(640, 360)
                        except Exception:
                            pass
                    page.wait_for_timeout(700)

                    # Re-check page text after click in case a login/app popup appeared
                    try:
                        if is_bad_capture_page(page.title() or "", (page.inner_text("body") or "")[:1200]):
                            return False, False
                    except Exception:
                        pass

                    keys = ["Space", "Enter", "ArrowRight", "KeyD", "ArrowUp", "KeyW"]
                    for i in range(14):
                        if i in (1, 4, 7, 10):
                            try:
                                page.keyboard.down(keys[i % len(keys)])
                                page.wait_for_timeout(120)
                                page.keyboard.up(keys[i % len(keys)])
                            except Exception:
                                pass
                        fp = td_path / f"cap_{i:02d}.png"
                        page.screenshot(path=str(fp), timeout=6000)
                        frames.append(fp)
                        page.wait_for_timeout(180)
                finally:
                    browser.close()
        except Exception:
            pass

        valid_frames = [f for f in frames if not is_blank_or_uniform_image(f)]
        if len(valid_frames) >= 4 and has_frame_motion(valid_frames):
            ok_mp4 = compress_frames_to_mp4(valid_frames, mp4_path, poster_path, fps=8, max_bytes=max_bytes)
            if ok_mp4 and is_valid_mp4(mp4_path):
                return True, poster_path.exists() and poster_path.stat().st_size > 500
            if mp4_path.exists():
                mp4_path.unlink()
        if valid_frames:
            try:
                with Image.open(valid_frames[0]) as im:
                    rgb = im.convert("RGB")
                    rgb.thumbnail((640, 360), Image.Resampling.LANCZOS)
                    rgb.save(poster_path, format="WEBP", quality=82)
                return False, poster_path.exists() and poster_path.stat().st_size > 500
            except Exception:
                return False, False
    return False, False


def _download_images_to_dir(urls: list[str], dest_dir: Path, limit: int = 4) -> list[Path]:
    saved: list[Path] = []
    for idx, u in enumerate(urls):
        if len(saved) >= limit:
            break
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read(4 * 1024 * 1024)
            if len(raw) < 1500:
                continue
            p = dest_dir / f"dl_{idx:02d}.img"
            p.write_bytes(raw)
            with Image.open(p) as im:
                if im.width < 180 or im.height < 100:
                    continue
            if not is_blank_or_uniform_image(p):
                saved.append(p)
        except Exception:
            continue
    return saved


def _try_media_urls_to_hd(
    media: dict[str, Any],
    mp4_path: Path,
    poster_path: Path,
) -> tuple[bool, bool]:
    # 1. Embedded videos (.mp4 / user-attachments)
    for vu in (media.get("videos") or [])[:3]:
        if clip_video_to_hd_preview(vu, mp4_path, poster_path):
            return True, poster_path.exists() and poster_path.stat().st_size > 400
    # 2. Embedded animated GIFs -> transcode to smooth 640p H.264 MP4
    for gu in (media.get("gifs") or [])[:3]:
        if clip_video_to_hd_preview(gu, mp4_path, poster_path):
            return True, poster_path.exists() and poster_path.stat().st_size > 400
    # 3. Multiple screenshots -> smooth xfade MP4 slideshow; single -> crisp 640p WebP
    imgs = list(media.get("images") or [])
    if imgs:
        with tempfile.TemporaryDirectory() as td:
            dls = _download_images_to_dir(imgs, Path(td), limit=4)
            if len(dls) >= 2 and build_slideshow_mp4(dls, mp4_path, poster_path):
                return True, poster_path.exists() and poster_path.stat().st_size > 400
            if dls:
                try:
                    with Image.open(dls[0]) as im:
                        rgb = im.convert("RGB")
                        rgb.thumbnail((640, 360), Image.Resampling.LANCZOS)
                        rgb.save(poster_path, format="WEBP", quality=82)
                    return False, poster_path.exists() and poster_path.stat().st_size > 400
                except Exception:
                    pass
    return False, False


def ensure_game_hd_media(game: dict[str, Any], assets_dir: Path, force_refresh: bool = False) -> tuple[str, str]:
    gid = str(game.get("id") or "game").strip()
    media_dir = assets_dir / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    mp4_path = media_dir / f"{gid}.mp4"
    poster_path = media_dir / f"{gid}.webp"

    if not force_refresh and mp4_path.exists() and mp4_path.stat().st_size > 2000:
        poster_rel = f"assets/media/{gid}.webp" if poster_path.exists() and poster_path.stat().st_size > 400 else ""
        return f"assets/media/{gid}.mp4", poster_rel

    if force_refresh:
        for p in (mp4_path, poster_path):
            if p.exists():
                p.unlink()

    # 1. Direct official video_url (X / CC0)
    video_url = str(game.get("video_url") or "").strip()
    if video_url and clip_video_to_hd_preview(video_url, mp4_path, poster_path):
        poster_rel = f"assets/media/{gid}.webp" if poster_path.exists() and poster_path.stat().st_size > 400 else ""
        return f"assets/media/{gid}.mp4", poster_rel

    # 1b. Spawn.co official spawnfile.io MP4 trailer (never capture Spawn's anti-bot/GPU modal)
    play_url = str(game.get("play_url") or "").strip()
    if "spawn.co" in play_url.lower():
        spawn_media = extract_spawn_media(play_url)
        ok_m, ok_p = _try_media_urls_to_hd(spawn_media, mp4_path, poster_path)
        if ok_m:
            if spawn_media.get("videos"):
                game["video_url"] = spawn_media["videos"][0]
            return f"assets/media/{gid}.mp4", (f"assets/media/{gid}.webp" if ok_p else "")
        return "", (f"assets/media/{gid}.webp" if ok_p else "")

    # 1b2. Patch.gg official cdn.patch.gg MP4 trailer
    if "patch.gg" in play_url.lower():
        patch_media = extract_patch_gg_media(play_url)
        if patch_media.get("videos") or patch_media.get("images"):
            ok_m, ok_p = _try_media_urls_to_hd(patch_media, mp4_path, poster_path)
            if ok_m:
                if patch_media.get("videos"):
                    game["video_url"] = patch_media["videos"][0]
                return f"assets/media/{gid}.mp4", (f"assets/media/{gid}.webp" if ok_p else "")

    # 1c. Public fxtwitter lookup for X posts that didn't store video_url
    post_url = str(game.get("post_url") or "").strip()
    if not video_url and ("x.com/" in post_url.lower() or "twitter.com/" in post_url.lower()):
        x_media = extract_x_post_media(post_url)
        if x_media.get("videos"):
            ok_m, ok_p = _try_media_urls_to_hd(x_media, mp4_path, poster_path)
            if ok_m:
                game["video_url"] = x_media["videos"][0]
                return f"assets/media/{gid}.mp4", (f"assets/media/{gid}.webp" if ok_p else "")

    # 2. itch.io gallery (GIFs / multi-screenshot slideshow MP4)
    if "itch.io" in play_url.lower():
        itch_media = extract_itch_gallery_media(play_url)
        ok_m, ok_p = _try_media_urls_to_hd(itch_media, mp4_path, poster_path)
        if ok_m or ok_p:
            return (f"assets/media/{gid}.mp4" if ok_m else ""), (f"assets/media/{gid}.webp" if ok_p else "")

    # 3. GitHub README official gameplay video / GIF / screenshot slideshow (prioritized for GitHub repos)
    repo_url = str(game.get("repo_url") or "") or (play_url if extract_github_repo(play_url) else "")
    gh_media = extract_github_readme_media(repo_url) if repo_url else {}
    if gh_media and (gh_media.get("videos") or gh_media.get("gifs")):
        ok_m, ok_p = _try_media_urls_to_hd(gh_media, mp4_path, poster_path)
        if ok_m:
            return f"assets/media/{gid}.mp4", (f"assets/media/{gid}.webp" if ok_p else "")

    # 4. Headless browser Playwright capture (guarded against Cloudflare/login/blank screens)
    ok_mp4, ok_poster = capture_page_to_hd_preview(play_url, mp4_path, poster_path)
    if ok_mp4 or ok_poster:
        return (f"assets/media/{gid}.mp4" if ok_mp4 else ""), (f"assets/media/{gid}.webp" if ok_poster else "")

    # 5. Fallback to GitHub README screenshots slideshow / Social Preview OG card (never a Cloudflare wall!)
    if gh_media:
        ok_m, ok_p = _try_media_urls_to_hd({"images": gh_media.get("images") or []}, mp4_path, poster_path)
        if ok_m or ok_p:
            return (f"assets/media/{gid}.mp4" if ok_m else ""), (f"assets/media/{gid}.webp" if ok_p else "")
        og = str(gh_media.get("og_image") or "")
        if og and download_cover_to_webp(og, poster_path, max_bytes=140000):
            return "", f"assets/media/{gid}.webp"

    # 6. Direct cover image_url fallback
    image_url = str(game.get("image_url") or "").strip()
    if image_url and download_cover_to_webp(image_url, poster_path, max_bytes=120000):
        return "", f"assets/media/{gid}.webp"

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
