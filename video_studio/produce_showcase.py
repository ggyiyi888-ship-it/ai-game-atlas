"""End-to-end YouTube 15-20 item showcase producer (+ optional 9:16 TikTok/Shorts export) on local RTX 4090."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

if os.environ.get("HF_ENDPOINT", "").startswith("https://hf-mirror.com"):
    os.environ.pop("HF_ENDPOINT", None)

STUDIO_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = STUDIO_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import soundfile as sf

from video_studio import studio_core
from video_studio.produce_episode import apply_tempo, ffprobe_duration, polish_voice_wav, run_ffmpeg, trim_audio_edges
from video_studio.render_showcase_overlays import render_all_overlays
from video_studio.showcase_core import (
    build_showcase_publish_pack,
    build_showcase_video_filter,
    build_vertical_short_filter,
    resolve_item_media_source,
)

MODEL_DIR = STUDIO_DIR / "cache" / "models" / "Qwen3-TTS-12Hz-1.7B-CustomVoice"

EN_VOICE_PROFILES: dict[str, dict[str, Any]] = {
    "ryan": {
        "speaker": "Ryan",
        "instruct": "Speak in natural, relaxed everyday American English like a friendly tech YouTuber casually showing cool browser games to a friend. Steady conversational pace, crisp pronunciation, no radio announcer hype.",
        "default_speed": 1.05,
    },
    "aiden": {
        "speaker": "Aiden",
        "instruct": "Speak in clear, natural conversational English with a relaxed, slightly upbeat tech-creator tone. Plain everyday delivery, smooth flow, no exaggerated dramatic emphasis.",
        "default_speed": 1.06,
    },
    "serena": {
        "speaker": "Serena",
        "instruct": "Speak in warm, clear, natural conversational English like a tech creator sharing cool web games. Relaxed everyday pacing, articulate and approachable, never robotic.",
        "default_speed": 1.05,
    },
}


def ffprobe_dimensions(path: Path) -> tuple[int, int]:
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0:s=x",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    txt = r.stdout.strip().splitlines()[0]
    w, h = txt.split("x")
    return int(w), int(h)


def ensure_bgm_wav(bgm_path: Path, total_duration: float) -> Path:
    """Reuse existing ep01 procedural BGM or synthesize a clean subtle warm lo-fi ambient pulse bed."""
    if bgm_path.exists() and bgm_path.stat().st_size > 100_000 and ffprobe_duration(bgm_path) >= total_duration:
        return bgm_path
    bgm_path.parent.mkdir(parents=True, exist_ok=True)
    dur = max(30.0, total_duration + 8.0)
    # Clean warm chord-pad synth via FFmpeg aevalsrc (copyright-free 100% procedural!)
    expr = (
        "0.16*sin(2*PI*130.81*t)*0.5*(1+sin(2*PI*0.25*t))"
        "+0.12*sin(2*PI*196.00*t)*0.5*(1+cos(2*PI*0.20*t))"
        "+0.10*sin(2*PI*246.94*t)*0.5*(1+sin(2*PI*0.33*t))"
        "+0.08*sin(2*PI*329.63*t)*0.5*(1+cos(2*PI*0.18*t))"
    )
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            f"aevalsrc='{expr}|{expr}':s=48000:d={dur:.2f}",
            "-af",
            "lowpass=f=1800,highpass=f=60,loudnorm=I=-24:TP=-3:LRA=7",
            "-c:a",
            "pcm_s16le",
            str(bgm_path),
        ]
    )
    return bgm_path


def synthesize_showcase_audio(
    ep: dict[str, Any],
    voice_key: str,
    speed: float,
    voice_cache_dir: Path,
    item_audio_dir: Path,
) -> list[dict[str, Any]]:
    """Synthesize hash-cached English Qwen3-TTS audio per item and return exact cumulative timelines."""
    import torch
    from qwen_tts import Qwen3TTSModel

    profile = EN_VOICE_PROFILES.get(voice_key.lower(), EN_VOICE_PROFILES["ryan"])
    speaker = profile["speaker"]
    instruct = profile["instruct"]

    voice_cache_dir.mkdir(parents=True, exist_ok=True)
    item_audio_dir.mkdir(parents=True, exist_ok=True)

    needed: list[tuple[str, Path]] = []
    clause_paths: dict[tuple[int, int], Path] = {}

    for idx, it in enumerate(ep["items"]):
        clauses = list(it.get("narration_en") or [])
        for c_idx, txt in enumerate(clauses):
            h = hashlib.sha256(f"en|{speaker}|{speed:.2f}|{instruct}|{txt}".encode("utf-8")).hexdigest()[:16]
            wpath = voice_cache_dir / f"it{idx + 1:02d}_c{c_idx:02d}_{h}.wav"
            clause_paths[(idx, c_idx)] = wpath
            if not wpath.exists() or wpath.stat().st_size < 1000:
                needed.append((txt, wpath))

    if needed:
        print(f"Synthesizing {len(needed)} English clauses on RTX 4090 (speaker={speaker}, speed={speed}x)...", flush=True)
        model = Qwen3TTSModel.from_pretrained(
            str(MODEL_DIR),
            device_map="cuda:0",
            dtype=torch.bfloat16,
            attn_implementation="sdpa",
        )
        supported = {s.lower(): s for s in model.get_supported_speakers()}
        speaker = supported.get(speaker.lower(), speaker)
        for k, (txt, wpath) in enumerate(needed, start=1):
            t0 = time.time()
            wavs, sr = model.generate_custom_voice(
                text=txt,
                language="English",
                speaker=speaker,
                instruct=instruct,
            )
            audio = trim_audio_edges(np.asarray(wavs[0], dtype=np.float32), sr)
            if abs(speed - 1.0) >= 1e-3:
                tmp_raw = wpath.with_suffix(".raw.wav")
                sf.write(str(tmp_raw), audio, sr)
                apply_tempo(tmp_raw, wpath, speed)
                tmp_raw.unlink(missing_ok=True)
            else:
                sf.write(str(wpath), audio, sr)
            print(f"  [{k}/{len(needed)}] {wpath.name} ({time.time() - t0:.1f}s)", flush=True)
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    else:
        print("All showcase English TTS clauses cached — skipping GPU synthesis.", flush=True)

    timelines: list[dict[str, Any]] = []
    cursor = 0.0
    for idx, it in enumerate(ep["items"]):
        clauses = list(it.get("narration_en") or [])
        lead_in = 0.25 if idx == 0 else 0.55
        tail_pad = 0.90 if idx < len(ep["items"]) - 1 else 1.25
        first_wav, sr_ref = sf.read(str(clause_paths[(idx, 0)]), dtype="float32")
        parts: list[np.ndarray] = [np.zeros(int(round(lead_in * sr_ref)), dtype="float32")]
        measured: list[dict[str, Any]] = []
        for c_idx, txt in enumerate(clauses):
            wav, sr = sf.read(str(clause_paths[(idx, c_idx)]), dtype="float32")
            if wav.ndim > 1:
                wav = wav.mean(axis=1)
            dur = len(wav) / sr
            pause = 0.22 if c_idx < len(clauses) - 1 else 0.0
            measured.append({"text": txt, "subtitle_text": txt, "duration": dur, "pause_after": pause, "beat": 0})
            parts.append(wav)
            if pause > 0:
                parts.append(np.zeros(int(round(pause * sr)), dtype="float32"))
        parts.append(np.zeros(int(round(tail_pad * sr_ref)), dtype="float32"))

        raw_wav = item_audio_dir / f"item_{idx + 1:02d}_raw.wav"
        pol_wav = item_audio_dir / f"item_{idx + 1:02d}.wav"
        sf.write(str(raw_wav), np.concatenate(parts), sr_ref)
        polish_voice_wav(raw_wav, pol_wav)
        raw_wav.unlink(missing_ok=True)

        tl = studio_core.build_scene_timeline(measured, scene_start=cursor, lead_in=lead_in, tail_pad=tail_pad, max_sub_units=42.0)
        tl["id"] = str(it.get("game_id") or f"item_{idx + 1:02d}")
        tl["title"] = str(it.get("title") or tl["id"])
        tl["chapter_title"] = str(it.get("chapter_title") or tl["title"])
        tl["audio_wav"] = str(pol_wav.resolve())
        timelines.append(tl)
        cursor = tl["end"]
        print(f"ITEM #{idx + 1:02d} {tl['id']}: {tl['start']:.2f}s -> {tl['end']:.2f}s ({tl['duration']:.2f}s)", flush=True)

    return timelines


def _generate_vertical_ass(sub_entries: list[dict[str, Any]], scene_start: float, out_ass: Path) -> None:
    """Write mobile-friendly bold centered ASS captions for 9:16 TikTok / YouTube Shorts."""
    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Short,Segoe UI,58,&H00FFFFFF,&H0000FFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,2,72,72,410,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = [header]
    for s in sub_entries:
        st = max(0.0, float(s["start"]) - scene_start)
        en = max(st + 0.1, float(s["end"]) - scene_start)
        txt = str(s["text"]).replace("\n", "\\N")
        lines.append(f"Dialogue: 0,{studio_core._fmt_ass_time(st)},{studio_core._fmt_ass_time(en)},Short,,0,0,0,,{txt}\n")
    out_ass.write_text("".join(lines), encoding="utf-8")


def produce_showcase(
    ep_path: Path,
    voice_key: str = "ryan",
    speed: float | None = None,
    export_shorts: int = 0,
) -> dict[str, Any]:
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    slug = str(ep.get("slug") or ep_path.stem)
    profile = EN_VOICE_PROFILES.get(voice_key.lower(), EN_VOICE_PROFILES["ryan"])
    spd = speed if speed is not None else float(profile["default_speed"])

    games_raw = json.loads((PROJECT_ROOT / "data" / "games.json").read_text(encoding="utf-8"))
    games_by_id = {str(g.get("id") or ""): g for g in games_raw if g.get("id")}
    docs_dir = PROJECT_ROOT / "docs"

    cache_root = STUDIO_DIR / "cache" / f"showcase_{slug}"
    out_dir = STUDIO_DIR / "output" / f"showcase_{slug}"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Synthesize English voice track per item
    timelines = synthesize_showcase_audio(
        ep,
        voice_key=voice_key,
        speed=spd,
        voice_cache_dir=cache_root / "tts_cache",
        item_audio_dir=cache_root / "item_audio",
    )

    # 2. Render transparent HUD overlays + 16:9 cover (+ optional 9:16 vertical overlays)
    cover_path = out_dir / "cover_16x9.png"
    overlays = render_all_overlays(
        ep,
        games_by_id=games_by_id,
        docs_dir=docs_dir,
        out_dir=cache_root / "overlays",
        cover_path=cover_path,
        export_shorts_count=export_shorts,
    )

    # 3. Resolve & render each 1080p item clip
    media_cache = cache_root / "media"
    clip_dir = cache_root / "clips"
    clip_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: list[Path] = []
    resolved_sources: list[Path] = []

    for idx, (it, tl) in enumerate(zip(ep["items"], timelines)):
        src_mp4 = resolve_item_media_source(it, games_by_id, docs_dir, media_cache)
        resolved_sources.append(src_mp4)
        w, h = ffprobe_dimensions(src_mp4)
        dur = float(tl["duration"])
        hud_png = overlays["hud_paths"][idx]
        vf = build_showcase_video_filter(w, h, duration=dur, has_overlay=True, fade_in=(0.0 if idx == 0 else 0.18))
        out_clip = clip_dir / f"clip_{idx + 1:02d}.mp4"
        if out_clip.exists() and out_clip.stat().st_size > 100_000 and abs(ffprobe_duration(out_clip) - dur) < 0.25:
            clip_paths.append(out_clip)
            print(f"CLIP #{idx + 1:02d} cached ({dur:.2f}s)", flush=True)
            continue
        run_ffmpeg(
            [
                "-stream_loop",
                "-1",
                "-i",
                str(src_mp4),
                "-loop",
                "1",
                "-t",
                f"{dur:.3f}",
                "-i",
                str(hud_png),
                "-i",
                tl["audio_wav"],
                "-filter_complex",
                vf,
                "-map",
                "[vout]",
                "-map",
                "2:a",
                "-t",
                f"{dur:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "20",
                "-r",
                "30",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                str(out_clip),
            ]
        )
        clip_paths.append(out_clip)
        print(f"CLIP #{idx + 1:02d} rendered ({dur:.2f}s from {src_mp4.name})", flush=True)

    # 4. Concat video clips + mix subtle ducked BGM -> -14 LUFS master
    concat_txt = cache_root / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths) + "\n", encoding="utf-8")
    merged_clean = cache_root / "merged_voice_only.mp4"
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(merged_clean)])

    total_dur = ffprobe_duration(merged_clean)
    bgm_wav = ensure_bgm_wav(cache_root / "bgm_pad.wav", total_dur)

    final_mp4 = out_dir / f"{slug}_showcase_1080p.mp4"
    af_mix = (
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vox_out][vox_sc];"
        f"[1:a]atrim=duration={total_dur:.3f},asetpts=PTS-STARTPTS,volume=0.22[bgm_lvl];"
        "[bgm_lvl][vox_sc]sidechaincompress=threshold=0.03:ratio=4.5:attack=15:release=260[bgm_duck];"
        "[vox_out][bgm_duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=9[aout]"
    )
    run_ffmpeg(
        [
            "-i",
            str(merged_clean),
            "-i",
            str(bgm_wav),
            "-filter_complex",
            af_mix,
            "-map",
            "0:v",
            "-map",
            "[aout]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ]
    )

    preview_mp4 = None
    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    if size_mb > 195.0:
        preview_mp4 = out_dir / f"{slug}_preview.mp4"
        target_kbps = max(1600, int(((175.0 * 8192) / max(60.0, total_dur)) - 192))
        run_ffmpeg(
            [
                "-i",
                str(final_mp4),
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "22",
                "-maxrate",
                f"{target_kbps}k",
                "-bufsize",
                f"{target_kbps * 2}k",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                str(preview_mp4),
            ]
        )

    # 5. Soft English SRT (Auto-Dubbing friendly!) + Timeline JSON + YouTube Publish Pack
    all_subs = [s for tl in timelines for s in (tl.get("subtitles") or [])]
    srt_path = out_dir / f"{slug}_en.srt"
    srt_path.write_text(studio_core.generate_srt(all_subs), encoding="utf-8")

    timeline_path = out_dir / f"{slug}_timeline.json"
    timeline_path.write_text(json.dumps(timelines, ensure_ascii=False, indent=2), encoding="utf-8")

    collection_url = f"https://xiayxi.com/en/collections/{slug}.html"
    pack_path = out_dir / "youtube_publish_pack.md"
    pack_path.write_text(build_showcase_publish_pack(ep, timelines, collection_url), encoding="utf-8")

    # 6. Optional 9:16 TikTok / YouTube Shorts vertical exports (zero extra TTS!)
    exported_shorts: list[str] = []
    if export_shorts > 0:
        shorts_dir = out_dir / "shorts"
        shorts_dir.mkdir(parents=True, exist_ok=True)
        for idx in range(min(export_shorts, len(timelines))):
            tl = timelines[idx]
            dur = float(tl["duration"])
            ass_p = cache_root / f"short_{idx + 1:02d}.ass"
            _generate_vertical_ass(tl["subtitles"], float(tl["start"]), ass_p)
            vf_short = build_vertical_short_filter(duration=dur, has_overlay=True, ass_path=str(ass_p.resolve()))
            af_short = (
                "[2:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v0][vsc];"
                f"[3:a]atrim=duration={dur:.3f},asetpts=PTS-STARTPTS,volume=0.22[b0];"
                "[b0][vsc]sidechaincompress=threshold=0.03:ratio=4.5:attack=15:release=260[bd];"
                "[v0][bd]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=9[aout]"
            )
            short_out = shorts_dir / f"{idx + 1:02d}_{tl['id']}_9x16.mp4"
            run_ffmpeg(
                [
                    "-stream_loop",
                    "-1",
                    "-i",
                    str(resolved_sources[idx]),
                    "-loop",
                    "1",
                    "-t",
                    f"{dur:.3f}",
                    "-i",
                    str(overlays["short_paths"][idx]),
                    "-i",
                    tl["audio_wav"],
                    "-i",
                    str(bgm_wav),
                    "-filter_complex",
                    vf_short + ";" + af_short,
                    "-map",
                    "[vout]",
                    "-map",
                    "[aout]",
                    "-t",
                    f"{dur:.3f}",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "medium",
                    "-crf",
                    "21",
                    "-r",
                    "30",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    str(short_out),
                ]
            )
            exported_shorts.append(str(short_out.resolve()))
            print(f"SHORT 9:16 #{idx + 1:02d} -> {short_out.name}", flush=True)

    return {
        "slug": slug,
        "duration_sec": round(total_dur, 2),
        "final_mp4": str(final_mp4.resolve()),
        "final_size_mb": round(size_mb, 2),
        "preview_mp4": str(preview_mp4.resolve()) if preview_mp4 else "",
        "srt_en": str(srt_path.resolve()),
        "cover_16x9": str(cover_path.resolve()),
        "timeline_json": str(timeline_path.resolve()),
        "publish_pack": str(pack_path.resolve()),
        "shorts": exported_shorts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Produce a YouTube AI game showcase episode + optional 9:16 TikTok shorts")
    parser.add_argument("episode_json", type=str, help="Path to showcase episode JSON")
    parser.add_argument("--voice", type=str, default="ryan", choices=list(EN_VOICE_PROFILES.keys()))
    parser.add_argument("--speed", type=float, default=None, help="Speech tempo multiplier (default per voice profile)")
    parser.add_argument("--export-shorts", type=int, default=0, help="Export top N items as 9:16 TikTok/Shorts MP4s")
    args = parser.parse_args()

    res = produce_showcase(Path(args.episode_json), voice_key=args.voice, speed=args.speed, export_shorts=args.export_shorts)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
