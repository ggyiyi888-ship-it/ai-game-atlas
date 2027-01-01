import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.collect_showcases import YT, collect, latest, public_get, video_id
from scripts.common import PROJECT_ROOT, save_json

A, B = "x6FGEYNgBDY", "_sIixvt--7w"
CID = "UCCmKG_jTmuEhXqioTXbOXOQ"


def watch(description, video=A):
    body = {"videoDetails": {"title": "showcase", "videoId": video,
                             "author": "tutorial channel", "shortDescription": description}}
    return "<script>var ytInitialPlayerResponse = " + json.dumps(body) + ";</script>"


class TestShowcases(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_ids_and_network_boundary(self):
        self.assertEqual(video_id(f"{YT}/watch?v={A}&t=29s"), A)
        self.assertEqual(video_id(f"https://youtu.be/{B}"), B)
        with self.assertRaises(ValueError):
            video_id(f"https://www.youtube.com.example/watch?v={A}")
        with self.assertRaises(ValueError):
            public_get("https://localhost/secret")
        with patch("requests.Session.get") as get:
            get.return_value.__enter__.return_value.status_code = 302
            with self.assertRaises(ValueError):
                public_get(f"{YT}/watch?v={A}")
            self.assertFalse(get.call_args.kwargs["allow_redirects"])

    def test_latest_rss_then_public_page(self):
        def feed(url):
            self.assertIn("/feeds/", url)
            return f'<feed xmlns:yt="a"><entry><yt:videoId>{B}</yt:videoId></entry></feed>'
        self.assertEqual(latest(CID, feed), ([B], "rss"))
        self.assertEqual(latest(CID, lambda _: f'"videoId":"{A}","videoId":"{A}"'), ([A], "channel"))

    def test_post_provenance_and_api_fallback(self):
        calls = []

        def get(url):
            calls.append(url)
            if url.startswith(YT):
                video = url.split("=")[-1]
                return watch("00:15 - Race\n@other https://twitter.com/other/status/1234/video/2?s=3", video)
            if url.startswith("https://api.fxtwitter.com/"):
                return "not json"
            self.assertEqual(url, "https://api.vxtwitter.com/other/status/1234")
            return json.dumps({"tweetID":"1234", "text":"See this", "external_urls":["https://play.example/map"]})
        cfg = {"providers":["localhost", "api.fxtwitter.com", "api.vxtwitter.com"],
               "attribution":{"1234":{"role":"relay","author":"@designer","evidence":["https://other.example/"]}}}
        report = collect([A,A,B],config=cfg,fetch=get,root=self.root)
        self.assertEqual(len(calls),4)
        [item] = report["candidates"]
        self.assertEqual([s["video_id"] for s in item["sources"]], [A,B])
        self.assertEqual(item["sources"][0]["seconds"],15)
        self.assertTrue(item["post_url"].endswith("/video/2"))
        self.assertEqual((item["poster"],item["author"]),("@other","@designer"))
        self.assertEqual(item["status"],"needs_review")
        self.assertEqual(item["play_url"],"https://play.example/map")
        self.assertFalse(item["verified"])

    def test_recent_topic_filter_and_explicit_override(self):
        def get(url):
            if "/feeds/" in url:
                return f"<feed><entry><videoId>{A}</videoId></entry><entry><videoId>{B}</videoId></entry></feed>"
            if url.endswith(B):
                return watch("00:01 New product launch", B)
            return watch("00:17 Test 1: arcade game")
        cfg = {"channels":[{"id":CID, "keywords":["game"]}]}
        report = collect(recent=2, root=self.root, config=cfg, fetch=get)
        self.assertEqual(report["discovery"][CID],"rss")
        self.assertEqual(report["skipped"][0]["video_id"], B)
        self.assertEqual(len(report["videos"]),1)
        forced = collect([B], recent=2, root=self.root, config=cfg, fetch=get)
        self.assertEqual(len(forced["videos"]),2)

    def test_unavailable_or_over_budget_posts_remain_leads(self):
        calls = []
        def get(url):
            if url.startswith(YT):
                return watch("https://x.com/a/status/36\nhttps://x.com/b/status/33")
            calls.append(url)
            raise TimeoutError("private transport details")
        report = collect([A],root=self.root,fetch=get,limit=1)
        self.assertEqual(len(calls),2)
        self.assertTrue(all("status/36" in url for url in calls))
        self.assertEqual([c["status"] for c in report["candidates"]],["needs_review"]*2)
        self.assertNotIn("private transport details",str(report))
        self.assertEqual(report["errors"][0]["post"],"36")

    def test_old_unread_post_retries_after_new_posts_within_budget(self):
        old = collect([A], root=self.root, limit=0, fetch=lambda _: watch(
            "00:29 Racing game\nhttps://x.com/old/status/88/video/2"))
        save_json(self.root / "data/showcase_candidates.json", old)
        calls = []

        def get(url):
            if url.startswith(YT):
                return watch("https://x.com/new/status/99", B)
            calls.append(url)
            return json.dumps({"tweet": {"text": "Play https://demo.test/go"}})

        only_new = collect([B], root=self.root, fetch=get, limit=1, retry_archive=True)
        self.assertEqual(len(only_new["candidates"]), 1)
        self.assertEqual(calls, ["https://api.fxtwitter.com/new/status/99"])
        again = collect([B], root=self.root, fetch=get, limit=2, retry_archive=True)
        new, previous = again["candidates"]
        self.assertEqual(new["poster"], "@new")
        self.assertEqual(previous["sources"], old["candidates"][0]["sources"])
        self.assertEqual(previous["metadata"], "resolved")
        self.assertEqual(previous["verified"], False)
        self.assertEqual(previous["play_url"], "https://demo.test/go")
        self.assertEqual(calls.count("https://api.fxtwitter.com/old/status/88"), 1)

    def test_read_only_catalog_and_nested_links(self):
        data = self.root/"data"
        save_json(data/"games.json",[{"post_url":"https://x.com/someone/status/23"}])
        save_json(data/"pending.json",[{"play_url":"https://play.example/"}])
        save_json(data/"seen.json",{"repos":{"https://github.com/o/r":"accepted"}})
        before = {f:f.read_bytes() for f in data.iterdir()}
        desc = ("https://x.com/someone/status/23/video/2\nhttps://play.example/?utm_medium=old\n"
                "https://github.com/O/R/tree/main\nhttps://x.com/test/status/25")
        def get(url):
            if url.startswith(YT):
                return watch(desc)
            self.assertTrue(url.startswith("https://api.fxtwitter.com/"))
            return json.dumps({"tweet":{"text":"Demo", "author":{"website":{"url":"https://example.org/about"}},
                                       "quote":{"text":"Try https://elsewhere.example/"},"media":{"videos":[{}]}}})
        rows = collect([A],fetch=get,root=self.root)["candidates"]
        self.assertCountEqual([r["status"] for r in rows],["collected","pending","seen","demo_only"])
        item = next(r for r in rows if r["status"]=="demo_only")
        self.assertFalse(item["play_url"])
        self.assertIn("https://elsewhere.example/",item["follow_up"])
        self.assertEqual(before,{f:f.read_bytes() for f in data.iterdir()})

    def test_no_posts_and_no_play_claim(self):
        desc = "00:00 Intro\n12:40 Test 9: Rainy night race (playable)\nhttps://drive.google.com/file/d/123"
        [item] = collect([A],root=self.root,fetch=lambda _:watch(desc))["candidates"]
        self.assertEqual(item["status"],"demo_only")
        self.assertEqual(item["sources"][0]["seconds"],760)
        self.assertFalse(item["play_url"])

    def test_offline_fixture_shared_chapter(self):
        folder = self.root/"sources"
        posts = [f"https://x.com/p/status/{100+i}" for i in range(3)]
        save_json(folder/"index.json",dict(title="test", channel="channel",videoId=A, posts=posts,
                                         chapters=[["00:00","first"],["00:09","second"]]))
        for i,url in enumerate(posts,1):
            save_json(folder/f"{i:02}.json",dict(id=str(99+i),text="demo",url=url))
        rows = collect(root=self.root,config={"chapter_positions":{A:[1,1,2]}},
                       replay=folder,fetch=lambda _: self.fail("network"))["candidates"]
        self.assertEqual([r["title"] for r in rows],["first","first","second"])

    def test_replay_reference_if_present(self):
        path = PROJECT_ROOT/"video_studio/output/grok5_showcase/sources"
        if not (path/"20.json").is_file():
            self.skipTest("Local Grok 5 snapshots unavailable")
        report = collect(replay=path,fetch=lambda _: self.fail("network"))
        self.assertEqual(len(report["candidates"]),20)
        first,second = report["candidates"][7:9]
        self.assertEqual(first["sources"][0]["timestamp"],second["sources"][0]["timestamp"])
        self.assertEqual(report["candidates"][12]["author"],"@xQc")
        self.assertEqual(report["candidates"][12]["play_url"],"https://chomp-kart.apps.grok.bot/")
        self.assertEqual(report["errors"],[])
