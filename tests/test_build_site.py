import json
import re
import tempfile
import unittest
from pathlib import Path
from scripts.build_site import build_site


class TestBuildSite(unittest.TestCase):
    def test_built_site_uses_only_relative_paths_and_excludes_offline(self):
        sample_games = [
            {
                "id": "g1",
                "title": "Starry",
                "title_zh": "星夜",
                "play_url": "https://starry.com",
                "repo_url": "https://github.com/u/starry",
                "is_open_source": True,
                "post_url": "https://x.com/u/status/1",
                "author": "@u",
                "author_url": "https://x.com/u",
                "models": ["Claude Fable 5.2"],
                "tech_stack": ["Three.js"],
                "genre": "竞速/物理",
                "summary_zh": "3D <script>alert(1)</script> 游戏",
                "how_it_was_made": "先写着色器再建地形",
                "has_prompt_or_method": True,
                "prompt_excerpt": "",
                "extra_links": [],
                "gif": "assets/gifs/g1.gif",
                "preview_video": "assets/media/g1.mp4",
                "preview_poster": "assets/media/g1.webp",
                "likes": 1200,
                "stars": 50,
                "posted_at": "2026-12-20",
                "added_at": "2026-12-30",
                "last_checked_at": "2026-12-30",
                "status": "active",
            },
            {
                "id": "g2",
                "title": "Dead",
                "title_zh": "挂了",
                "play_url": "https://dead.com",
                "is_open_source": False,
                "status": "offline",
                "added_at": "2026-12-10",
                "likes": 10,
            },
        ]
        with tempfile.TemporaryDirectory() as td:
            docs_dir = Path(td) / "docs"
            readme = Path(td) / "README.md"
            stats = build_site(sample_games, docs_dir, readme, repo_slug="user/ai-game-atlas")
            self.assertEqual(stats["active_count"], 1)
            self.assertEqual(stats["open_source_count"], 1)
            html = (docs_dir / "index.html").read_text(encoding="utf-8")
            js = (docs_dir / "app.js").read_text(encoding="utf-8")
            self.assertIsNone(re.search(r'(?:src|href)=["\']/(?!/)', html))
            self.assertNotIn("fetch('/", js)
            self.assertNotIn('fetch("/', js)
            self.assertTrue((docs_dir / ".nojekyll").exists())
            pub_games = json.loads((docs_dir / "data" / "games.json").read_text(encoding="utf-8"))
            self.assertEqual(len(pub_games), 1)
            md = readme.read_text(encoding="utf-8")
            self.assertIn("星夜", md)
            self.assertNotIn("挂了", md)
            self.assertNotIn("<script>", md)
            self.assertIn("免责声明", md)
            # Category tabs, grouped view mode, and source channel pills present
            self.assertIn('id="categoryTabs"', html)
            self.assertIn('id="sourcePills"', html)
            self.assertIn('id="viewModeToggle"', html)
            self.assertIn("renderGroupedSections", js)
            self.assertIn("HN 讨论", js)
            self.assertIn("IntersectionObserver", js)
            self.assertEqual(pub_games[0]["preview_video"], "assets/media/g1.mp4")
            self.assertEqual(pub_games[0]["preview_poster"], "assets/media/g1.webp")
            # AdSense readiness + custom domain + SEO guides
            self.assertEqual((docs_dir / "CNAME").read_text(encoding="utf-8").strip(), "ai.xiayxi.com")
            for rel in ("about.html", "privacy.html", "disclaimer.html", "robots.txt", "sitemap.xml", "guides/index.html", "guides/g1.html"):
                self.assertTrue((docs_dir / rel).exists(), f"Missing {rel}")


if __name__ == "__main__":
    unittest.main()
