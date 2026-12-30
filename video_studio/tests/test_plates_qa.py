"""Automated QA checks on rendered 1920x1080 RGBA plates and transparent cutouts."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

CACHE_DIR = Path(__file__).resolve().parents[1] / "cache" / "ep01"
PLATES_DIR = CACHE_DIR / "plates"


class PlatesQATests(unittest.TestCase):
    def test_all_plates_dimensions_and_cutout_transparency(self) -> None:
        layouts_path = PLATES_DIR / "plate_layouts.json"
        self.assertTrue(layouts_path.exists(), "plate_layouts.json missing")
        layouts = json.loads(layouts_path.read_text(encoding="utf-8"))

        for sid, info in layouts.items():
            if sid == "cover_16x9":
                cov = Image.open(info)
                self.assertEqual(cov.size, (1920, 1080))
                continue

            for beat, pstr in info["beats"].items():
                p = Path(pstr)
                self.assertTrue(p.exists(), f"Missing plate {p}")
                img = Image.open(p).convert("RGBA")
                self.assertEqual(img.size, (1920, 1080), f"Bad size on {p.name}")
                arr = np.asarray(img)
                alpha = arr[:, :, 3]

                # Ensure plate is not blank
                self.assertGreater(float((alpha > 10).mean()), 0.10, f"Plate mostly blank: {p.name}")

                # Ensure transparent video cutout is genuinely transparent in its center
                rect = info.get("pip_rect") or info.get("split_rect")
                if rect:
                    cx = rect["x"] + rect["w"] // 2
                    cy = rect["y"] + rect["h"] // 2
                    center_patch = alpha[cy - 40 : cy + 40, cx - 40 : cx + 40]
                    self.assertLess(
                        float(center_patch.mean()),
                        5.0,
                        f"Video cutout not transparent in {p.name} (mean alpha={center_patch.mean():.1f})",
                    )


if __name__ == "__main__":
    unittest.main()
