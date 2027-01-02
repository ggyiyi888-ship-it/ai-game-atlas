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
            self.assertEqual((docs_dir / "CNAME").read_text(encoding="utf-8").strip(), "xiayxi.com")
            for rel in ("about.html", "privacy.html", "disclaimer.html", "robots.txt", "sitemap.xml", "guides/index.html", "guides/g1.html"):
                self.assertTrue((docs_dir / rel).exists(), f"Missing {rel}")

    def test_built_site_generates_bilingual_en_pages_hreflang_and_sitemap(self):
        sample_games = [
            {
                "id": "worm-rider",
                "title": "Worm Rider",
                "title_zh": "Worm Rider · 沙虫骑士",
                "play_url": "https://github.com/amirmushichge/worm-rider",
                "repo_url": "https://github.com/amirmushichge/worm-rider",
                "is_open_source": True,
                "post_url": "https://x.com/AmirMushich/status/2119937977426338283",
                "source_channel": "cc0:awesome-fable-5.2",
                "author": "@AmirMushich",
                "author_url": "https://x.com/AmirMushich",
                "models": ["Claude Fable 5.2"],
                "tech_stack": ["Three.js", "纯代码无素材"],
                "genre": "动作/平台",
                "summary_zh": "驾驭巨型沙虫穿越沙漠的 3D 动作游戏。",
                "how_it_was_made": "基于 Three.js 构建，借助 Claude Fable 5.2 生成核心玩法与场景代码。",
                "has_prompt_or_method": True,
                "preview_video": "assets/media/worm-rider.mp4",
                "preview_poster": "assets/media/worm-rider.webp",
                "likes": 257,
                "stars": 120,
                "added_at": "2026-12-30",
                "status": "active",
            },
            {
                "id": "demo-oss",
                "title": "Demo OSS Racer",
                "title_zh": "开源竞速示例",
                "play_url": "https://demo-racer.example.com",
                "repo_url": "https://github.com/u/demo-racer",
                "is_open_source": True,
                "source_channel": "github_search",
                "author": "@u",
                "models": ["AI 辅助编程"],
                "tech_stack": ["HTML5 / JS", "开源代码"],
                "genre": "竞速/物理",
                "summary_zh": "一款纯前端竞速小游戏。",
                "how_it_was_made": "作者公开了制作说明/技术特点：Built with vanilla JS and procedural tracks.",
                "has_prompt_or_method": True,
                "preview_video": "assets/media/demo-oss.mp4",
                "preview_poster": "assets/media/demo-oss.webp",
                "likes": 40,
                "stars": 15,
                "added_at": "2026-12-30",
                "status": "active",
            },
        ]
        with tempfile.TemporaryDirectory() as td:
            docs_dir = Path(td) / "docs"
            readme = Path(td) / "README.md"
            stats = build_site(sample_games, docs_dir, readme, repo_slug="ggyiyi888-ship-it/ai-game-atlas")

            # English pages must all be generated alongside Chinese pages
            for rel in (
                "en/index.html",
                "en/about.html",
                "en/privacy.html",
                "en/disclaimer.html",
                "en/guides/index.html",
                "en/guides/worm-rider.html",
                "en/guides/demo-oss.html",
            ):
                self.assertTrue((docs_dir / rel).exists(), f"Missing English page {rel}")

            zh_index = (docs_dir / "index.html").read_text(encoding="utf-8")
            en_index = (docs_dir / "en/index.html").read_text(encoding="utf-8")
            en_guide = (docs_dir / "en/guides/worm-rider.html").read_text(encoding="utf-8")
            en_guide_oss = (docs_dir / "en/guides/demo-oss.html").read_text(encoding="utf-8")
            en_about = (docs_dir / "en/about.html").read_text(encoding="utf-8")

            # Relative paths only on en/index.html as well
            self.assertIsNone(re.search(r'(?:src|href)=["\']/(?!/)', en_index))
            self.assertIn('<html lang="en"', en_index)
            self.assertIn('href="../styles.css', en_index)
            self.assertIn('src="../app.js', en_index)
            self.assertIn('href="./en/index.html"', zh_index)
            self.assertIn('href="../index.html"', en_index)

            # hreflang alternate links on both ZH and EN pages
            self.assertIn('hreflang="en" href="https://xiayxi.com/en/"', zh_index)
            self.assertIn('hreflang="zh-CN" href="https://xiayxi.com/"', en_index)
            self.assertIn('hreflang="zh-CN" href="https://xiayxi.com/guides/worm-rider.html"', en_guide)
            self.assertIn('hreflang="en" href="https://xiayxi.com/en/guides/worm-rider.html"', en_guide)

            # AdSense script & verification tags preserved on EN pages
            self.assertIn("ca-pub-1175815813540648", en_index)
            self.assertIn("ca-pub-1175815813540648", en_guide)

            # English guide pages & about page must have clean English copy (no leaked Chinese prose outside the language switcher)
            en_guide_no_switcher = en_guide.replace("中文", "")
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_guide_no_switcher), "Chinese text leaked into en/guides/worm-rider.html")
            en_guide_oss_no_switcher = en_guide_oss.replace("中文", "")
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_guide_oss_no_switcher), "Chinese text leaked into en/guides/demo-oss.html")
            self.assertIn("Built with vanilla JS and procedural tracks.", en_guide_oss)
            en_about_no_switcher = en_about.replace("中文", "")
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_about_no_switcher), "Chinese text leaked into en/about.html")

            # English fields populated in public data/games.json without Chinese leakage
            pub_games = json.loads((docs_dir / "data/games.json").read_text(encoding="utf-8"))
            for g in pub_games:
                self.assertTrue(g.get("summary_en"), f"Missing summary_en on {g['id']}")
                self.assertTrue(g.get("how_it_was_made_en"), f"Missing how_it_was_made_en on {g['id']}")
                self.assertIsNone(re.search(r"[\u4e00-\u9fff]", g["summary_en"]))
                self.assertIsNone(re.search(r"[\u4e00-\u9fff]", g["how_it_was_made_en"]))

            # Sitemap includes both zh and en URLs + xhtml:link hreflang alternates
            sitemap = (docs_dir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("xmlns:xhtml=", sitemap)
            self.assertIn("<loc>https://xiayxi.com/</loc>", sitemap)
            self.assertIn("<loc>https://xiayxi.com/en/</loc>", sitemap)
            self.assertIn("<loc>https://xiayxi.com/guides/worm-rider.html</loc>", sitemap)
            self.assertIn("<loc>https://xiayxi.com/en/guides/worm-rider.html</loc>", sitemap)
            self.assertIn('hreflang="en"', sitemap)
            self.assertGreaterEqual(stats["en_guide_count"], 2)

    def test_newly_appended_same_day_games_receive_higher_added_seq_and_just_added_section(self):
        sample_games = [
            {
                "id": "earlier-popular",
                "title": "Earlier Popular",
                "title_zh": "上午高赞游戏",
                "play_url": "https://a.example.com",
                "genre": "动作/平台",
                "likes": 9999,
                "added_at": "2026-12-31",
                "status": "active",
            },
            {
                "id": "tonight-new",
                "title": "Tonight New",
                "title_zh": "今晚新增游戏",
                "play_url": "https://b.example.com",
                "genre": "RPG/冒险",
                "likes": 5,
                "added_at": "2026-12-31",
                "status": "active",
            },
        ]
        with tempfile.TemporaryDirectory() as td:
            docs_dir = Path(td) / "docs"
            readme = Path(td) / "README.md"
            build_site(sample_games, docs_dir, readme, repo_slug="ggyiyi888-ship-it/ai-game-atlas")
            pub = json.loads((docs_dir / "data/games.json").read_text(encoding="utf-8"))
            self.assertEqual(pub[0]["id"], "tonight-new")
            self.assertGreater(pub[0]["added_seq"], pub[1]["added_seq"])
            js = (docs_dir / "app.js").read_text(encoding="utf-8")
            self.assertIn("added_seq", js)
            self.assertIn("最新收录", js)
            self.assertIn("Just Added", js)

    def test_prompt_filter_copy_button_and_zero_cjk_leak_on_en_guide(self):
        sample_games = [
            {
                "id": "prompt-game",
                "title": "Prompt Racer",
                "title_zh": "提示词赛车",
                "play_url": "https://racer.example.com",
                "repo_url": "https://github.com/u/prompt-racer",
                "is_open_source": True,
                "genre": "竞速/物理",
                "models": ["GPT-6.3 Astra"],
                "tech_stack": ["Three.js"],
                "summary_zh": "测试带中文原始提示词的游戏。",
                "how_it_was_made": "两轮对话完成。",
                "has_prompt_or_method": True,
                "prompt_excerpt": "用 Three.js 写一个霓虹雨夜赛车游戏",
                "prompt_source": "x_prompt",
                "creator_note": "两轮对话手搓完成",
                "added_at": "2027-01-01",
                "status": "active",
            }
        ]
        with tempfile.TemporaryDirectory() as td:
            docs_dir = Path(td) / "docs"
            readme = Path(td) / "README.md"
            build_site(sample_games, docs_dir, readme, repo_slug="ggyiyi888-ship-it/ai-game-atlas")
            js = (docs_dir / "app.js").read_text(encoding="utf-8")
            zh_idx = (docs_dir / "index.html").read_text(encoding="utf-8")
            en_idx = (docs_dir / "en/index.html").read_text(encoding="utf-8")
            self.assertIn("onlyPrompt", js)
            self.assertIn("badge-prompt", js)
            self.assertIn("prompt-box", js)
            self.assertIn("btn-prompt", js)
            self.assertIn("copy-btn", js)
            self.assertIn("creator-quote", js)
            self.assertIn('id="navPromptsLink" href="#prompts">📝 提示词库</a>', zh_idx)
            self.assertIn('id="navPromptsLink" href="#prompts">📝 Prompts</a>', en_idx)
            pub = json.loads((docs_dir / "data/games.json").read_text(encoding="utf-8"))
            self.assertEqual(pub[0]["prompt_source"], "x_prompt")
            self.assertEqual(pub[0]["creator_note"], "两轮对话手搓完成")
            zh_guide = (docs_dir / "guides/prompt-game.html").read_text(encoding="utf-8")
            en_guide = (docs_dir / "en/guides/prompt-game.html").read_text(encoding="utf-8")
            self.assertIn("原作者原始提示词", zh_guide)
            self.assertIn("用 Three.js 写一个霓虹雨夜赛车游戏", zh_guide)
            en_no_switch = en_guide.replace("中文", "")
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_no_switch), "Chinese prompt leaked into EN guide!")
            for rel in ("index.html", "en/index.html", "about.html", "en/about.html", "guides/prompt-game.html", "en/guides/prompt-game.html", "games/index.html", "en/games/index.html", "games/prompt-game.html", "en/games/prompt-game.html"):
                page_html = (docs_dir / rel).read_text(encoding="utf-8")
                self.assertIn("https://www.googletagmanager.com/gtag/js?id=G-PVL6QMBLYZ", page_html, f"Missing GA4 tag in {rel}")
                self.assertIn("gtag('config', 'G-PVL6QMBLYZ');", page_html, f"Missing GA4 config in {rel}")
            en_game_page = (docs_dir / "en/games/prompt-game.html").read_text(encoding="utf-8")
            self.assertIn('"@type": "VideoGame"', en_game_page)
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_game_page.replace("中文", "")), "Chinese leaked into EN game page!")
            en_games_dir = (docs_dir / "en/games/index.html").read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_games_dir.replace("中文", "")), "Chinese leaked into EN games index!")
            sitemap = (docs_dir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("<loc>https://xiayxi.com/games/prompt-game.html</loc>", sitemap)
            self.assertIn("<loc>https://xiayxi.com/en/games/prompt-game.html</loc>", sitemap)


if __name__ == "__main__":
    unittest.main()
