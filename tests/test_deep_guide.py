import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts.build_site import build_site
from scripts.daily_pipeline import SAFE_GIT_STAGE_PATHS
from scripts.deep_guide_helper import pick_next_deep_guide_target, validate_and_save_deep_guide


class TestDeepGuidePipeline(unittest.TestCase):
    def test_safe_git_stage_paths_includes_deep_guides(self):
        self.assertIn("data/deep_guides.json", SAFE_GIT_STAGE_PATHS)
        joined = " ".join(SAFE_GIT_STAGE_PATHS)
        self.assertNotIn("deep_guide_dossier.json", joined)
        self.assertNotIn("new_deep_guide.json", joined)

    def test_pick_next_target_skips_covered_and_prioritizes_recent_oss(self):
        games = [
            {
                "id": "worm-rider",
                "title": "Worm Rider",
                "is_open_source": True,
                "repo_url": "https://github.com/amirmushichge/worm-rider",
                "status": "active",
                "added_at": "2026-12-30",
                "likes": 9999,
                "stars": 500,
            },
            {
                "id": "already-done",
                "title": "Already Done",
                "is_open_source": True,
                "repo_url": "https://github.com/u/already-done",
                "status": "active",
                "added_at": "2026-12-31",
                "likes": 500,
                "stars": 100,
            },
            {
                "id": "old-popular",
                "title": "Old Popular",
                "is_open_source": True,
                "repo_url": "https://github.com/u/old-popular",
                "status": "active",
                "added_at": "2026-12-01",
                "likes": 2000,
                "stars": 300,
            },
            {
                "id": "fresh-oss",
                "title": "Fresh OSS",
                "is_open_source": True,
                "repo_url": "https://github.com/u/fresh-oss",
                "status": "active",
                "added_at": "2026-12-31",
                "likes": 50,
                "stars": 10,
            },
            {
                "id": "closed-source",
                "title": "Closed Source",
                "is_open_source": False,
                "repo_url": "",
                "status": "active",
                "added_at": "2026-12-31",
                "likes": 9999,
            },
        ]
        existing_deep = {"already-done": {"zh": {}, "en": {}}}
        picked = pick_next_deep_guide_target(games, existing_deep, today="2026-12-31")
        self.assertIsNotNone(picked)
        self.assertEqual(picked["id"], "fresh-oss")

        # Once fresh-oss is also covered, fall back to highest popularity uncovered OSS repo
        existing_deep["fresh-oss"] = {"zh": {}, "en": {}}
        picked2 = pick_next_deep_guide_target(games, existing_deep, today="2026-12-31")
        self.assertIsNotNone(picked2)
        self.assertEqual(picked2["id"], "old-popular")

    def test_validate_and_save_deep_guide_enforces_quality_and_renders_bilingual(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "data").mkdir(parents=True, exist_ok=True)
            games = [
                {
                    "id": "dungeonslash",
                    "title": "DungeonSlash",
                    "title_zh": "DungeonSlash 纯代码暗黑地牢肉鸽",
                    "play_url": "https://dungeonslash.noghartt.dev",
                    "repo_url": "https://github.com/noghartt/dungeonslash",
                    "is_open_source": True,
                    "author": "@Noghartt",
                    "models": ["AI 辅助编程"],
                    "tech_stack": ["HTML5 / JS", "纯代码无素材"],
                    "genre": "RPG/冒险",
                    "summary_zh": "暗黑地牢肉鸽。",
                    "how_it_was_made": "纯代码生成。",
                    "has_prompt_or_method": True,
                    "preview_video": "assets/media/dungeonslash.mp4",
                    "preview_poster": "assets/media/dungeonslash.webp",
                    "likes": 80,
                    "stars": 40,
                    "added_at": "2026-12-31",
                    "status": "active",
                }
            ]
            (root / "data/games.json").write_text(json.dumps(games), encoding="utf-8")

            # Reject English article containing Chinese characters
            bad_payload = {
                "game_id": "dungeonslash",
                "source_files_reviewed": ["src/main.js"],
                "zh": {
                    "headline": "《DungeonSlash》深度源码拆解",
                    "lead": "导语" * 20,
                    "sections": [
                        ["一、架构", "正文内容很详细" * 30],
                        ["二、渲染", "正文内容很详细" * 30],
                        ["三、音效", "正文内容很详细" * 30],
                    ],
                    "takeaways": ["要点一", "要点二", "要点三"],
                },
                "en": {
                    "headline": "DungeonSlash Breakdown 中文泄露",
                    "lead": "Detailed lead paragraph about procedural rendering and game architecture. " * 3,
                    "sections": [
                        ["1. Architecture", "Deep technical analysis of source files and systems. " * 10],
                        ["2. Rendering", "Deep technical analysis of pixel canvas rendering pipeline. " * 10],
                        ["3. Audio", "Deep technical analysis of Web Audio procedural synth. " * 10],
                    ],
                    "takeaways": ["Takeaway one", "Takeaway two", "Takeaway three"],
                },
            }
            with self.assertRaises(ValueError):
                validate_and_save_deep_guide(root, bad_payload)

            # Valid payload saves and renders into BOTH zh and en guides
            good_payload = json.loads(json.dumps(bad_payload))
            good_payload["en"]["headline"] = "DungeonSlash Source Breakdown: Zero-Asset Gothic Roguelike Architecture"
            res = validate_and_save_deep_guide(root, good_payload)
            self.assertTrue(res["saved"])
            self.assertEqual(res["game_id"], "dungeonslash")

            docs_dir = root / "docs"
            readme = root / "README.md"
            build_site(games, docs_dir, readme, repo_slug="ggyiyi888-ship-it/ai-game-atlas", deep_guides_path=root / "data/deep_guides.json")

            zh_html = (docs_dir / "guides/dungeonslash.html").read_text(encoding="utf-8")
            en_html = (docs_dir / "en/guides/dungeonslash.html").read_text(encoding="utf-8")
            zh_hub = (docs_dir / "guides/index.html").read_text(encoding="utf-8")
            en_hub = (docs_dir / "en/guides/index.html").read_text(encoding="utf-8")

            self.assertIn("《DungeonSlash》深度源码拆解", zh_html)
            self.assertIn("src/main.js", zh_html)
            self.assertIn("深度源码精读", zh_hub)
            self.assertIn('<div class="guide-thumb">', zh_hub)
            self.assertIn('src="../assets/media/dungeonslash.webp"', zh_hub)

            self.assertIn("DungeonSlash Source Breakdown: Zero-Asset Gothic Roguelike Architecture", en_html)
            self.assertIn("src/main.js", en_html)
            self.assertIn("Deep-Dive Breakdown", en_hub)
            self.assertIn('<div class="guide-thumb">', en_hub)
            self.assertIn('src="../../assets/media/dungeonslash.webp"', en_hub)
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_html.replace(">中文<", "><")))

    def test_structured_step_by_step_tutorial_validation_and_rendering(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "data").mkdir(parents=True, exist_ok=True)
            games = [
                {
                    "id": "demo-step-game",
                    "title": "Demo Step Game",
                    "title_zh": "分步教学示例游戏",
                    "play_url": "https://demo-step.example.com",
                    "repo_url": "https://github.com/u/demo-step",
                    "is_open_source": True,
                    "author": "@u",
                    "models": ["Claude"],
                    "tech_stack": ["Three.js", "WebGL2"],
                    "genre": "动作/平台",
                    "summary_zh": "一款 3D 动作平台开源小游戏。",
                    "how_it_was_made": "用 Three.js 与程序化网格搭建关卡。",
                    "has_prompt_or_method": True,
                    "added_at": "2027-01-01",
                    "status": "active",
                },
                {
                    "id": "auto-oss-game",
                    "title": "Auto OSS FPS",
                    "title_zh": "自动指南 FPS",
                    "play_url": "https://auto-fps.example.com",
                    "repo_url": "https://github.com/u/auto-fps",
                    "is_open_source": True,
                    "author": "@u2",
                    "models": ["GPT-6.3 Astra"],
                    "tech_stack": ["Three.js", "单文件"],
                    "genre": "射击 FPS",
                    "summary_zh": "单文件浏览器 FPS 射击游戏。",
                    "how_it_was_made": "单 HTML 文件实现第一人称射击。",
                    "has_prompt_or_method": True,
                    "added_at": "2027-01-01",
                    "status": "active",
                },
            ]
            (root / "data/games.json").write_text(json.dumps(games), encoding="utf-8")

            rich_payload = {
                "game_id": "demo-step-game",
                "source_files_reviewed": ["index.html", "src/game.js"],
                "zh": {
                    "headline": "《Demo Step Game》手把手小白源码拆解",
                    "lead": "这份教程从零基础视角拆解整个 3D 平台跳跃游戏的源码结构，并给出 5 个可直接复制执行的步骤。",
                    "quick_start": {
                        "difficulty": "入门友好",
                        "time_estimate": "约 30 分钟",
                        "tools": "现代浏览器 + Cursor / Claude / ChatGPT",
                        "run_cmd": "git clone https://github.com/u/demo-step.git && cd demo-step && npx serve .",
                    },
                    "file_map": [
                        ["index.html", "游戏入口页", "加载 Three.js 与画布容器"],
                        ["src/game.js", "主循环与跳跃物理", "控制角色速度、重力与碰撞"],
                    ],
                    "sections": [
                        ["一、大白话看懂游戏是怎么跑起来的", "这是一款典型的三层结构网页游戏：画面层画方块，物理层算重力，输入层读键盘。" * 4],
                        ["二、核心代码拆解（src/game.js）", "在 src/game.js 中，每帧通过 deltaTime 更新垂直速度和地面碰撞，确保不同刷新率手感一致。" * 4],
                        ["三、为什么小白最容易写崩", "不要一次把关卡、音效、菜单全丢给 AI，拆成最小可跑版本再一步步加功能。" * 4],
                    ],
                    "build_steps": [
                        {
                            "title": "第 1 步：搭建空白 3D 舞台与方块主角",
                            "goal": "浏览器里出现一个蓝天地板和可移动的方块",
                            "explanation": "先把 Three.js 场景、灯光、相机和玩家立方体跑通，验证本地服务没有报错。",
                            "prompt": "帮我创建一个单文件 index.html，用 Three.js 搭建一个带平行光、网格地面和蓝色玩家方块的 3D 场景，支持 WASD 移动。",
                            "verify": "打开页面按 WASD 方块平滑移动，控制台无红字报错。",
                        },
                        {
                            "title": "第 2 步：加入重力跳跃与平台碰撞",
                            "goal": "方块能按空格跳起并稳稳落在悬浮平台上",
                            "explanation": "给主角加上垂直速度 vy 和重力加速度，每帧做 AABB 碰撞检测并处理落地重置。",
                            "prompt": "在刚才代码基础上加入空格跳跃、重力物理和 5 块高低错落的平台，支持站在平台顶面和掉落重生。",
                            "verify": "按空格可跳上第一块平台，掉出地图自动回到起点。",
                        },
                    ],
                    "pitfalls": [
                        ["直接双击 index.html 白屏报错 CORS", "不要双击文件，用 npx serve . 或 python -m http.server 启动本地服务访问 http://localhost:3000。"],
                    ],
                    "takeaways": ["先跑最小舞台再加物理", "每一步都先验收再发下一条提示词", "用本地 HTTP 服务避免跨域报错"],
                },
                "en": {
                    "headline": "Demo Step Game: Beginner Step-by-Step Source Breakdown & Build Guide",
                    "lead": "This hands-on tutorial breaks down the 3D platformer source code in plain English and walks you through building a playable clone step by step.",
                    "quick_start": {
                        "difficulty": "Beginner-friendly",
                        "time_estimate": "~30 minutes",
                        "tools": "Modern browser + Cursor / Claude / ChatGPT",
                        "run_cmd": "git clone https://github.com/u/demo-step.git && cd demo-step && npx serve .",
                    },
                    "file_map": [
                        ["index.html", "Entry page", "Loads Three.js and the WebGL canvas"],
                        ["src/game.js", "Main loop & jump physics", "Drives velocity, gravity, and AABB collisions"],
                    ],
                    "sections": [
                        ["1. How the Game Works in Plain English", "The codebase separates scene rendering, jump physics, and keyboard input into three tiny responsibilities so every tweak stays predictable. " * 3],
                        ["2. Core Code Walkthrough (src/game.js)", "Inside src/game.js, every frame integrates vertical velocity using clamped deltaTime so jump arcs feel identical on 60Hz and 144Hz monitors. " * 3],
                        ["3. Why One-Shot Prompts Usually Break", "Asking an AI for levels, audio, menus, and shaders all at once causes silent state bugs; locking one verifiable milestone per step avoids collapse. " * 3],
                    ],
                    "build_steps": [
                        {
                            "title": "Step 1: Build a Minimal 3D Stage & Player Cube",
                            "goal": "See a lit ground plane and a WASD-controlled cube in your browser",
                            "explanation": "Wire up the Three.js scene, directional light, follow camera, and player cube first to confirm everything renders cleanly.",
                            "prompt": "Create a single index.html using Three.js with a directional light, gridded ground plane, and a blue player cube moving smoothly with WASD.",
                            "verify": "Pressing WASD moves the cube smoothly with zero red console errors.",
                        },
                        {
                            "title": "Step 2: Add Gravity Jumping & Platform Collisions",
                            "goal": "Jump with Spacebar and land solidly on floating platforms",
                            "explanation": "Add vertical velocity and gravity with AABB collision boxes plus fall-respawn handling.",
                            "prompt": "Extend the scene with Spacebar jumping, gravity, and five staggered platforms with solid top landings and automatic respawn if falling off.",
                            "verify": "Jumping onto platforms feels crisp and falling resets you to spawn.",
                        },
                    ],
                    "pitfalls": [
                        ["Blank white screen / CORS error when double-clicking HTML", "Serve the folder over HTTP using npx serve . or python -m http.server instead of file:// URLs."],
                    ],
                    "takeaways": ["Lock the minimal stage before adding physics", "Verify every step visually before sending the next prompt", "Always test over a local HTTP server"],
                },
            }

            # Reject CJK leaked inside English build_steps
            bad_en = json.loads(json.dumps(rich_payload))
            bad_en["en"]["build_steps"][0]["prompt"] = "Create a scene 中文泄露"
            with self.assertRaises(ValueError):
                validate_and_save_deep_guide(root, bad_en)

            res = validate_and_save_deep_guide(root, rich_payload)
            self.assertTrue(res["saved"])

            docs_dir = root / "docs"
            readme = root / "README.md"
            build_site(games, docs_dir, readme, repo_slug="ggyiyi888-ship-it/ai-game-atlas", deep_guides_path=root / "data/deep_guides.json")

            zh_deep = (docs_dir / "guides/demo-step-game.html").read_text(encoding="utf-8")
            en_deep = (docs_dir / "en/guides/demo-step-game.html").read_text(encoding="utf-8")
            self.assertIn("guide-quickstart", zh_deep)
            self.assertIn("file-map-table", zh_deep)
            self.assertIn("step-card", zh_deep)
            self.assertIn("step-figure", zh_deep)
            self.assertIn("<svg class=\"step-svg\"", zh_deep)
            self.assertEqual(zh_deep.count('<div class="step-card">'), zh_deep.count('<figure class="step-figure">'))
            self.assertIn("copy-code-btn", zh_deep)
            self.assertIn("pitfall-list", zh_deep)
            self.assertIn("第 1 步：搭建空白 3D 舞台与方块主角", zh_deep)

            self.assertIn("step-card", en_deep)
            self.assertEqual(en_deep.count('<div class="step-card">'), en_deep.count('<figure class="step-figure">'))
            self.assertIn("Step 1: Build a Minimal 3D Stage &amp; Player Cube", en_deep)
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_deep.replace(">中文<", "><")))

            # Auto-generated guides for the other 33 OSS games should ALSO include rich step-by-step build tutorials with illustrations!
            zh_auto = (docs_dir / "guides/auto-oss-game.html").read_text(encoding="utf-8")
            en_auto = (docs_dir / "en/guides/auto-oss-game.html").read_text(encoding="utf-8")
            self.assertIn("step-card", zh_auto)
            self.assertEqual(zh_auto.count('<div class="step-card">'), 5)
            self.assertEqual(zh_auto.count('<figure class="step-figure">'), 5)
            self.assertIn("copy-code-btn", zh_auto)
            self.assertIn("git clone https://github.com/u/auto-fps", zh_auto)
            self.assertIn("step-card", en_auto)
            self.assertEqual(en_auto.count('<figure class="step-figure">'), 5)
            self.assertIsNone(re.search(r"[\u4e00-\u9fff]", en_auto.replace(">中文<", "><")))


if __name__ == "__main__":
    unittest.main()
