import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from scripts.capture_gifs import (
    build_slideshow_mp4,
    compress_frames_to_gif,
    compress_frames_to_mp4,
    ensure_game_preview,
    extract_github_readme_media,
    extract_patch_gg_media,
    extract_spawn_media,
    has_frame_motion,
    is_bad_capture_page,
    is_blank_or_uniform_image,
)


class TestCaptureGifs(unittest.TestCase):
    def test_compress_gif_enforces_80kb_budget(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            frames = []
            for i in range(12):
                img = Image.new("RGB", (640, 360), (20 + i * 10, 40, 90))
                d = ImageDraw.Draw(img)
                d.rectangle([i * 40, 60, i * 40 + 180, 260], fill=(255, 180 - i * 10, 60))
                p = td_path / f"f_{i:02d}.png"
                img.save(p)
                frames.append(p)
            out = td_path / "out.gif"
            compress_frames_to_gif(frames, out, max_bytes=81920)
            self.assertTrue(out.exists())
            self.assertLessEqual(out.stat().st_size, 81920)
            self.assertGreater(out.stat().st_size, 500)

    def test_compress_gif_enforces_80kb_even_on_high_noise_frames(self):
        import random
        rng = random.Random(42)
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            frames = []
            for i in range(10):
                raw = bytes(rng.getrandbits(8) for _ in range(480 * 270 * 3))
                img = Image.frombytes("RGB", (480, 270), raw)
                p = td_path / f"noise_{i:02d}.png"
                img.save(p)
                frames.append(p)
            out = td_path / "noisy.gif"
            compress_frames_to_gif(frames, out, max_bytes=81920)
            self.assertTrue(out.exists())
            self.assertLessEqual(out.stat().st_size, 81920)

    def test_ensure_game_preview_fallback_never_crashes(self):
        with tempfile.TemporaryDirectory() as td:
            res = ensure_game_preview(
                {"id": "broken-game", "play_url": "http://127.0.0.1:1/unreachable"},
                Path(td),
            )
            self.assertEqual(res, "assets/no-preview.svg")

    def test_compress_frames_to_mp4_creates_hd_video_and_webp_poster(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            frames = []
            for i in range(12):
                img = Image.new("RGB", (640, 360), (20 + i * 12, 50, 110))
                d = ImageDraw.Draw(img)
                d.rectangle([i * 35, 60, i * 35 + 180, 260], fill=(80, 220, 160))
                p = td_path / f"hd_{i:02d}.png"
                img.save(p)
                frames.append(p)
            mp4_out = td_path / "out.mp4"
            poster_out = td_path / "out.webp"
            ok = compress_frames_to_mp4(frames, mp4_out, poster_out, max_bytes=360000)
            self.assertTrue(ok)
            self.assertTrue(mp4_out.exists() and mp4_out.stat().st_size > 2000)
            self.assertTrue(poster_out.exists() and poster_out.stat().st_size > 500)

    def test_bad_capture_page_blocks_cloudflare_and_login_walls(self):
        self.assertTrue(is_bad_capture_page("Just a moment...", "Performing security verification Ray ID Cloudflare"))
        self.assertTrue(is_bad_capture_page("Claude", "Sign in to Claude to view this artifact"))
        self.assertFalse(is_bad_capture_page("OpenFront RTS", "Play multiplayer real-time strategy in browser"))

    def test_blank_or_uniform_image_detects_white_and_black_screens(self):
        with tempfile.TemporaryDirectory() as td:
            p_white = Path(td) / "white.png"
            p_black = Path(td) / "black.png"
            p_light_ui = Path(td) / "light_ui.png"
            p_game = Path(td) / "game.png"
            Image.new("RGB", (320, 180), (255, 255, 255)).save(p_white)
            Image.new("RGB", (320, 180), (0, 0, 0)).save(p_black)
            # Light-mode puzzle game (88% white background + colored puzzle pieces) must NOT be rejected
            im_light = Image.new("RGB", (320, 180), (252, 252, 252))
            ImageDraw.Draw(im_light).rectangle([100, 50, 220, 130], fill=(70, 130, 230))
            im_light.save(p_light_ui)
            im = Image.new("RGB", (320, 180), (30, 80, 140))
            ImageDraw.Draw(im).rectangle([40, 30, 260, 150], fill=(240, 140, 40))
            im.save(p_game)
            self.assertTrue(is_blank_or_uniform_image(p_white))
            self.assertTrue(is_blank_or_uniform_image(p_black))
            self.assertFalse(is_blank_or_uniform_image(p_light_ui))
            self.assertFalse(is_blank_or_uniform_image(p_game))

    def test_extract_github_readme_media_resolves_relative_and_skips_badges(self):
        md = """
        ![License](https://img.shields.io/badge/license-MIT-blue.svg)
        ![Demo](docs/gameplay.gif)
        <img src="./screenshots/battle.png" />
        https://github.com/user-attachments/assets/abc12345-def6-7890-abcd-ef1234567890
        """
        media = extract_github_readme_media("https://github.com/alice/mygame", fetcher=lambda u: md)
        self.assertEqual(media["gifs"], ["https://raw.githubusercontent.com/alice/mygame/main/docs/gameplay.gif"])
        self.assertEqual(media["images"], ["https://raw.githubusercontent.com/alice/mygame/main/screenshots/battle.png"])
        self.assertEqual(len(media["videos"]), 1)
        self.assertEqual(media["og_image"], "https://opengraph.githubassets.com/1/alice/mygame")

    def test_build_slideshow_mp4_from_official_screenshots(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            shots = []
            for idx, col in enumerate([(30, 110, 190), (190, 90, 40), (40, 160, 100)]):
                im = Image.new("RGB", (640, 360), col)
                ImageDraw.Draw(im).ellipse([120 + idx * 40, 80, 360 + idx * 40, 280], fill=(240, 230, 120))
                p = td_path / f"shot_{idx}.png"
                im.save(p)
                shots.append(p)
            mp4 = td_path / "slide.mp4"
            poster = td_path / "slide.webp"
            ok = build_slideshow_mp4(shots, mp4, poster)
            self.assertTrue(ok)
            self.assertTrue(mp4.exists() and mp4.stat().st_size > 2000)
            self.assertTrue(poster.exists() and poster.stat().st_size > 500)

    def test_bad_capture_page_blocks_spawn_and_webgl_modals(self):
        self.assertTrue(
            is_bad_capture_page("Spawn", "Play this game in the Spawn app. Chrome is drawing without a graphics chip.")
        )
        self.assertTrue(
            is_bad_capture_page("Spawn", "This game needs a reload. This browser was opened by an automated tool.")
        )
        self.assertTrue(is_bad_capture_page("Game", "WebGL is not supported on this device"))

    def test_extract_spawn_media_prioritizes_desktop_mp4_trailer(self):
        sample_html = """
        <script>
        var a = "https://spawnfile.io/dev/moment-films/abc-phone.mp4";
        var b = "https://spawnfile.io/dev/magic-assets/v5/values/7b840321.mp4";
        var c = "https://spawnfile.io/dev/character-assets/1797-box-art-xyz-x1536.webp";
        var d = "https://spawnfile.io/dev/spawn-clips/v1/123/trailer/chosen-thumb.webp";
        </script>
        """
        media = extract_spawn_media("https://www.spawn.co/@spawn/earth-modded", fetcher=lambda u: sample_html)
        self.assertEqual(media["videos"][0], "https://spawnfile.io/dev/magic-assets/v5/values/7b840321.mp4")
        self.assertIn("https://spawnfile.io/dev/moment-films/abc-phone.mp4", media["videos"])
        self.assertGreaterEqual(len(media["images"]), 2)

    def test_has_frame_motion_distinguishes_static_and_animated_frames(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            static_frames = []
            moving_frames = []
            for i in range(4):
                im_s = Image.new("RGB", (160, 90), (20, 30, 40))
                ImageDraw.Draw(im_s).rectangle([40, 20, 120, 70], fill=(200, 180, 60))
                ps = td_path / f"s_{i}.png"
                im_s.save(ps)
                static_frames.append(ps)

                im_m = Image.new("RGB", (160, 90), (20, 30, 40))
                ImageDraw.Draw(im_m).rectangle([10 + i * 28, 20, 50 + i * 28, 70], fill=(200, 180, 60))
                pm = td_path / f"m_{i}.png"
                im_m.save(pm)
                moving_frames.append(pm)

            self.assertFalse(has_frame_motion(static_frames))
            self.assertTrue(has_frame_motion(moving_frames))

    def test_extract_patch_gg_media_prioritizes_hd_mp4_trailer(self):
        sample_html = """
        <meta property="og:image" content="https://patch.gg/api/cards/game/u/g"/>
        <script>
        var a = "https://cdn.patch.gg/media/levels/aa/bb/h1/640.mp4";
        var b = "https://cdn.patch.gg/media/levels/aa/bb/h1/960.mp4";
        var c = "https://cdn.patch.gg/media/levels/aa/bb/h1/1280.mp4";
        var img = "https://cdn.patch.gg/media/levels/aa/bb/h2/800.webp";
        </script>
        """
        media = extract_patch_gg_media("https://patch.gg/games/u/g", fetcher=lambda u: sample_html)
        self.assertEqual(media["videos"][0], "https://cdn.patch.gg/media/levels/aa/bb/h1/960.mp4")
        self.assertIn("https://cdn.patch.gg/media/levels/aa/bb/h1/1280.mp4", media["videos"])
        self.assertIn("https://cdn.patch.gg/media/levels/aa/bb/h2/800.webp", media["images"])


if __name__ == "__main__":
    unittest.main()
