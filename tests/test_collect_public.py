import json
import unittest
from scripts.collect_public import (
    collect_from_cc0_lists,
    collect_from_github_search,
    collect_from_itch_rss,
    collect_from_show_hn,
    collect_from_spawn,
    collect_public_candidates,
)


class TestCollectPublic(unittest.TestCase):
    def test_cc0_lists_filter_games_only_and_extract_repo(self):
        payload = json.dumps(
            [
                {
                    "section": "游戏",
                    "title": "Game A",
                    "title_zh": "游戏A",
                    "url": "https://a.github.io/game/",
                    "extra_links": ["https://github.com/dev/game-a"],
                    "post": "https://x.com/dev/status/111",
                    "author": "dev",
                    "description": "Made with Fable 5.2",
                    "description_zh": "Fable 5.2 制作",
                    "likes": 320,
                    "added": "2026-12-01",
                    "preview": "assets/gifs/001.gif",
                    "videos": [{"url": "https://video.twimg.com/a.mp4"}],
                },
                {
                    "section": "网页与工具",
                    "title": "Not a game",
                    "url": "https://tool.dev",
                    "post": "https://x.com/dev/status/222",
                    "author": "dev",
                    "likes": 500,
                },
                {
                    "section": "video-only",
                    "title": "Video only",
                    "url": None,
                    "post": "https://x.com/dev/status/333",
                    "author": "dev",
                    "likes": 900,
                },
            ]
        )
        items, errs = collect_from_cc0_lists(
            [{"name": "awesome-fable-5.2", "url": "https://raw.githubusercontent.com/u/repo/main/data/works.json", "model": "Claude Fable 5.2"}],
            fetcher=lambda u: payload,
        )
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["repo_url"], "https://github.com/dev/game-a")
        self.assertEqual(items[0]["video_url"], "https://video.twimg.com/a.mp4")
        self.assertEqual(items[0]["preview_gif_url"], "https://raw.githubusercontent.com/u/repo/main/assets/gifs/001.gif")
        self.assertEqual(items[0]["models_hint"], ["Claude Fable 5.2"])

    def test_github_search_extracts_playable_homepage_and_survives_rate_limit(self):
        gh_ok = json.dumps(
            {
                "items": [
                    {
                        "name": "pixel-quest",
                        "full_name": "alice/pixel-quest",
                        "html_url": "https://github.com/alice/pixel-quest",
                        "homepage": "https://alice.github.io/pixel-quest",
                        "description": "Three.js RPG made with Claude",
                        "stargazers_count": 42,
                        "owner": {"login": "alice", "html_url": "https://github.com/alice"},
                        "pushed_at": "2026-12-29T10:00:00Z",
                        "topics": ["threejs", "claude"],
                    },
                    {
                        "name": "no-demo",
                        "full_name": "bob/no-demo",
                        "html_url": "https://github.com/bob/no-demo",
                        "homepage": "",
                        "description": "No live url",
                        "stargazers_count": 10,
                        "owner": {"login": "bob", "html_url": "https://github.com/bob"},
                        "pushed_at": "2026-12-29T10:00:00Z",
                        "topics": [],
                    },
                ]
            }
        )

        def fake_fetch(url):
            if "fail-query" in url:
                raise RuntimeError("HTTP 403 rate limit")
            return gh_ok

        items, errs = collect_from_github_search(["threejs claude game", "fail-query"], fetcher=fake_fetch)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["play_url"], "https://alice.github.io/pixel-quest")
        self.assertEqual(items[0]["stars"], 42)
        self.assertEqual(len(errs), 1)

    def test_collect_public_candidates_aggregates_without_failing_all(self):
        sources_cfg = {"cc0_lists": [{"name": "broken", "url": "https://broken/works.json", "model": "X"}]}
        queries_cfg = {"github_queries": ["ok-q"]}
        gh_ok = json.dumps(
            {
                "items": [
                    {
                        "name": "demo",
                        "full_name": "a/demo",
                        "html_url": "https://github.com/a/demo",
                        "homepage": "https://demo.vercel.app",
                        "description": "AI browser game",
                        "stargazers_count": 15,
                        "owner": {"login": "a", "html_url": "https://github.com/a"},
                        "pushed_at": "2026-12-29T10:00:00Z",
                        "topics": ["game"],
                    }
                ]
            }
        )

        def fake_fetch(url):
            if "broken" in url:
                raise RuntimeError("timeout")
            return gh_ok

        items, report = collect_public_candidates(sources_cfg, queries_cfg, fetcher=fake_fetch)
        self.assertEqual(len(items), 1)
        self.assertEqual(report["github_found"], 1)
        self.assertEqual(len(report["errors"]), 1)

    def test_github_search_skips_non_game_awesome_and_skill_repos(self):
        gh_mixed = json.dumps(
            {
                "items": [
                    {
                        "name": "awesome-mcp-servers",
                        "full_name": "u/awesome-mcp-servers",
                        "html_url": "https://github.com/u/awesome-mcp-servers",
                        "homepage": "https://u.github.io/awesome-mcp-servers",
                        "description": "A curated list of MCP servers and agent skills",
                        "stargazers_count": 900,
                        "owner": {"login": "u", "html_url": "https://github.com/u"},
                        "pushed_at": "2026-12-29T10:00:00Z",
                        "topics": ["mcp", "awesome"],
                    },
                    {
                        "name": "star-drift",
                        "full_name": "u/star-drift",
                        "html_url": "https://github.com/u/star-drift",
                        "homepage": "https://u.github.io/star-drift",
                        "description": "Playable WebGL2 racing game built with Claude",
                        "stargazers_count": 12,
                        "owner": {"login": "u", "html_url": "https://github.com/u"},
                        "pushed_at": "2026-12-29T10:00:00Z",
                        "topics": ["webgl2", "browser-game"],
                    },
                ]
            }
        )
        items, errs = collect_from_github_search(["webgl game"], fetcher=lambda u: gh_mixed)
        self.assertEqual(errs, [])
        self.assertEqual([x["title"] for x in items], ["star-drift"])

    def test_collect_from_show_hn_filters_playable_and_links_discussion(self):
        hn_payload = json.dumps(
            {
                "hits": [
                    {
                        "objectID": "999001",
                        "title": "Show HN: Neon Drift – a Three.js browser racing game",
                        "url": "https://neondrift.vercel.app",
                        "author": "indiedev",
                        "points": 84,
                        "created_at": "2026-12-29T12:00:00Z",
                        "story_text": "Built with Claude Code. Source at https://github.com/indiedev/neon-drift",
                    },
                    {
                        "objectID": "999002",
                        "title": "Show HN: iOS TestFlight game",
                        "url": "https://testflight.apple.com/join/abc",
                        "author": "iosdev",
                        "points": 50,
                        "created_at": "2026-12-29T12:00:00Z",
                    },
                ]
            }
        )
        items, errs = collect_from_show_hn(["browser game"], fetcher=lambda u: hn_payload)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["play_url"], "https://neondrift.vercel.app")
        self.assertEqual(items[0]["repo_url"], "https://github.com/indiedev/neon-drift")
        self.assertEqual(items[0]["post_url"], "https://news.ycombinator.com/item?id=999001")
        self.assertEqual(items[0]["likes"], 84)

    def test_collect_from_itch_rss_parses_xml_and_cover_image(self):
        xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel>
          <item>
            <plainTitle>ROTA: Bend Gravity</plainTitle>
            <title>ROTA: Bend Gravity [Free] [Puzzle]</title>
            <link>https://harmonymonroe.itch.io/rota</link>
            <imageurl>https://img.itch.zone/cover.jpg</imageurl>
            <pubDate>Wed, 30 Dec 2026 12:20:48 GMT</pubDate>
            <description>Gravity flipping puzzle game</description>
          </item>
        </channel></rss>"""
        items, errs = collect_from_itch_rss(
            [{"name": "itch-open-source", "url": "https://itch.io/test.xml", "tag": "open-source"}],
            fetcher=lambda u: xml_sample,
        )
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "ROTA: Bend Gravity")
        self.assertEqual(items[0]["play_url"], "https://harmonymonroe.itch.io/rota")
        self.assertEqual(items[0]["image_url"], "https://img.itch.zone/cover.jpg")
        self.assertEqual(items[0]["posted_at"], "2026-12-30")

    def test_collect_from_spawn_extracts_unique_game_urls(self):
        html_sample = '<a href="/@alice/dungeon-pinball">Play</a><a href="/@alice/dungeon-pinball">Again</a><a href="/@bob/star-racer">Go</a>'
        items, errs = collect_from_spawn("https://www.spawn.co/", fetcher=lambda u: html_sample, limit=10)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["play_url"], "https://www.spawn.co/@alice/dungeon-pinball")
        self.assertEqual(items[0]["author"], "@alice")


if __name__ == "__main__":
    unittest.main()
