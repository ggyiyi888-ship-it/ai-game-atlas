import json
import tempfile
import unittest
from pathlib import Path

from video_studio.showcase_core import (
    build_collection_entry,
    build_showcase_publish_pack,
    build_showcase_video_filter,
    build_vertical_short_filter,
    resolve_item_media_source,
    should_show_cta,
)


class TestShowcaseCore(unittest.TestCase):
    def test_portrait_source_uses_blur_fill_not_black_bars(self):
        vf = build_showcase_video_filter(720, 1280, duration=28.0, has_overlay=True)
        self.assertIn("gblur", vf)
        self.assertIn("overlay=(W-w)/2:(H-h)/2", vf)
        self.assertIn("1920", vf)
        self.assertIn("1080", vf)

    def test_landscape_source_fills_1920x1080_cleanly(self):
        vf = build_showcase_video_filter(1920, 1080, duration=26.5, has_overlay=True)
        self.assertIn("1920:1080", vf)
        self.assertNotIn("gblur", vf)

    def test_vertical_short_filter_outputs_1080x1920_with_blur_backdrop(self):
        vf = build_vertical_short_filter(duration=27.0, has_overlay=True)
        self.assertIn("1080:1920", vf)
        self.assertIn("gblur", vf)
        self.assertIn("overlay=(W-w)/2:(H-h)/2", vf)

    def test_media_source_falls_back_to_local_preview_when_remote_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            docs_dir = root / "docs"
            local_mp4 = docs_dir / "assets" / "media" / "g1.mp4"
            local_mp4.parent.mkdir(parents=True, exist_ok=True)
            local_mp4.write_bytes(b"0" * 4096)
            cache_dir = root / "cache"
            cache_dir.mkdir(parents=True, exist_ok=True)

            games_by_id = {
                "g1": {
                    "id": "g1",
                    "video_url": "https://expired.example.com/g1.mp4",
                    "preview_video": "assets/media/g1.mp4",
                }
            }

            def failing_downloader(url: str, dst: Path) -> bool:
                return False

            resolved = resolve_item_media_source(
                {"game_id": "g1"},
                games_by_id,
                docs_dir,
                cache_dir,
                downloader=failing_downloader,
            )
            self.assertEqual(resolved.resolve(), local_mp4.resolve())

    def test_cta_overlay_hidden_by_default_for_clean_content_first_videos(self):
        total = 18
        self.assertEqual([i for i in range(total) if should_show_cta(i, total)], [])
        self.assertEqual([i for i in range(total) if should_show_cta(i, total, allow_cta=True)], [17])

    def test_publish_pack_and_collection_entry_sync_timestamps(self):
        ep = {
            "slug": "ep01",
            "published_at": "2026-12-31",
            "channel_name": "AI Game Atlas",
            "title_en": "18 Insane Playable Browser Games Built With AI",
            "title_zh": "第 1 期：18 款逆天 AI 浏览器游戏",
            "lead_en": "Play every browser game featured in Episode 1.",
            "lead_zh": "本期视频全部 18 款可玩浏览器游戏汇总。",
            "alt_titles": [
                "18 Crazy Browser Games Built With AI (Play Right Now)",
                "AI Built 18 Playable Games You Can Try in Your Browser",
            ],
            "items": [
                {
                    "game_id": "breakwater",
                    "title": "Breakwater",
                    "chapter_title": "18-Minute Realistic FPS",
                    "highlight_en": "Realistic FPS generated in 18 minutes.",
                    "highlight_zh": "18 分钟生成的写实 FPS。",
                },
                {
                    "game_id": "aftershock",
                    "title": "Aftershock",
                    "chapter_title": "Destroy Everything Physics",
                    "highlight_en": "Real-time physics destruction sandbox.",
                    "highlight_zh": "实时物理破坏沙盒。",
                },
                {
                    "game_id": "worm-rider",
                    "title": "Worm Rider",
                    "chapter_title": "Zero-Asset Dune Sandworm",
                    "highlight_en": "Dune-style 3D desert game in 16 JS files.",
                    "highlight_zh": "16 个 JS 文件做出的沙丘巨虫 3D 游戏。",
                },
            ],
        }
        timelines = [
            {"id": "breakwater", "start": 0.0, "end": 28.4, "duration": 28.4, "chapter_title": "18-Minute Realistic FPS"},
            {"id": "aftershock", "start": 28.4, "end": 59.1, "duration": 30.7, "chapter_title": "Destroy Everything Physics"},
            {"id": "worm-rider", "start": 59.1, "end": 88.0, "duration": 28.9, "chapter_title": "Zero-Asset Dune Sandworm"},
        ]
        url = "https://xiayxi.com/en/collections/ep01.html"
        pack = build_showcase_publish_pack(ep, timelines, url)
        self.assertIn("00:00 - 18-Minute Realistic FPS", pack)
        self.assertIn("00:28 - Destroy Everything Physics", pack)
        self.assertIn("00:59 - Zero-Asset Dune Sandworm", pack)
        self.assertIn(url, pack)

        col = build_collection_entry(ep, timelines)
        self.assertEqual(col["slug"], "ep01")
        self.assertEqual(len(col["items"]), 3)
        self.assertEqual(col["items"][0]["num"], 1)
        self.assertEqual(col["items"][0]["timestamp"], "00:00")
        self.assertEqual(col["items"][1]["timestamp"], "00:28")
        self.assertEqual(col["items"][2]["timestamp"], "00:59")


if __name__ == "__main__":
    unittest.main()
