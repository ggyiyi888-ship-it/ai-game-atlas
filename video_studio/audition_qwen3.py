"""Qwen3-TTS 1.7B audition generator for natural human-like tech narration.

Loads Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice on RTX 4090 (bf16 + SDPA),
lists supported speakers, and renders 3 distinct conversational auditions
with subtle studio microphone EQ/compression and natural inter-clause pacing.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

# Direct HuggingFace returned HTTP 200 while hf-mirror returned 308 on this host.
if os.environ.get("HF_ENDPOINT", "").startswith("https://hf-mirror.com"):
    os.environ.pop("HF_ENDPOINT", None)

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

AUDITION_CLAUSES = [
    "说实话，点开这三个开源仓库之前，我真没料到。",
    "第一款《沙虫骑士》，没有一张贴图、没有一个 3D 模型，全靠十六个 JS 硬写出《沙丘》级的压迫感。",
    "今天不吹模型参数，咱们直接扒源码，看看高手到底是怎么用 AI 写游戏的。",
]

# Natural human pause durations between clauses (in seconds, slightly varied).
CLAUSE_PAUSES = [0.38, 0.45, 0.25]

AUDITION_PRESETS = [
    {
        "id": "01_senior_dev_calm",
        "label": "沉稳资深程序员聊天感（低沉自然、像面对面拆源码）",
        "preferred_speakers": ["Eric", "Ryan", "Dylan"],
        "instruct": "语气自然沉稳、语速适中，像程序员在书房麦克风前跟朋友聊天聊技术，不要播音腔，不要刻意停顿。",
    },
    {
        "id": "02_bilibili_up_lively",
        "label": "接地气 B站技术 UP 主（自然口语、带一点惊讶和节奏感）",
        "preferred_speakers": ["Dylan", "Eric", "Ryan"],
        "instruct": "用 B站硬核技术 UP 主聊有趣开源项目的口语化语气说话，自然生动，带一点真实发现好东西时的惊喜和吐槽感，语速适中，不要机械念稿。",
    },
    {
        "id": "03_clear_female_host",
        "label": "清晰知性女声科普聊天感（温润利落、娓娓道来）",
        "preferred_speakers": ["Serena", "Vivian"],
        "instruct": "语气自然亲切、口齿清晰流畅，像科技区女博主跟观众面对面聊天分享，语速适中，不要朗诵腔。",
    },
]


def pick_speaker(preferred: list[str], supported: list[str], used: set[str]) -> str:
    supported_map = {s.lower(): s for s in supported}
    for cand in preferred:
        real = supported_map.get(cand.lower())
        if real and real not in used:
            return real
    for cand in preferred:
        real = supported_map.get(cand.lower())
        if real:
            return real
    for s in supported:
        if s not in used:
            return s
    return supported[0]


def polish_studio_voice(raw_wav: Path, out_wav: Path, out_mp3: Path) -> None:
    """Apply subtle podcast-mic EQ + gentle compression + -16 LUFS loudnorm."""
    af = (
        "highpass=f=75,"
        "equalizer=f=190:width_type=o:width=1.2:g=1.8,"
        "equalizer=f=3200:width_type=o:width=1.4:g=1.5,"
        "acompressor=threshold=-20dB:ratio=2.5:attack=12:release=140:makeup=2,"
        "loudnorm=I=-16:TP=-1.5:LRA=9"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_wav), "-af", af, "-ar", "48000", "-ac", "1", str(out_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(out_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def resolve_model_dir(model_id: str, cache_root: Path) -> Path:
    """Download model cleanly from official ModelScope CDN if not already cached locally."""
    local_dir = cache_root / model_id.split("/")[-1]
    if (local_dir / "config.json").exists() and any(local_dir.glob("*.safetensors")):
        print(f"Using cached model at {local_dir}", flush=True)
        return local_dir
    from modelscope import snapshot_download

    print(f"Downloading {model_id} from ModelScope CDN -> {local_dir} ...", flush=True)
    local_dir.mkdir(parents=True, exist_ok=True)
    downloaded = snapshot_download(model_id, local_dir=str(local_dir))
    return Path(downloaded)


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("auditions")
    cache_root = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent / "cache" / "models"
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    model_dir = resolve_model_dir("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", cache_root)
    print(f"Loading {model_dir} on CUDA (bf16 + SDPA)...", flush=True)
    model = Qwen3TTSModel.from_pretrained(
        str(model_dir),
        device_map="cuda:0",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
    )
    speakers = list(model.get_supported_speakers())
    languages = list(model.get_supported_languages())
    print(f"Loaded in {time.time() - t0:.1f}s | speakers={speakers} | languages={languages}", flush=True)

    used: set[str] = set()
    manifest = []

    for preset in AUDITION_PRESETS:
        spk = pick_speaker(preset["preferred_speakers"], speakers, used)
        used.add(spk)
        print(f"\nGenerating {preset['id']} (speaker={spk})...", flush=True)
        t_start = time.time()
        pieces: list[np.ndarray] = []
        sr_out = 24000
        for idx, clause in enumerate(AUDITION_CLAUSES):
            wavs, sr = model.generate_custom_voice(
                text=clause,
                language="Chinese",
                speaker=spk,
                instruct=preset["instruct"],
            )
            sr_out = sr
            audio = np.asarray(wavs[0], dtype=np.float32)
            # Trim tiny leading/trailing silence for tighter natural rhythm
            peak = float(np.max(np.abs(audio))) if audio.size else 0.0
            if peak > 1e-4:
                thresh = peak * 0.015
                nz = np.where(np.abs(audio) > thresh)[0]
                if nz.size:
                    pad = int(sr * 0.04)
                    start = max(0, int(nz[0]) - pad)
                    end = min(len(audio), int(nz[-1]) + pad)
                    audio = audio[start:end]
            pieces.append(audio)
            pause = CLAUSE_PAUSES[idx] if idx < len(CLAUSE_PAUSES) else 0.3
            pieces.append(np.zeros(int(sr * pause), dtype=np.float32))

        merged = np.concatenate(pieces)
        raw_wav = out_dir / f"{preset['id']}_raw.wav"
        clean_wav = out_dir / f"{preset['id']}.wav"
        clean_mp3 = out_dir / f"{preset['id']}.mp3"
        sf.write(str(raw_wav), merged, sr_out)
        polish_studio_voice(raw_wav, clean_wav, clean_mp3)
        raw_wav.unlink(missing_ok=True)
        dur = len(merged) / sr_out
        print(f"  Done in {time.time() - t_start:.1f}s -> {clean_mp3} ({dur:.2f}s)", flush=True)
        manifest.append(
            {
                "id": preset["id"],
                "label": preset["label"],
                "speaker": spk,
                "instruct": preset["instruct"],
                "wav": str(clean_wav.resolve()),
                "mp3": str(clean_mp3.resolve()),
                "duration_sec": round(dur, 2),
            }
        )

    manifest_path = out_dir / "auditions_manifest.json"
    manifest_path.write_text(
        json.dumps({"speakers": speakers, "languages": languages, "auditions": manifest}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nALL DONE -> {manifest_path}", flush=True)


if __name__ == "__main__":
    main()
