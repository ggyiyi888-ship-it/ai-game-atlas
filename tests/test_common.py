import unittest
from scripts.common import (
    normalize_url,
    extract_github_repo,
    extract_tweet_id,
    slugify_id,
    is_duplicate,
    mark_seen,
)


class TestCommon(unittest.TestCase):
    def test_normalize_url_and_dedupe_variants(self):
        u1 = normalize_url("https://Game.Vercel.App/play/?utm_source=x&s=20&ref=gh#top")
        u2 = normalize_url("https://game.vercel.app/play/")
        self.assertEqual(u1, "https://game.vercel.app/play")
        self.assertEqual(u1, u2)
        self.assertEqual(normalize_url("not-a-url"), "")

    def test_extract_github_repo_normalizes_subpaths(self):
        self.assertEqual(
            extract_github_repo("https://github.com/User/My-Game/tree/main/src?tab=readme"),
            "https://github.com/user/my-game",
        )
        self.assertIsNone(extract_github_repo("https://github.com/topics/ai-games"))

    def test_extract_tweet_id(self):
        self.assertEqual(extract_tweet_id("https://x.com/alice/status/2120284261089673376?s=20"), "2120284261089673376")
        self.assertEqual(extract_tweet_id("https://twitter.com/alice/status/123456"), "123456")
        self.assertIsNone(extract_tweet_id("https://example.com/status/123456"))

    def test_slugify_id_handles_unicode_and_collisions(self):
        s1 = slugify_id("Starry Nightrider — 3D!")
        self.assertEqual(s1, "starry-nightrider-3d")
        s2 = slugify_id("Starry Nightrider — 3D!", existing_ids={"starry-nightrider-3d"})
        self.assertEqual(s2, "starry-nightrider-3d-2")
        self.assertTrue(len(slugify_id("星夜骑行")) >= 4)

    def test_triple_key_dedupe(self):
        seen = {"urls": {}, "repos": {}, "tweets": {}}
        games = [
            {
                "play_url": "https://a.vercel.app/",
                "repo_url": "https://github.com/u/r",
                "post_url": "https://x.com/a/status/123456",
            }
        ]
        self.assertTrue(is_duplicate({"play_url": "https://A.vercel.app?utm_medium=x"}, games, seen))
        self.assertTrue(
            is_duplicate(
                {"play_url": "https://other.io", "repo_url": "https://github.com/u/r/blob/main/index.html"},
                games,
                seen,
            )
        )
        self.assertTrue(
            is_duplicate(
                {"play_url": "https://other.io", "post_url": "https://twitter.com/a/status/123456?s=20"},
                games,
                seen,
            )
        )
        self.assertFalse(is_duplicate({"play_url": "https://brandnew.vercel.app"}, games, seen))
        mark_seen({"play_url": "https://brandnew.vercel.app"}, seen, "rejected")
        self.assertTrue(is_duplicate({"play_url": "https://brandnew.vercel.app/"}, games, seen))


if __name__ == "__main__":
    unittest.main()
