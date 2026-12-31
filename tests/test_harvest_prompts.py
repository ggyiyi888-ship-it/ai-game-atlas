import json
import unittest
from scripts.harvest_prompts import (
    backfill_games_prompts,
    extract_creator_build_note,
    extract_explicit_prompt,
    harvest_from_github_repo,
    harvest_from_websim,
    harvest_from_x_post,
    harvest_prompt_for_game,
)


class TestHarvestPrompts(unittest.TestCase):
    def test_extract_explicit_prompt_from_english_and_chinese_posts(self):
        t1 = (
            'GPT 6.3 Astra makes a FPS in 18mins, yes 18mins....\n\n'
            'Prompt: "MAKE AN FPS, EVERYTHING ULTRA REALISTIC then make a beautiful trailer mp4"\n\n'
            'Are you actually kidding me right now? https://t.co/abc123'
        )
        p1 = extract_explicit_prompt(t1)
        self.assertEqual(p1, "MAKE AN FPS, EVERYTHING ULTRA REALISTIC then make a beautiful trailer mp4")

        t2 = (
            "用 Claude Fable 5.2 做的小游戏！\n"
            "完整提示词：创建一个赛博朋克雨夜单文件 Three.js 赛车游戏，加入霓虹倒影与程序化音效。\n\n"
            "试玩链接 https://t.co/xyz"
        )
        p2 = extract_explicit_prompt(t2)
        self.assertIn("赛博朋克雨夜单文件 Three.js 赛车游戏", p2)
        self.assertNotIn("https://t.co/xyz", p2)

        # Should reject non-prompt pointers like "prompt in replies"
        self.assertEqual(extract_explicit_prompt("Prompt: in comments below!"), "")
        self.assertEqual(extract_explicit_prompt("提示词：见评论区"), "")

        # Natural first-person author prompt phrasing
        t3 = "I asked Fable 5.2 to make a procedural, open-world RPG, playable in your browser\n\nIt fits in 300kB."
        self.assertIn("make a procedural, open-world RPG", extract_explicit_prompt(t3))

        t4 = "我只在 Claude 里发了一条消息，大意是：做一个 3D 版的类吸血鬼幸存者，画面尽量接近 3A。\n\n结果太惊艳了"
        self.assertIn("做一个 3D 版的类吸血鬼幸存者", extract_explicit_prompt(t4))

        t5 = "Same prompt: build a pinball game\n\nClaude vs Gemini comparison"
        self.assertEqual(extract_explicit_prompt(t5), "build a pinball game")

    def test_extract_explicit_prompt_from_markdown_section(self):
        readme = (
            "# Neon Drift\n\nA browser racing game.\n\n"
            "## Prompt\n"
            "Build a 3D synthwave highway racer using Three.js WebGL2 with procedural synthwave audio and zero external assets.\n\n"
            "## License\nMIT\n"
        )
        p = extract_explicit_prompt(readme)
        self.assertIn("Build a 3D synthwave highway racer", p)
        self.assertNotIn("MIT", p)

    def test_extract_creator_build_note_keeps_real_method_and_skips_fluff(self):
        good = (
            "Claude Fable 5.2 produced this game - fully in code\n"
            "220kb, 3400 lines of code, 10 prompts\n"
            "every model built from scratch in Claude Code https://t.co/abc"
        )
        note = extract_creator_build_note(good)
        self.assertIn("3400 lines of code", note)
        self.assertNotIn("https://t.co/abc", note)

        fluff = "Check this out lol https://t.co/abc"
        self.assertEqual(extract_creator_build_note(fluff), "")

    def test_harvest_from_x_post_extracts_both_prompt_and_creator_note(self):
        fx_payload = json.dumps(
            {
                "tweet": {
                    "text": (
                        'Built this in 12 mins with GPT-6.3 Astra.\n\n'
                        'Prompt: "Create a playable 3D desert sandworm riding game in single-file Three.js with dynamic dunes."'
                    )
                }
            }
        )
        res = harvest_from_x_post("https://x.com/dev/status/123456", fetcher=lambda u: fx_payload)
        self.assertEqual(res["prompt_source"], "x_prompt")
        self.assertIn("3D desert sandworm riding game", res["prompt_excerpt"])
        self.assertIn("12 mins with GPT-6.3 Astra", res["creator_note"])

    def test_harvest_from_github_repo_reads_prompt_md_or_readme_section(self):
        def fake_fetch(url):
            if url.endswith("/PROMPT.md"):
                return "# Initial Prompt\nBuild a WebGPU flight simulator with volumetric clouds and real elevation tiles."
            raise RuntimeError("404")

        res = harvest_from_github_repo("https://github.com/alice/tailfin", fetcher=fake_fetch)
        self.assertEqual(res["prompt_source"], "github_prompt")
        self.assertIn("WebGPU flight simulator", res["prompt_excerpt"])

    def test_harvest_from_websim_picks_version_1_initial_prompt(self):
        rev_payload = json.dumps(
            {
                "revisions": {
                    "data": [
                        {
                            "project_revision": {"version": 5},
                            "site": {"prompt": {"type": "plaintext", "text": "fix button color"}},
                        },
                        {
                            "project_revision": {"version": 1},
                            "site": {
                                "prompt": {
                                    "type": "plaintext",
                                    "text": "Build an immersive 3D Minecraft village simulator with autonomous AI villagers",
                                }
                            },
                        },
                    ]
                }
            }
        )
        res = harvest_from_websim("https://websim.com/p/abc123", fetcher=lambda u: rev_payload)
        self.assertEqual(res["prompt_source"], "websim_v1")
        self.assertIn("3D Minecraft village simulator", res["prompt_excerpt"])

    def test_backfill_games_prompts_updates_active_games_only(self):
        games = [
            {
                "id": "g1",
                "status": "active",
                "play_url": "https://g1.example.com",
                "post_url": "https://x.com/dev/status/111",
                "prompt_excerpt": "",
            },
            {
                "id": "g2",
                "status": "offline",
                "play_url": "https://g2.example.com",
                "post_url": "https://x.com/dev/status/222",
                "prompt_excerpt": "",
            },
        ]

        def fake_fetch(url):
            return json.dumps(
                {
                    "tweet": {
                        "text": 'One-shot prompt: "Make a retro neon tank battle game with WebGL2 bloom and procedural SFX."'
                    }
                }
            )

        stats = backfill_games_prompts(games, max_workers=1, fetcher=fake_fetch)
        self.assertEqual(stats["scanned"], 1)
        self.assertEqual(stats["prompts_found"], 1)
        self.assertIn("retro neon tank battle game", games[0]["prompt_excerpt"])
        self.assertEqual(games[0]["prompt_source"], "x_prompt")
        self.assertEqual(games[1]["prompt_excerpt"], "")


if __name__ == "__main__":
    unittest.main()
