"""Unit tests for video_studio.studio_core (timeline, subtitles, ASS, publish pack)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import studio_core  # noqa: E402


class StudioCoreTests(unittest.TestCase):
    def test_build_scene_timeline_accumulates_clauses_and_pauses(self) -> None:
        clauses = [
            {"text": "第一句测试", "duration": 2.0, "pause_after": 0.4, "beat": 0},
            {"text": "第二句测试", "duration": 3.0, "pause_after": 0.3, "beat": 1},
        ]
        tl = studio_core.build_scene_timeline(clauses, scene_start=10.0, lead_in=0.25, tail_pad=0.35)
        self.assertAlmostEqual(tl["start"], 10.0, places=3)
        # total = 0.25 + 2.0 + 0.4 + 3.0 + 0.3 + 0.35 = 6.30
        self.assertAlmostEqual(tl["duration"], 6.30, places=3)
        self.assertAlmostEqual(tl["end"], 16.30, places=3)
        self.assertEqual(len(tl["subtitles"]), 2)
        self.assertAlmostEqual(tl["subtitles"][0]["start"], 10.25, places=3)
        self.assertAlmostEqual(tl["subtitles"][0]["end"], 12.25, places=3)
        self.assertAlmostEqual(tl["subtitles"][1]["start"], 12.65, places=3)
        self.assertAlmostEqual(tl["subtitles"][1]["end"], 15.65, places=3)
        # Beat windows cover the full scene duration cleanly
        self.assertEqual(len(tl["beats"]), 2)
        self.assertEqual(tl["beats"][0]["beat"], 0)
        self.assertAlmostEqual(tl["beats"][0]["start_rel"], 0.0, places=3)
        self.assertAlmostEqual(tl["beats"][0]["end_rel"], 2.65, places=3)
        self.assertEqual(tl["beats"][1]["beat"], 1)
        self.assertAlmostEqual(tl["beats"][1]["start_rel"], 2.65, places=3)
        self.assertAlmostEqual(tl["beats"][1]["end_rel"], 6.30, places=3)

    def test_split_subtitle_chunks_keeps_english_tokens_and_avoids_orphans(self) -> None:
        text = "通过 onBeforeCompile 注入不到十行 GLSL 顶点着色器，让 GPU 直接把直虫实时折弯。"
        chunks = studio_core.split_subtitle_chunks(text, max_units=20)
        self.assertGreaterEqual(len(chunks), 2)
        for ch in chunks:
            self.assertNotIn("onBefore\nCompile", ch)
            self.assertGreater(len(ch.strip()), 2)
        # Ensure English identifier stays intact
        joined = " ".join(chunks)
        self.assertIn("onBeforeCompile", joined)
        self.assertIn("GLSL", joined)

    def test_generate_srt_and_ass_formats(self) -> None:
        entries = [
            {"start": 0.25, "end": 2.75, "text": "说实话，点开这三个开源仓库之前，我真没料到。"},
            {"start": 61.5, "end": 65.125, "text": "看看 src/wormrig.js 的真实源码。"},
        ]
        srt = studio_core.generate_srt(entries)
        self.assertIn("00:00:00,250 --> 00:00:02,750", srt)
        self.assertIn("00:01:01,500 --> 00:01:05,125", srt)
        ass = studio_core.generate_ass(entries, font_name="Noto Sans SC")
        self.assertIn("[Script Info]", ass)
        self.assertIn("PlayResX: 1920", ass)
        self.assertIn("PlayResY: 1080", ass)
        self.assertIn("Dialogue: 0,0:00:00.25,0:00:02.75,Main", ass)
        self.assertIn("Dialogue: 0,0:01:01.50,0:01:05.12,Main", ass)

    def test_generate_publish_pack_chapters_and_credits(self) -> None:
        ep = {
            "title": "扒开 3 个开源 AI 游戏源码",
            "alt_titles": ["备选标题 A"],
            "atlas_url": "https://ggyiyi888-ship-it.github.io/ai-game-atlas/",
            "credits": [
                {"name": "Worm Rider", "author": "@AmirMushich", "repo": "https://github.com/amirmushichge/worm-rider", "license": "MIT"}
            ],
        }
        scenes = [
            {"chapter": "00", "chapter_title": "开场：为什么高手用 AI 能做出 3A 质感？", "start": 0.0},
            {"chapter": "00", "chapter_title": "开场：为什么高手用 AI 能做出 3A 质感？", "start": 16.0},
            {"chapter": "01", "chapter_title": "Worm Rider：16 个 JS 文件的 GPU 折弯魔法", "start": 28.4},
            {"chapter": "02", "chapter_title": "Aether Engine：浏览器 11 级延迟 HDR 管线", "start": 122.9},
        ]
        md = studio_core.generate_publish_pack(ep, scenes)
        self.assertIn("00:00 开场：为什么高手用 AI 能做出 3A 质感？", md)
        self.assertIn("00:28 Worm Rider：16 个 JS 文件的 GPU 折弯魔法", md)
        self.assertIn("02:02 Aether Engine：浏览器 11 级延迟 HDR 管线", md)
        self.assertIn("https://github.com/amirmushichge/worm-rider", md)
        self.assertEqual(md.count("开场：为什么高手用 AI 能做出 3A 质感？"), 1)


if __name__ == "__main__":
    unittest.main()
