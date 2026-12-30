"""End-to-end reusable 16:9 tech deep-dive episode producer.

Pipeline:
  1. Synthesize per-clause Qwen3-TTS 1.7B voiceover (content-hash cached, GPU bf16)
  2. Assemble per-scene studio-polished voice tracks + exact beat/subtitle timelines
  3. Composite 1920x1080 30fps scenes (live gameplay + PiP + multi-beat RGBA plates)
  4. Concatenate scenes, sidechain-duck BGM, normalize to -14 LUFS, burn crisp ASS subs
  5. Export final MP4, clean master MP4, SRT, 16:9 cover PNG, and Bilibili/YouTube publish pack
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio_core  # noqa: E402

DEFAULT_BGM = Path.home() / ".svf" / "templates" / "assets" / "audio" / "bgm-default.mp3"

VOICE_PRESETS: dict[str, dict[str, str]] = {
    "01_senior_dev_calm": {
        "speaker": "eric",
        "base_instruct": "语气自然沉稳、语速适中，像程序员在书房麦克风前跟朋友聊天聊技术，不要播音腔，不要刻意停顿。",
    },
    "02_bilibili_up_lively": {
        "speaker": "dylan",
        "base_instruct": "用 B站硬核技术 UP 主聊有趣开源项目的口语化语气说话，自然生动，带一点真实发现好东西时的惊喜和吐槽感，语速适中，不要机械念稿。",
    },
    "03_clear_female_host": {
        "speaker": "serena",
        "base_instruct": "语气自然亲切、口齿清晰流畅，像科技区女博主跟观众面对面聊天分享，语速适中，不要朗诵腔。",
    },
    "04_mandarin_ryan": {
        "speaker": "ryan",
        "base_instruct": "用标准流畅的普通话自然聊天，语速明快干脆，像科技区男博主分享项目，不要播音腔，开头不要叹气。",
    },
    "05_mandarin_aiden": {
        "speaker": "aiden",
        "base_instruct": "用标准流畅的普通话自然聊天，语速偏快干脆、节奏紧凑明快，像 B站高完播技术区男 UP 主跟朋友拆解源码，不要慢吞吞、不要播音腔。",
    },
    "06_mandarin_uncle_fast": {
        "speaker": "uncle_fu",
        "base_instruct": "语速轻快干脆、轻松随意的标准普通话聊天语气，像年轻科技博主在电脑前直接跟朋友口语交流，绝对不要慢速朗诵和刻意停顿。",
    },
    "07_mandarin_aiden_plain": {
        "speaker": "aiden",
        "base_instruct": "用平时跟朋友正常聊天、平淡自然的普通话语气说话，语气平和稳定、语速自然流畅，不要刻意加重、不要惊叹夸张、不要起伏太大、不要播音腔。",
    },
}

TONE_SUFFIX: dict[str, str] = {
    "plain": "",
    "calm": "",
    "amazed": "语气略带一点发现神仙代码时的真实惊叹，但保持克制自然。",
    "sharp": "语气稍微干脆利落，带出抛出悬念或反问的感觉。",
    "punchline": "语气沉稳笃定，像给出关键总结一样自然加重重点词。",
    "lively": "语气轻松亲切，像跟老朋友聊完收尾一样自然上扬。",
}


def run_ffmpeg(args: list[str], desc: str = "", cwd: Path | None = None) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd) if cwd else None)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed ({desc}):\n{res.stderr}\nCMD: {' '.join(cmd)}")


def ffprobe_duration(path: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


def polish_voice_wav(raw_wav: Path, out_wav: Path) -> None:
    """Broadcast podcast-mic chain: HPF + warmth/presence EQ + soft comp + -16 LUFS."""
    af = (
        "highpass=f=75,"
        "equalizer=f=190:width_type=o:width=1.2:g=1.8,"
        "equalizer=f=3200:width_type=o:width=1.4:g=1.5,"
        "acompressor=threshold=-20dB:ratio=2.5:attack=12:release=140:makeup=2,"
        "loudnorm=I=-16:TP=-1.5:LRA=9"
    )
    run_ffmpeg(["-i", str(raw_wav), "-af", af, "-ar", "48000", "-ac", "1", str(out_wav)], "polish_voice")


def trim_audio_edges(audio: np.ndarray, sr: int) -> np.ndarray:
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak <= 1e-4:
        return audio
    nz = np.where(np.abs(audio) > peak * 0.015)[0]
    if not nz.size:
        return audio
    pad = int(sr * 0.04)
    return audio[max(0, int(nz[0]) - pad) : min(len(audio), int(nz[-1]) + pad)]


def apply_tempo(in_wav: Path, out_wav: Path, tempo: float) -> None:
    """Pitch-preserving time stretch via FFmpeg atempo."""
    if abs(tempo - 1.0) < 1e-3:
        shutil.copy2(in_wav, out_wav)
        return
    run_ffmpeg(["-i", str(in_wav), "-af", f"atempo={tempo:.3f}", "-ar", "24000", "-ac", "1", str(out_wav)], "atempo")


def synthesize_episode_audio(
    ep: dict[str, Any],
    voice_key: str,
    model_dir: Path,
    voice_cache_dir: Path,
    scene_audio_dir: Path,
    custom_speaker: str | None = None,
    custom_instruct: str | None = None,
    speed: float = 1.12,
    pause_scale: float = 0.72,
) -> list[dict[str, Any]]:
    """Synthesize all clauses with Qwen3-TTS 1.7B (hash-cached) and build exact timelines."""
    import torch
    from qwen_tts import Qwen3TTSModel

    preset = VOICE_PRESETS.get(voice_key, VOICE_PRESETS["05_mandarin_aiden"])
    speaker = custom_speaker or preset["speaker"]
    base_instruct = custom_instruct or preset["base_instruct"]

    voice_cache_dir.mkdir(parents=True, exist_ok=True)
    scene_audio_dir.mkdir(parents=True, exist_ok=True)

    # Check if any clause still needs synthesis before loading the 1.7B GPU model.
    needed: list[tuple[str, str, Path]] = []
    clause_wav_paths: dict[tuple[str, int], Path] = {}
    for sc in ep["scenes"]:
        for idx, cl in enumerate(sc["clauses"]):
            tone = cl.get("tone", "plain")
            instruct = (base_instruct + TONE_SUFFIX.get(tone, "")).strip()
            h = hashlib.sha256(f"{speaker}|{speed:.2f}|{instruct}|{cl['text']}".encode("utf-8")).hexdigest()[:16]
            wpath = voice_cache_dir / f"{sc['id']}_{idx:02d}_{h}.wav"
            clause_wav_paths[(sc["id"], idx)] = wpath
            if not wpath.exists() or wpath.stat().st_size < 1000:
                needed.append((cl["text"], instruct, wpath))

    if needed:
        print(f"Synthesizing {len(needed)} new clauses with Qwen3-TTS 1.7B (speaker={speaker}, speed={speed}x)...", flush=True)
        model = Qwen3TTSModel.from_pretrained(
            str(model_dir),
            device_map="cuda:0",
            dtype=torch.bfloat16,
            attn_implementation="sdpa",
        )
        supported = {s.lower(): s for s in model.get_supported_speakers()}
        speaker = supported.get(speaker.lower(), speaker)
        for i, (txt, inst, wpath) in enumerate(needed, start=1):
            t0 = time.time()
            wavs, sr = model.generate_custom_voice(
                text=txt,
                language="Chinese",
                speaker=speaker,
                instruct=inst,
            )
            audio = trim_audio_edges(np.asarray(wavs[0], dtype=np.float32), sr)
            if abs(speed - 1.0) >= 1e-3:
                tmp_raw = wpath.with_suffix(".raw.wav")
                sf.write(str(tmp_raw), audio, sr)
                apply_tempo(tmp_raw, wpath, speed)
                tmp_raw.unlink(missing_ok=True)
                stretched, sr_s = sf.read(str(wpath), dtype="float32")
                dur_s = len(stretched) / sr_s
            else:
                sf.write(str(wpath), audio, sr)
                dur_s = len(audio) / sr
            print(f"  [{i}/{len(needed)}] {wpath.name} ({dur_s:.2f}s in {time.time()-t0:.1f}s)", flush=True)
        del model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    else:
        print("All TTS clauses cached — skipping GPU synthesis.", flush=True)

    # Assemble per-scene voice tracks + exact cumulative timeline
    scene_timelines: list[dict[str, Any]] = []
    cursor_abs = 0.0
    for sc in ep["scenes"]:
        sid = sc["id"]
        lead_in = round(float(sc.get("lead_in", 0.25)) * pause_scale, 3)
        tail_pad = round(float(sc.get("tail_pad", 0.35)) * pause_scale, 3)

        measured_clauses: list[dict[str, Any]] = []
        sr_ref = 24000
        audio_parts: list[np.ndarray] = []

        # Read first clause sample rate
        first_wav, sr_ref = sf.read(str(clause_wav_paths[(sid, 0)]), dtype="float32")
        audio_parts.append(np.zeros(int(round(lead_in * sr_ref)), dtype=np.float32))

        for idx, cl in enumerate(sc["clauses"]):
            wpath = clause_wav_paths[(sid, idx)]
            wav, sr = sf.read(str(wpath), dtype="float32")
            if wav.ndim > 1:
                wav = wav.mean(axis=1)
            dur = len(wav) / sr
            pause = round(float(cl.get("pause_after", 0.32)) * pause_scale, 3)
            measured_clauses.append(
                {
                    "text": cl["text"],
                    "subtitle_text": cl.get("subtitle_text", cl["text"]),
                    "duration": dur,
                    "pause_after": pause,
                    "beat": int(cl.get("beat", 0)),
                }
            )
            audio_parts.append(wav)
            audio_parts.append(np.zeros(int(round(pause * sr)), dtype=np.float32))

        audio_parts.append(np.zeros(int(round(tail_pad * sr_ref)), dtype=np.float32))
        merged = np.concatenate(audio_parts)
        raw_scene_wav = scene_audio_dir / f"{sid}_raw.wav"
        polished_scene_wav = scene_audio_dir / f"{sid}.wav"
        sf.write(str(raw_scene_wav), merged, sr_ref)
        polish_voice_wav(raw_scene_wav, polished_scene_wav)
        raw_scene_wav.unlink(missing_ok=True)

        tl = studio_core.build_scene_timeline(
            measured_clauses,
            scene_start=cursor_abs,
            lead_in=lead_in,
            tail_pad=tail_pad,
            max_sub_units=23.0,
        )
        tl["id"] = sid
        tl["chapter"] = sc.get("chapter", "")
        tl["chapter_title"] = sc.get("chapter_title", "")
        tl["audio_wav"] = str(polished_scene_wav.resolve())
        scene_timelines.append(tl)
        cursor_abs = tl["end"]
        print(f"SCENE TIMELINE {sid}: {tl['start']:.2f}s -> {tl['end']:.2f}s ({tl['duration']:.2f}s)", flush=True)

    return scene_timelines


def build_beat_overlay_filter(beats: list[dict[str, Any]], beat_pngs: dict[str, str], input_start_idx: int) -> tuple[list[str], str]:
    """Return ffmpeg -i args for beat PNGs and filter chain producing [ov] 1920x1080 RGBA stream."""
    in_args: list[str] = []
    segs: list[str] = []
    concat_inputs: list[str] = []
    for k, b in enumerate(beats):
        extra = 0.25 if k == len(beats) - 1 else 0.0
        dur = max(0.05, float(b["end_rel"]) - float(b["start_rel"]) + extra)
        png_path = beat_pngs[str(b["beat"])]
        in_args.extend(["-loop", "1", "-t", f"{dur:.4f}", "-framerate", "30", "-i", png_path])
        idx = input_start_idx + k
        segs.append(f"[{idx}:v]format=rgba,fps=30,setpts=PTS-STARTPTS[b{k}]")
        concat_inputs.append(f"[b{k}]")
    if len(beats) == 1:
        chain = f"{segs[0]};[b0]null[ov]"
    else:
        chain = ";".join(segs) + f";{''.join(concat_inputs)}concat=n={len(beats)}:v=1:a=0[ov]"
    return in_args, chain


def render_scene_clip(
    sc: dict[str, Any],
    tl: dict[str, Any],
    layout: dict[str, Any],
    cache_dir: Path,
    out_mp4: Path,
) -> None:
    """Composite one 1920x1080 30fps scene MP4 with live gameplay + multi-beat RGBA overlay + audio."""
    dur = float(tl["duration"])
    tpl = sc["template"]
    beats = tl["beats"]
    beat_pngs = layout["beats"]
    audio_wav = tl["audio_wav"]

    if tpl == "triptych_hook":
        clips = sc["clips"]
        args = []
        for c in clips:
            cpath = str((cache_dir / c["file"]).resolve())
            args.extend(["-stream_loop", "-1", "-ss", str(c.get("start", 0.0)), "-i", cpath])
        ov_args, ov_chain = build_beat_overlay_filter(beats, beat_pngs, input_start_idx=3)
        args.extend(ov_args)
        audio_idx = 3 + len(beats)
        args.extend(["-i", audio_wav])
        fc = (
            "[0:v]fps=30,scale=640:1080:force_original_aspect_ratio=increase,crop=640:1080,setsar=1[v0];"
            "[1:v]fps=30,scale=640:1080:force_original_aspect_ratio=increase,crop=640:1080,setsar=1[v1];"
            "[2:v]fps=30,scale=640:1080:force_original_aspect_ratio=increase,crop=640:1080,setsar=1[v2];"
            "[v0][v1][v2]hstack=inputs=3[bg];"
            f"{ov_chain};"
            "[bg][ov]overlay=0:0:shortest=1:format=auto,format=yuv420p[vout]"
        )
    elif tpl == "gameplay_spec":
        rect = layout["split_rect"]
        c = sc["clip"]
        cpath = str((cache_dir / c["file"]).resolve())
        args = ["-stream_loop", "-1", "-ss", str(c.get("start", 0.0)), "-i", cpath]
        ov_args, ov_chain = build_beat_overlay_filter(beats, beat_pngs, input_start_idx=1)
        args.extend(ov_args)
        audio_idx = 1 + len(beats)
        args.extend(["-i", audio_wav])
        fc = (
            f"color=c=#070B14:s=1920x1080:r=30:d={dur+0.25:.4f}[base];"
            f"[0:v]fps=30,scale={rect['w']}:{rect['h']}:force_original_aspect_ratio=increase,crop={rect['w']}:{rect['h']},setsar=1[gv];"
            f"[base][gv]overlay={rect['x']}:{rect['y']}:shortest=1[bg];"
            f"{ov_chain};"
            "[bg][ov]overlay=0:0:shortest=1:format=auto,format=yuv420p[vout]"
        )
    elif "pip_clip" in sc:
        rect = layout["pip_rect"]
        c = sc["pip_clip"]
        cpath = str((cache_dir / c["file"]).resolve())
        args = ["-stream_loop", "-1", "-ss", str(c.get("start", 0.0)), "-i", cpath]
        ov_args, ov_chain = build_beat_overlay_filter(beats, beat_pngs, input_start_idx=1)
        args.extend(ov_args)
        audio_idx = 1 + len(beats)
        args.extend(["-i", audio_wav])
        fc = (
            f"color=c=#070B14:s=1920x1080:r=30:d={dur+0.25:.4f}[base];"
            f"[0:v]fps=30,scale={rect['w']}:{rect['h']}:force_original_aspect_ratio=increase,crop={rect['w']}:{rect['h']},setsar=1[pip];"
            f"[base][pip]overlay={rect['x']}:{rect['y']}:shortest=1[bg];"
            f"{ov_chain};"
            "[bg][ov]overlay=0:0:shortest=1:format=auto,format=yuv420p[vout]"
        )
    else:
        # Full-bleed atmospheric background clip behind transparent editorial overlay
        c = sc["bg_clip"]
        cpath = str((cache_dir / c["file"]).resolve())
        args = ["-stream_loop", "-1", "-ss", str(c.get("start", 0.0)), "-i", cpath]
        ov_args, ov_chain = build_beat_overlay_filter(beats, beat_pngs, input_start_idx=1)
        args.extend(ov_args)
        audio_idx = 1 + len(beats)
        args.extend(["-i", audio_wav])
        fc = (
            "[0:v]fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1[bg];"
            f"{ov_chain};"
            "[bg][ov]overlay=0:0:shortest=1:format=auto,format=yuv420p[vout]"
        )

    args.extend(
        [
            "-filter_complex",
            fc,
            "-map",
            "[vout]",
            "-map",
            f"{audio_idx}:a",
            "-t",
            f"{dur:.4f}",
            "-r",
            "30",
            "-video_track_timescale",
            "30000",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(out_mp4),
        ]
    )
    run_ffmpeg(args, f"scene_{sc['id']}")


def produce(
    episode_path: Path,
    voice_key: str,
    model_dir: Path,
    cache_dir: Path,
    out_dir: Path,
    bgm_path: Path | None = None,
    custom_speaker: str | None = None,
    custom_instruct: str | None = None,
    speed: float = 1.12,
    pause_scale: float = 0.72,
    plates_dir: Path | None = None,
    bgm_volume: float = 0.36,
) -> dict[str, Any]:
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    ep_id = ep["episode_id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    plates_dir = plates_dir or (cache_dir / "plates")
    layouts = json.loads((plates_dir / "plate_layouts.json").read_text(encoding="utf-8"))

    # 1. Voice synthesis + timeline
    timelines = synthesize_episode_audio(
        ep,
        voice_key=voice_key,
        model_dir=model_dir,
        voice_cache_dir=cache_dir / "voice_clauses",
        scene_audio_dir=cache_dir / "scene_audio",
        custom_speaker=custom_speaker,
        custom_instruct=custom_instruct,
        speed=speed,
        pause_scale=pause_scale,
    )

    # 2. Subtitles & Publish Pack
    all_subs = [s for tl in timelines for s in tl["subtitles"]]
    srt_path = out_dir / f"{ep_id}_subtitles.srt"
    ass_path = out_dir / f"{ep_id}_subtitles.ass"
    pack_path = out_dir / "publish_pack.md"
    srt_path.write_text(studio_core.generate_srt(all_subs), encoding="utf-8")
    ass_path.write_text(studio_core.generate_ass(all_subs, font_name="Microsoft YaHei", font_size=46, margin_v=42), encoding="utf-8")
    pack_path.write_text(studio_core.generate_publish_pack(ep, timelines), encoding="utf-8")
    (out_dir / f"{ep_id}_timeline.json").write_text(json.dumps(timelines, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Render every scene clip
    scenes_dir = cache_dir / f"scene_clips_{ep_id}"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    scene_mp4s: list[Path] = []
    for sc, tl in zip(ep["scenes"], timelines):
        smp4 = scenes_dir / f"{sc['id']}.mp4"
        t0 = time.time()
        render_scene_clip(sc, tl, layouts[sc["id"]], cache_dir, smp4)
        print(f"COMPOSED {smp4.name} in {time.time()-t0:.1f}s ({ffprobe_duration(smp4):.2f}s)", flush=True)
        scene_mp4s.append(smp4)

    # 4. Concatenate all scenes cleanly
    concat_txt = scenes_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in scene_mp4s) + "\n", encoding="utf-8")
    raw_concat = scenes_dir / f"{ep_id}_concat.mp4"
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_concat)], "concat_scenes")
    total_dur = ffprobe_duration(raw_concat)

    # 5. Mix energetic musical BGM with gentle sidechain ducking + -14 LUFS loudness normalization -> clean master
    clean_master = out_dir / f"{ep_id}_clean.mp4"
    bgm = bgm_path if (bgm_path and bgm_path.exists()) else (DEFAULT_BGM if DEFAULT_BGM.exists() else None)
    if bgm:
        fade_out_start = max(0.0, total_dur - 2.5)
        af = (
            "[0:a]asplit=2[v_sc][v_mix];"
            f"[1:a]volume={bgm_volume:.3f},afade=t=in:st=0:d=1.2,afade=t=out:st={fade_out_start:.2f}:d=2.5[bgm_lvl];"
            "[bgm_lvl][v_sc]sidechaincompress=threshold=0.045:ratio=2.4:attack=35:release=320:makeup=1[bgm_duck];"
            "[v_mix][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
            "loudnorm=I=-14:TP=-1.0:LRA=11[aout]"
        )
        run_ffmpeg(
            [
                "-i", str(raw_concat),
                "-stream_loop", "-1", "-i", str(bgm),
                "-filter_complex", af,
                "-map", "0:v", "-map", "[aout]",
                "-t", f"{total_dur:.4f}",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart",
                str(clean_master),
            ],
            "mix_bgm",
        )
    else:
        run_ffmpeg(
            [
                "-i", str(raw_concat),
                "-af", "loudnorm=I=-14:TP=-1.0:LRA=11",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                str(clean_master),
            ],
            "norm_voice_only",
        )

    # 6. Burn crisp ASS subtitles into final delivery MP4 (run from out_dir to avoid Windows path escaping quirks)
    final_mp4 = out_dir / f"{ep_id}_final.mp4"
    run_ffmpeg(
        [
            "-i", clean_master.name,
            "-vf", f"ass={ass_path.name}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "4800k", "-bufsize", "9600k", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart",
            final_mp4.name,
        ],
        "burn_ass",
        cwd=out_dir,
    )

    # Copy cover PNG if rendered
    cover_src = plates_dir / "cover_16x9.png"
    cover_dst = out_dir / "cover_16x9.png"
    if cover_src.exists():
        shutil.copy2(cover_src, cover_dst)

    summary = {
        "final_mp4": str(final_mp4.resolve()),
        "clean_mp4": str(clean_master.resolve()),
        "srt": str(srt_path.resolve()),
        "cover_png": str(cover_dst.resolve()) if cover_dst.exists() else "",
        "publish_pack": str(pack_path.resolve()),
        "duration_sec": round(ffprobe_duration(final_mp4), 2),
        "size_mb": round(final_mp4.stat().st_size / (1024 * 1024), 2),
    }
    print("\nDELIVERY SUMMARY:", json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return summary


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--episode", required=True)
    p.add_argument("--voice", default="01_senior_dev_calm")
    p.add_argument("--model-dir", default=str(Path(__file__).resolve().parent / "cache" / "models" / "Qwen3-TTS-12Hz-1.7B-CustomVoice"))
    p.add_argument("--cache-dir", default=str(Path(__file__).resolve().parent / "cache" / "ep01"))
    p.add_argument("--out-dir", default=str(Path(__file__).resolve().parent / "output" / "ep01"))
    p.add_argument("--speaker", default=None)
    p.add_argument("--instruct", default=None)
    p.add_argument("--speed", type=float, default=1.12)
    p.add_argument("--pause-scale", type=float, default=0.72)
    p.add_argument("--plates-dir", default=None)
    p.add_argument("--bgm-volume", type=float, default=0.36)
    args = p.parse_args()
    produce(
        episode_path=Path(args.episode),
        voice_key=args.voice,
        model_dir=Path(args.model_dir),
        cache_dir=Path(args.cache_dir),
        out_dir=Path(args.out_dir),
        custom_speaker=args.speaker,
        custom_instruct=args.instruct,
        speed=args.speed,
        pause_scale=args.pause_scale,
        plates_dir=Path(args.plates_dir) if args.plates_dir else None,
        bgm_volume=args.bgm_volume,
    )


if __name__ == "__main__":
    main()
