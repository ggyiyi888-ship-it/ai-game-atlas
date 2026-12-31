import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts.build_site import build_site
from scripts.daily_pipeline import SAFE_GIT_STAGE_PATHS
from scripts.i18n_en import GENRE_EN


class TestCollectionsAndDemos(unittest.TestCase):
    def test_safe_git_stage_paths_includes_collections(self):
        self.assertIn("data/collections.json", SAFE_GIT_STAGE_PATHS)
        self.assertEqual(GENRE_EN.get("AI 创意实验"), "AI Demos & Experiments")

    def test_demo_kind_and_ai_demos_genre_render_correctly(self):
        sample_games = [
            {
                "id": "g-play",
                "title": "Playable Racer",
                "title_zh": "可玩赛车",
                "play_url": "https://racer.example.com",
                "repo_url": "https://github.com/u/racer",
                "is_open_source": True,
                "author": "@u",
                "models": ["GPT-6.3 Astra"],
                "tech_stack": ["Three.js"],
                "genre": "竞速/物理",
                "summary_zh": "浏览器赛车游戏。",
                "how_it_was_made": "Three.js 实现。",
                "has_prompt_or_method": True,
                "preview_video": "assets/media/g-play.mp4",
                "preview_poster": "assets/media/g-play.webp",
                "likes": 120,
                "stars": 20,
                "added_at": "2026-12-31",
                "status": "active",
            },
            {
                "id": "d-ocean",
                "title": "Virtual Ocean 50K",
                "title_zh": "五万种生物虚拟海洋",
                "play_url": "https://x.com/demo/status/123",
                "post_url": "https://x.com/demo/status/123",
                "is_open_source": False,
                "kind": "demo",
                "author": "@demo",
                "models": ["GPT-6.3 Astra"],
                "tech_stack": ["WebGL2"],
                "genre": "AI 创意实验",
                "summary_zh": "互动海洋生态模拟演示。",
                "how_it_was_made": "WebGL2 群体行为模拟。",
                "has_prompt_or_method": True,
                "preview_video": "assets/media/d-ocean.mp4",
                "preview_poster": "assets/media/d-ocean.webp",
                "likes": 880,
                "stars": 0,
                "added_at": "2026-12-31",
                "status": "active",
            },
        ]
        with tempfile.TemporaryDirectory() as td:
            docs_dir = Path(td) / "docs"
            readme = Path(td) / "README.md"
            build_site(sample_games, docs_dir, readme, repo_slug="ggyiyi888-ship-it/ai-game-atlas")

            pub_games = json.loads((docs_dir / "data/games.json").read_text(encoding="utf-8"))
            by_id = {g["id"]: g for g in pub_games}
            self.assertEqual(by_id["g-play"]["kind"], "game")
            self.assertEqual(by_id["d-ocean"]["kind"], "demo")

            js = (docs_dir / "app.js").read_text(encoding="utf-8")
            self.assertIn("AI 创意实验", js)
            self.assertIn("AI Demos & Experiments", js)
            self.assertIn("Watch Demo", js)
            self.assertIn("查看作品", js)

    def test_bilingual_collections_pages_hreflang_sitemap_and_missing_id_resilience(self):
        sample_games = [
            {
                "id": "breakwater",
                "title": "Breakwater",
                "title_zh": "Breakwater · 18 分钟写实 FPS",
                "play_url": "https://github.com/RezAIT00/breakwater",
                "repo_url": "https://github.com/rezait00/breakwater",
                "is_open_source": True,
                "post_url": "https://x.com/RezAIT00/status/2131490871396663501",
                "author": "@RezAIT00",
                "models": ["GPT-6.3 Astra"],
                "tech_stack": ["Three.js", "WebGL2"],
                "genre": "射击 FPS",
                "summary_zh": "18 分钟生成的写实风 FPS。",
                "how_it_was_made": "Three.js 实现。",
                "has_prompt_or_method": True,
                "preview_video": "assets/media/breakwater.mp4",
                "preview_poster": "assets/media/breakwater.webp",
                "likes": 1428,
                "stars": 50,
                "added_at": "2026-12-30",
                "status": "active",
            }
        ]
        collections = [
            {
                "slug": "ep01",
                "published_at": "2026-12-31",
                "youtube_url": "",
                "title_en": "18 Crazy Playable Browser Games Built With AI",
                "title_zh": "第 1 期：18 款用 AI 写出的逆天浏览器可玩游戏",
                "lead_en": "Every playable browser game and open-source repo featured in Episode 1.",
                "lead_zh": "本期 YouTube 视频中出现的全部 18 款浏览器可玩游戏与开源源码合集。",
                "items": [
                    {
                        "num": 1,
                        "timestamp": "00:00",
                        "game_id": "breakwater",
                        "highlight_en": "Realistic FPS generated in 18 minutes.",
                        "highlight_zh": "仅用 18 分钟生成的写实 FPS。",
                    },
                    {
                        "num": 2,
                        "timestamp": "00:31",
                        "game_id": "missing-removed-game",
                        "highlight_en": "Should be skipped cleanly.",
                        "highlight_zh": "缺失条目应安全跳过。",
                    },
                    {
                        "num": 3,
                        "timestamp": "01:02",
                        "title": "City Without Gravity",
                        "title_zh": "失重一分钟的城市",
                        "kind": "demo",
                        "author": "@creator",
                        "models": ["GPT-6.3 Astra"],
                        "play_url": "https://x.com/creator/status/1",
                        "highlight_en": "What happens if gravity vanishes for 60 seconds?",
                        "highlight_zh": "如果整座城市失重一分钟会发生什么？",
                    },
                ],
            }
        ]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            docs_dir = root / "docs"
            readme = root / "README.md"
            cols_path = root / "data/collections.json"
            cols_path.parent.mkdir(parents=True, exist_ok=True)
            cols_path.write_text(json.dumps(collections, ensure_ascii=False), encoding="utf-8")

            stats = build_site(
                sample_games,
                docs_dir,
                readme,
                repo_slug="ggyiyi888-ship-it/ai-game-atlas",
                collections_path=cols_path,
            )
            self.assertEqual(stats["collection_count"], 1)

            for rel in (
                "collections/index.html",
                "en/collections/index.html",
                "collections/ep01.html",
                "en/collections/ep01.html",
            ):
                p = docs_dir / rel
                self.assertTrue(p.exists(), f"Missing {rel}")
                txt = p.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r'(?:src|href)=["\']/(?!/)', txt), f"Leading slash in {rel}")
                self.assertIn("ca-pub-1175815813540648", txt)

            zh_ep = (docs_dir / "collections/ep01.html").read_text(encoding="utf-8")
            en_ep = (docs_dir / "en/collections/ep01.html").read_text(encoding="utf-8")
            en_hub = (docs_dir / "en/collections/index.html").read_text(encoding="utf-8")
            zh_home = (docs_dir / "index.html").read_text(encoding="utf-8")
            en_home = (docs_dir / "en/index.html").read_text(encoding="utf-8")

            self.assertIn("#01", zh_ep)
            self.assertIn("00:00", zh_ep)
            self.assertIn("#01", en_ep)
            self.assertIn("00:00", en_ep)
            self.assertIn("City Without Gravity", en_ep)
            self.assertIn("Watch Demo", en_ep)
            self.assertNotIn("missing-removed-game", en_ep)

            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_ep.replace(">中文<", "><")))
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_hub.replace(">中文<", "><")))

            self.assertIn('href="./collections/index.html"', zh_home)
            self.assertIn('href="./collections/index.html"', en_home)

            sitemap = (docs_dir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("<loc>https://xiayxi.com/collections/ep01.html</loc>", sitemap)
            self.assertIn("<loc>https://xiayxi.com/en/collections/ep01.html</loc>", sitemap)
            self.assertIn("<loc>https://xiayxi.com/collections/index.html</loc>", sitemap)
            self.assertIn("<loc>https://xiayxi.com/en/collections/index.html</loc>", sitemap)


if __name__ == "__main__":
    unittest.main()
