import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from scripts.capture_gifs import compress_frames_to_gif, compress_frames_to_mp4, ensure_game_preview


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


if __name__ == "__main__":
    unittest.main()
