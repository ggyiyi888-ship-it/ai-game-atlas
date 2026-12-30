"""Download and probe 1080p source gameplay videos and repo screenshots for an episode."""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ASSETS = {
    "worm_rider.mp4": "https://video.twimg.com/amplify_video/2119936256498962432/vid/avc1/1920x1080/pYXo58uow7BeKq9v.mp4?tag=29",
    "aether_engine.mp4": "https://video.twimg.com/amplify_video/2103085995549659136/vid/avc1/1916x986/oq9Ajd5aCaQTRIXT.mp4?tag=29",
    "tailfin.mp4": "https://video.twimg.com/amplify_video/2132498533521805312/vid/avc1/1920x1080/XeFjc1iH28HwE7zT.mp4?tag=29",
    "worm_breach.jpg": "https://raw.githubusercontent.com/amirmushichge/worm-rider/main/shots/01-breach.jpg",
    "worm_devoured.jpg": "https://raw.githubusercontent.com/amirmushichge/worm-rider/main/shots/02-devoured.jpg",
    "worm_chase.jpg": "https://raw.githubusercontent.com/amirmushichge/worm-rider/main/shots/03-chase.jpg",
    "worm_fangs.jpg": "https://raw.githubusercontent.com/amirmushichge/worm-rider/main/shots/07-fangs.jpg",
}


def download_file(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 10_000:
        print(f"CACHED {dest.name} ({dest.stat().st_size // 1024} KB)")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    dest.write_bytes(data)
    print(f"DOWNLOADED {dest.name} ({len(data) // 1024} KB)")


def probe_media(path: Path) -> dict:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate:format=duration",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(res.stdout)
    stream = (info.get("streams") or [{}])[0]
    dur = float((info.get("format") or {}).get("duration") or 0)
    return {
        "file": path.name,
        "width": stream.get("width"),
        "height": stream.get("height"),
        "fps": stream.get("r_frame_rate"),
        "duration_sec": round(dur, 2),
    }


def main() -> None:
    cache_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("cache/ep01")
    cache_dir.mkdir(parents=True, exist_ok=True)
    probed = {}
    for name, url in ASSETS.items():
        dest = cache_dir / name
        download_file(url, dest)
        if name.endswith(".mp4"):
            probed[name] = probe_media(dest)
            print("  PROBE:", probed[name])
    (cache_dir / "media_probe.json").write_text(
        json.dumps(probed, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
