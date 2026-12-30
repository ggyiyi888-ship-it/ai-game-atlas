"""Pure timeline, subtitle, ASS styling, and publish-pack helpers for video_studio."""
from __future__ import annotations

import re
from typing import Any

_TOKEN_RE = re.compile(r"[A-Za-z0-9_./:+@#%-]+|[\u4e00-\u9fff]|[^\s]")
_SOFT_BREAK_CHARS = set("，、；：！？。—…")


def visual_units(text: str) -> float:
    """Approximate visual width in CJK character units (ASCII ~ 0.55 unit)."""
    units = 0.0
    for ch in text:
        if ord(ch) < 128:
            units += 0.55
        else:
            units += 1.0
    return units


def clean_subtitle_display(text: str) -> str:
    """Keep internal punctuation readable while trimming ugly trailing periods/commas."""
    s = text.strip()
    s = s.replace("——", " — ")
    s = re.sub(r"\s+", " ", s)
    return s.rstrip("，、。；：")


def split_subtitle_chunks(text: str, max_units: float = 22.0) -> list[str]:
    """Split a spoken clause into concise single-line subtitle chunks.

    Prefers breaking at natural Chinese punctuation first, keeps English/code
    identifiers intact, and merges tiny trailing orphans into the previous chunk.
    """
    raw = text.strip()
    if not raw:
        return []
    if visual_units(raw) <= max_units:
        return [clean_subtitle_display(raw)]

    # Step 1: Split on major pause punctuation first.
    parts = [p.strip() for p in re.split(r"(?<=[，；。！？：—])", raw) if p.strip()]
    chunks: list[str] = []

    for part in parts:
        if visual_units(part) <= max_units:
            if chunks and visual_units(chunks[-1]) + visual_units(part) <= max_units * 0.95:
                chunks[-1] = chunks[-1] + " " + clean_subtitle_display(part) if chunks[-1][-1].isascii() and part[0].isascii() else chunks[-1] + part
            else:
                chunks.append(part)
            continue

        # Step 2: Token-level wrap without splitting English identifiers.
        tokens = _TOKEN_RE.findall(part)
        buf = ""
        for tok in tokens:
            sep = " " if (buf and buf[-1].isascii() and tok[0].isascii() and tok not in ".,;:!?)]}") else ""
            candidate = buf + sep + tok
            if buf and visual_units(candidate) > max_units:
                chunks.append(buf)
                buf = tok
            else:
                buf = candidate
        if buf:
            chunks.append(buf)

    cleaned = [clean_subtitle_display(c) for c in chunks if clean_subtitle_display(c)]
    # Step 3: Prevent tiny 1-3 CJK-unit orphan chunks.
    if len(cleaned) >= 2 and visual_units(cleaned[-1]) <= 4.0:
        cleaned[-2] = cleaned[-2] + (" " if cleaned[-2][-1].isascii() and cleaned[-1][0].isascii() else "") + cleaned[-1]
        cleaned.pop()
    return cleaned


def build_scene_timeline(
    clauses: list[dict[str, Any]],
    scene_start: float = 0.0,
    lead_in: float = 0.25,
    tail_pad: float = 0.35,
    max_sub_units: float = 22.0,
) -> dict[str, Any]:
    """Build exact absolute subtitle cues and relative visual beat windows for a scene."""
    cursor_rel = lead_in
    subtitles: list[dict[str, Any]] = []
    beat_ranges: list[dict[str, Any]] = []
    clause_timings: list[dict[str, Any]] = []

    for idx, cl in enumerate(clauses):
        dur = max(0.2, float(cl["duration"]))
        pause = float(cl.get("pause_after", 0.32))
        beat = int(cl.get("beat", 0))
        cl_start_rel = cursor_rel
        cl_end_rel = cursor_rel + dur

        clause_timings.append(
            {
                "index": idx,
                "start_rel": cl_start_rel,
                "end_rel": cl_end_rel,
                "duration": dur,
                "pause_after": pause,
                "beat": beat,
                "text": cl["text"],
            }
        )

        # Split long clauses into crisp timed subtitle cues proportionally.
        display_text = cl.get("subtitle_text", cl["text"])
        chunks = split_subtitle_chunks(display_text, max_units=max_sub_units)
        if not chunks:
            chunks = [clean_subtitle_display(display_text)]
        weights = [max(1.0, visual_units(c)) for c in chunks]
        total_w = sum(weights)
        sub_cursor = cl_start_rel
        for c_idx, (chunk, w) in enumerate(zip(chunks, weights)):
            c_dur = dur * (w / total_w)
            c_end = cl_end_rel if c_idx == len(chunks) - 1 else sub_cursor + c_dur
            subtitles.append(
                {
                    "start": round(scene_start + sub_cursor, 4),
                    "end": round(scene_start + c_end, 4),
                    "text": chunk,
                }
            )
            sub_cursor = c_end

        # Merge contiguous clauses sharing the same visual beat.
        slot_end_rel = cl_end_rel + pause
        if not beat_ranges:
            beat_ranges.append({"beat": beat, "start_rel": 0.0, "end_rel": slot_end_rel})
        elif beat_ranges[-1]["beat"] == beat:
            beat_ranges[-1]["end_rel"] = slot_end_rel
        else:
            beat_ranges.append(
                {"beat": beat, "start_rel": beat_ranges[-1]["end_rel"], "end_rel": slot_end_rel}
            )

        cursor_rel = slot_end_rel

    total_dur = cursor_rel + tail_pad
    if beat_ranges:
        beat_ranges[-1]["end_rel"] = total_dur
    else:
        beat_ranges.append({"beat": 0, "start_rel": 0.0, "end_rel": total_dur})

    return {
        "start": round(scene_start, 4),
        "duration": round(total_dur, 4),
        "end": round(scene_start + total_dur, 4),
        "lead_in": lead_in,
        "tail_pad": tail_pad,
        "clauses": clause_timings,
        "subtitles": subtitles,
        "beats": beat_ranges,
    }


def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _fmt_ass_time(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    hrs, rem = divmod(cs_total, 360_000)
    mins, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hrs:d}:{mins:02d}:{secs:02d}.{cs:02d}"


def _fmt_chapter_time(seconds: float) -> str:
    sec_int = max(0, int(seconds))
    mins, secs = divmod(sec_int, 60)
    return f"{mins:02d}:{secs:02d}"


def generate_srt(entries: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for idx, entry in enumerate(entries, start=1):
        lines.append(str(idx))
        lines.append(f"{_fmt_srt_time(entry['start'])} --> {_fmt_srt_time(entry['end'])}")
        lines.append(entry["text"])
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def generate_ass(
    entries: list[dict[str, Any]],
    width: int = 1920,
    height: int = 1080,
    font_name: str = "Microsoft YaHei",
    font_size: int = 48,
    margin_v: int = 44,
) -> str:
    """Generate broadcast-ready 16:9 ASS subtitles with crisp shadow & subtle backing box."""
    header = "\n".join(
        [
            "[Script Info]",
            "ScriptType: v4.00+",
            f"PlayResX: {width}",
            f"PlayResY: {height}",
            "ScaledBorderAndShadow: yes",
            "WrapStyle: 2",
            "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            # BorderStyle=3 draws a crisp semi-transparent pill box behind subtitles for legibility over bright gameplay & dark code
            f"Style: Main,{font_name},{font_size},&H00F8FAFC,&H0000FFFF,&H52090D16,&H66090D16,1,0,0,0,100,100,1.2,0,3,14,0,2,120,120,{margin_v},1",
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]
    )
    events: list[str] = []
    for entry in entries:
        text = (
            entry["text"]
            .replace("\\", r"\\")
            .replace("{", r"\{")
            .replace("}", r"\}")
            .replace("\n", r"\N")
        )
        events.append(
            f"Dialogue: 0,{_fmt_ass_time(entry['start'])},{_fmt_ass_time(entry['end'])},Main,,0,0,0,,{text}"
        )
    return header + "\n" + "\n".join(events) + "\n"


def generate_publish_pack(episode: dict[str, Any], scenes: list[dict[str, Any]]) -> str:
    """Build ready-to-paste Bilibili / YouTube title options, chapters, and open-source credits."""
    chapters: list[str] = []
    seen: set[str] = set()
    for sc in scenes:
        key = sc.get("chapter_title") or sc.get("chapter") or ""
        if key and key not in seen:
            seen.add(key)
            chapters.append(f"{_fmt_chapter_time(float(sc.get('start', 0.0)))} {key}")

    alt_titles = episode.get("alt_titles") or []
    credits = episode.get("credits") or []
    atlas_url = episode.get("atlas_url") or ""

    out = [
        f"# 发布文案包：{episode.get('title', 'AI 开源游戏深度拆解')}",
        "",
        "## 推荐标题（B站 / YouTube）",
        f"- **主推**：{episode.get('title', '')}",
    ]
    for t in alt_titles:
        out.append(f"- **备选**：{t}")

    out.extend(["", "## 章节时间戳（直接粘贴到简介自动生成分段进度条）"])
    out.extend(chapters)

    out.extend(["", "## 本期拆解开源仓库与原作者署名"])
    for c in credits:
        out.append(
            f"- **{c['name']}**（作者 {c['author']} · {c.get('license', 'Open Source')}）：{c['repo']}"
        )

    if atlas_url:
        out.extend(
            [
                "",
                "## 更多 AI 开源与可试玩游戏导航",
                f"- AI Game Atlas（持续每日收录 800+ 可玩项目与源码）：{atlas_url}",
            ]
        )

    return "\n".join(out) + "\n"
