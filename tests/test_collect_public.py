import json
import unittest
from scripts.collect_public import (
    collect_from_astra_games,
    collect_from_cc0_lists,
    collect_from_devin_arcade,
    collect_from_frontier_games,
    collect_from_github_search,
    collect_from_hf_spaces,
    collect_from_itch_rss,
    collect_from_opengame,
    collect_from_patch_gg,
    collect_from_reddit,
    collect_from_roamhere,
    collect_from_show_hn,
    collect_from_spawn,
    collect_from_vibejam,
    collect_from_websim,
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

    def test_collect_from_patch_gg_extracts_games_and_meta(self):
        home_html = (
            '<a href="/games/acd576/frieren-magic">Frieren</a>'
            '<a href="/games/acd576/frieren-magic">Dup</a>'
            '<a href="/games/bob/star-arena">Star Arena</a>'
        )
        game_html = (
            '<meta property="og:title" content="Frieren&#x27;s Grimoire"/>'
            '<meta property="og:description" content="Explore nine living regions and master 70 spells."/>'
            '<meta property="og:image" content="https://patch.gg/api/cards/game/acd576/frieren-magic"/>'
            '<video src="https://cdn.patch.gg/media/levels/aa/bb/hash/960.mp4"></video>'
        )

        def fake_fetch(url):
            if url.rstrip("/") == "https://patch.gg":
                return home_html
            if "frieren-magic" in url:
                return game_html
            return "<title>Star Arena</title>"

        items, errs = collect_from_patch_gg("https://patch.gg/", fetcher=fake_fetch, limit=5)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["play_url"], "https://patch.gg/games/acd576/frieren-magic")
        self.assertEqual(items[0]["title"], "Frieren's Grimoire")
        self.assertEqual(items[0]["author"], "@acd576")
        self.assertEqual(items[0]["video_url"], "https://cdn.patch.gg/media/levels/aa/bb/hash/960.mp4")
        self.assertEqual(items[0]["source_channel"], "patch_gg")

    def test_collect_from_websim_extracts_games_prompts_and_videos(self):
        payload = json.dumps(
            {
                "feed": {
                    "data": [
                        {
                            "likes": 2102,
                            "project": {
                                "id": "abc123",
                                "title": "Minecraft Village Simulator [V2]",
                                "slug": "ai-minecraft-village",
                                "description": "3D village building simulator game",
                                "created_at": "2026-12-28T10:00:00Z",
                                "created_by": {"username": "RealDan"},
                                "thumbnail": {"url": "https://project-screenshots.websim.com/thumb1"},
                                "video": {"url": "https://api.websim.com/blobs/demo1.mp4"},
                            },
                            "site": {
                                "model": "gemini-3-flash",
                                "link_url": "/p/abc123",
                                "prompt": {"type": "plaintext", "text": "Build a 3D Three.js voxel village game with villagers"},
                            },
                        },
                        {
                            "likes": 900,
                            "project": {
                                "id": "spam99",
                                "title": "AI will add whatever you comment Multiplayer",
                                "slug": "comment-adder",
                                "description": "comment to add random text",
                                "created_at": "2026-12-28T10:00:00Z",
                                "created_by": {"username": "Spammer"},
                            },
                            "site": {"model": "", "link_url": "/p/spam99"},
                        },
                    ]
                }
            }
        )
        items, errs = collect_from_websim("https://websim.com/api/v1/feed/trending?limit=10", fetcher=lambda u: payload, limit=10)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["play_url"], "https://websim.com/p/abc123")
        self.assertEqual(items[0]["video_url"], "https://api.websim.com/blobs/demo1.mp4")
        self.assertEqual(items[0]["image_url"], "https://project-screenshots.websim.com/thumb1")
        self.assertIn("Three.js voxel", items[0]["prompt_excerpt"])
        self.assertIn("Gemini", items[0]["models_hint"][0])
        self.assertEqual(items[0]["source_channel"], "websim")

    def test_collect_from_devin_arcade_parses_sitemap_and_game_pages(self):
        sitemap = """<?xml version="1.0" encoding="UTF-8"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://devinarcade.com/</loc></url>
          <url><loc>https://devinarcade.com/g/neon-drift</loc></url>
          <url><loc>https://devinarcade.com/g/lanternfall</loc></url>
        </urlset>"""
        page_html = (
            '<meta property="og:title" content="Neon Drift: play free online · Devin Arcade" />'
            '<meta property="og:description" content="Fly down a neon synthwave highway in a three-lane 3D runner." />'
            '<img src="https://play.devinarcade.com/x/y/thumbnail.png" />'
        )

        def fake_fetch(url):
            if url.endswith("sitemap.xml"):
                return sitemap
            return page_html

        items, errs = collect_from_devin_arcade("https://devinarcade.com/sitemap.xml", fetcher=fake_fetch, limit=5)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["play_url"], "https://devinarcade.com/g/neon-drift")
        self.assertEqual(items[0]["title"], "Neon Drift")
        self.assertEqual(items[0]["image_url"], "https://play.devinarcade.com/x/y/thumbnail.png")
        self.assertEqual(items[0]["source_channel"], "devin_arcade")

    def test_collect_from_hf_spaces_filters_static_playable_games(self):
        payload = json.dumps(
            [
                {
                    "id": "JohnVeds15/arcade-3d-games",
                    "sdk": "static",
                    "likes": 18,
                    "lastModified": "2026-12-22T00:00:00Z",
                    "cardData": {
                        "title": "Arcade 3D",
                        "short_description": "Playable Three.js mini-games built with AI",
                        "tags": ["deepsite-v3"],
                    },
                },
                {
                    "id": "org/gradio-asset-tool",
                    "sdk": "gradio",
                    "likes": 120,
                    "lastModified": "2026-12-22T00:00:00Z",
                    "cardData": {"title": "Game Asset Studio", "short_description": "3D asset tool"},
                },
            ]
        )
        items, errs = collect_from_hf_spaces(["3d game"], fetcher=lambda u: payload, limit_per_query=10)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["play_url"], "https://huggingface.co/spaces/JohnVeds15/arcade-3d-games")
        self.assertEqual(items[0]["source_channel"], "hf_spaces")
        self.assertEqual(items[0]["author"], "@JohnVeds15")

    def test_collect_from_reddit_extracts_playable_links_and_video(self):
        payload = json.dumps(
            {
                "data": [
                    {
                        "title": "Built a 3D Three.js flight game with Claude",
                        "url": "https://v.redd.it/xyz123",
                        "selftext": "Play here: https://sky-flight.vercel.app and code at https://github.com/pilot/sky-flight",
                        "permalink": "/r/threejs/comments/abc/flight_game/",
                        "author": "pilotdev",
                        "score": 45,
                        "created_utc": 1798000000,
                        "secure_media": {"reddit_video": {"fallback_url": "https://v.redd.it/xyz123/DASH_720.mp4"}},
                    },
                    {
                        "title": "Cool screenshot only",
                        "url": "https://i.redd.it/pic.png",
                        "selftext": "no link yet",
                        "permalink": "/r/threejs/comments/def/pic/",
                        "author": "artist",
                        "score": 99,
                        "created_utc": 1798000000,
                    },
                ]
            }
        )
        items, errs = collect_from_reddit(
            [{"subreddit": "threejs", "query": "game"}],
            fetcher=lambda u: payload,
            limit_per_feed=10,
        )
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["play_url"], "https://sky-flight.vercel.app")
        self.assertEqual(items[0]["repo_url"], "https://github.com/pilot/sky-flight")
        self.assertEqual(items[0]["video_url"], "https://v.redd.it/xyz123/DASH_720.mp4")
        self.assertEqual(items[0]["post_url"], "https://www.reddit.com/r/threejs/comments/abc/flight_game/")
        self.assertEqual(items[0]["source_channel"], "reddit:threejs")

    def test_collect_from_astra_games_parses_mcp_and_filters_games(self):
        mcp_resp = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(
                                {
                                    "games": [
                                        {
                                            "id": 3908,
                                            "title": "Hogwarts",
                                            "kind": "game",
                                            "maker": "Aryan Bedi",
                                            "likes": 16,
                                            "has_prompt": True,
                                            "page_url": "https://astra-games.ycombinator.com/g/hogwarts-30k",
                                            "play_url": "https://hogwarts-first-flight.vercel.app/",
                                            "x_post_url": "https://x.com/aryan/status/123",
                                            "source_url": "https://github.com/aryanbedi19/harry-potter-game",
                                            "thumbnail_url": "https://astra-games.ycombinator.com/thumbnails/3908",
                                        },
                                        {
                                            "id": 3909,
                                            "title": "A 3D Video",
                                            "kind": "video",
                                            "maker": "Bob",
                                            "play_url": "https://example.com/v",
                                        },
                                    ]
                                }
                            ),
                        }
                    ]
                },
            }
        )
        items, errs = collect_from_astra_games(
            "https://astra-games.ycombinator.com/mcp/public",
            post_fetcher=lambda u, body: mcp_resp,
            limit=10,
        )
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["source_channel"], "astra_games")
        self.assertEqual(items[0]["play_url"], "https://hogwarts-first-flight.vercel.app")
        self.assertEqual(items[0]["repo_url"], "https://github.com/aryanbedi19/harry-potter-game")
        self.assertEqual(items[0]["post_url"], "https://x.com/aryan/status/123")
        self.assertIn("prompt available", items[0]["raw_text"])

    def test_collect_from_frontier_games_filters_play_tier_and_extracts_meta(self):
        yaml_sample = """
- id: out-of-the-box
  title: Out of the Box
  model: claude-opus-5.5
  tier: play
  creator_name: tanuu5
  date: '2026-09-26'
  play_url: https://tanuu5.github.io/out-of-the-box/
  repo_url: https://github.com/tanuu5/out-of-the-box
  prompt_url: https://github.com/tanuu5/out-of-the-box#prompt
  engine: Three.js
  genre: Stealth
  description: Stealth lab game.
  post_likes: 88
- id: watch-only
  title: Watch Only Demo
  model: grok-5
  tier: watch
  play_url: https://example.com/watch
"""
        items, errs = collect_from_frontier_games(
            "https://raw.githubusercontent.com/theolundqvist/frontier-games/main/data/games.yaml",
            fetcher=lambda u: yaml_sample,
            limit=10,
        )
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["source_channel"], "frontier_games")
        self.assertEqual(items[0]["models_hint"], ["Claude Opus 5.5"])
        self.assertEqual(items[0]["repo_url"], "https://github.com/tanuu5/out-of-the-box")
        self.assertEqual(items[0]["likes"], 88)

    def test_collect_from_vibejam_filters_up_free_ai_entries(self):
        payload = json.dumps(
            [
                {
                    "timestamp": "2026-04-02T19:36:34+00:00",
                    "x_username": "@op__nico",
                    "game_name": "Slay the Spore",
                    "made_with": "Gemini 3.1 and Codex",
                    "game_url": "https://slaythespore.netlify.app",
                    "pitch": "Slay the Spire meets Spore",
                    "genre": "Strategy",
                    "ai_written": "Yes",
                    "free_web_accessible": "Yes",
                    "engine": "ThreeJS",
                    "is_up": True,
                },
                {
                    "timestamp": "2026-04-02T19:36:34+00:00",
                    "game_name": "Offline Game",
                    "game_url": "https://offline.example.com",
                    "ai_written": "Yes",
                    "free_web_accessible": "Yes",
                    "is_up": False,
                },
            ]
        )
        items, errs = collect_from_vibejam("https://vibejam.com/2026/games.json", fetcher=lambda u: payload, limit=10)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["source_channel"], "vibejam")
        self.assertEqual(items[0]["play_url"], "https://slaythespore.netlify.app")
        self.assertEqual(items[0]["author"], "@op__nico")
        self.assertIn("Gemini", items[0]["models_hint"])

    def test_collect_from_opengame_parses_cards_and_skips_maxblade(self):
        html_sample = (
            '<a class="og-case" data-admin-title="Howdy, Mr. Bug" href="/@yukajii/howdy-mr-bug">'
            '<span class="og-case__box" data-clip="https://media.opengamesandbox.com/a/hover.mp4">'
            '<img srcSet="/_next/image?url=https%3A%2F%2Fmedia.opengamesandbox.com%2Fa%2Fstill.jpg&amp;w=384"/>'
            '<span class="og-badge__label">Tower defense</span></span></a>'
            '<a class="og-case" data-admin-title="Mayday" href="/@maxblade/mayday">'
            '<span class="og-case__box" data-clip="https://media.opengamesandbox.com/b/hover.mp4"></span></a>'
        )
        items, errs = collect_from_opengame("https://opengame.io/", fetcher=lambda u: html_sample, limit=10)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["source_channel"], "opengame")
        self.assertEqual(items[0]["play_url"], "https://opengame.io/@yukajii/howdy-mr-bug")
        self.assertEqual(items[0]["video_url"], "https://media.opengamesandbox.com/a/hover.mp4")
        self.assertEqual(items[0]["image_url"], "https://media.opengamesandbox.com/a/still.jpg")

    def test_collect_from_roamhere_extracts_playable_stories_only(self):
        html_sample = (
            '<li class="story story-normal">'
            '<a class="shot" href="./#/minga"><img src="shots/minga.webp"></a>'
            '<div class="words"><p class="when"><b>Munich</b> <time datetime="2027-01-02">2 Jan</time></p>'
            '<h3>A pigeon over Munich</h3><p>Fly over Munich.</p>'
            '<p class="from">Minga · <a href="https://x.com/agilofingr/status/2139002457581600890">On X</a></p>'
            '<div class="go"><a class="enter" href="https://minga.city/" data-game="">Get in</a></div></div></li>'
            '<li class="story brief"><div class="words"><h3>No direct play link</h3></div></li>'
        )
        items, errs = collect_from_roamhere("https://roamhere.org/news", fetcher=lambda u: html_sample, limit=10)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["source_channel"], "roamhere")
        self.assertEqual(items[0]["title"], "Minga")
        self.assertEqual(items[0]["play_url"], "https://minga.city")
        self.assertEqual(items[0]["post_url"], "https://x.com/agilofingr/status/2139002457581600890")
        self.assertEqual(items[0]["author"], "@agilofingr")
        self.assertEqual(items[0]["image_url"], "https://roamhere.org/shots/minga.webp")
        self.assertEqual(items[0]["posted_at"], "2027-01-02")


if __name__ == "__main__":
    unittest.main()
