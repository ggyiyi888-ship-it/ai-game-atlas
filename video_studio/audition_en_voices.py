"""Generate 3 short conversational English voice auditions on RTX 4090 using Qwen3-TTS 1.7B."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

if os.environ.get("HF_ENDPOINT", "").startswith("https://hf-mirror.com"):
    os.environ.pop("HF_ENDPOINT", None)

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

ROOT_DIR = Path(__file__).resolve().parent
MODEL_DIR = ROOT_DIR / "cache" / "models" / "Qwen3-TTS-12Hz-1.7B-CustomVoice"

AUDITION_CLAUSES = [
    "What if you could play a realistic 3D shooter built by AI in just eighteen minutes?",
    "Today I've got eighteen crazy browser games people are building right now, from giant desert sandworms to real-time satellite flight simulators.",
    "And every single link is waiting on one clean page in the description so you can try them yourself.",
]
CLAUSE_PAUSES = [0.26, 0.28, 0.18]

EN_PRESETS = [
    {
        "id": "01_en_ryan_casual",
        "speaker": "Ryan",
        "label": "Ryan · 自然美式男声（像科技博主面对面聊好玩游戏，沉稳带节奏）",
        "instruct": "Speak in natural, relaxed everyday American English like a friendly tech YouTuber casually showing cool browser games to a friend. Steady conversational pace, crisp pronunciation, no radio announcer hype.",
        "speed": 1.05,
    },
    {
        "id": "02_en_aiden_crisp",
        "speaker": "Aiden",
        "label": "Aiden · 干脆利落年轻男声（信息密度高、节奏明快轻盈）",
        "instruct": "Speak in clear, natural conversational English with a relaxed, slightly upbeat tech-creator tone. Plain everyday delivery, smooth flow, no exaggerated dramatic emphasis.",
        "speed": 1.06,
    },
    {
        "id": "03_en_serena_host",
        "speaker": "Serena",
        "label": "Serena · 清晰知性英语女声（自然耐听、娓娓道来）",
        "instruct": "Speak in warm, clear, natural conversational English like a tech creator sharing cool web games. Relaxed everyday pacing, articulate and approachable, never robotic.",
        "speed": 1.05,
    },
]


def trim_edges(audio: np.ndarray, sr: int) -> np.ndarray:
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak <= 1e-4:
        return audio
    nz = np.where(np.abs(audio) > peak * 0.015)[0]
    if not nz.size:
        return audio
    pad = int(sr * 0.035)
    return audio[max(0, int(nz[0]) - pad) : min(len(audio), int(nz[-1]) + pad)]


def polish_and_export(raw_wav: Path, out_mp3: Path, speed: float) -> float:
    af = (
        f"atempo={speed:.3f},"
        "highpass=f=75,"
        "equalizer=f=190:width_type=o:width=1.2:g=1.5,"
        "equalizer=f=3200:width_type=o:width=1.4:g=1.4,"
        "acompressor=threshold=-20dB:ratio=2.4:attack=12:release=140:makeup=2,"
        "loudnorm=I=-16:TP=-1.5:LRA=9"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_wav), "-af", af, "-ar", "48000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(out_mp3)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(r.stdout.strip() or 0.0)


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT_DIR / "auditions" / "en_channel"
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    print(f"Loading Qwen3-TTS 1.7B from {MODEL_DIR} on CUDA (bf16 + SDPA)...", flush=True)
    model = Qwen3TTSModel.from_pretrained(
        str(MODEL_DIR),
        device_map="cuda:0",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
    )
    supported = {s.lower(): s for s in model.get_supported_speakers()}
    print(f"Model ready in {time.time() - t0:.1f}s | speakers={list(supported.values())}", flush=True)

    manifest = []
    for preset in EN_PRESETS:
        spk = supported.get(preset["speaker"].lower(), preset["speaker"])
        print(f"Generating {preset['id']} (speaker={spk})...", flush=True)
        t_s = time.time()
        pieces: list[np.ndarray] = []
        sr_out = 24000
        for idx, clause in enumerate(AUDITION_CLAUSES):
            wavs, sr = model.generate_custom_voice(
                text=clause,
                language="English",
                speaker=spk,
                instruct=preset["instruct"],
            )
            sr_out = sr
            pieces.append(trim_edges(np.asarray(wavs[0], dtype=np.float32), sr))
            pieces.append(np.zeros(int(sr * CLAUSE_PAUSES[idx]), dtype=np.float32))

        merged = np.concatenate(pieces)
        raw_wav = out_dir / f"{preset['id']}_raw.wav"
        out_mp3 = out_dir / f"{preset['id']}.mp3"
        sf.write(str(raw_wav), merged, sr_out)
        dur = polish_and_export(raw_wav, out_mp3, speed=preset["speed"])
        raw_wav.unlink(missing_ok=True)
        print(f"  -> {out_mp3.name}: {dur:.2f}s ({out_mp3.stat().st_size // 1024} KB) in {time.time() - t_s:.1f}s", flush=True)
        manifest.append(
            {
                "id": preset["id"],
                "speaker": spk,
                "label": preset["label"],
                "mp3": str(out_mp3.resolve()),
                "duration_sec": round(dur, 2),
            }
        )

    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL 3 ENGLISH VOICE AUDITIONS READY!", flush=True)


if __name__ == "__main__":
    main()
