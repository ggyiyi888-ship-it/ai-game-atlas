import re
import unittest
from scripts.guide_diagrams import (
    FLAGSHIP_DIAGRAM_IDS,
    render_step_diagram_svg,
)


class TestGuideDiagrams(unittest.TestCase):
    def test_all_four_flagships_have_five_bilingual_step_svgs_with_zero_en_cjk(self):
        expected_ids = {
            "worm-rider",
            "a-one-shot-browser-game-with-no-libraries",
            "tailfin-an-open-source-flight-sim-for-the-browse",
            "openfrontio",
        }
        self.assertTrue(expected_ids.issubset(FLAGSHIP_DIAGRAM_IDS))

        for gid in expected_ids:
            for step_idx in range(1, 6):
                svg_zh, cap_zh = render_step_diagram_svg(
                    gid, step_idx, raw_genre="动作/平台", is_3d=True, is_en=False
                )
                svg_en, cap_en = render_step_diagram_svg(
                    gid, step_idx, raw_genre="动作/平台", is_3d=True, is_en=True
                )
                self.assertIn("<svg", svg_zh)
                self.assertIn("</svg>", svg_zh)
                self.assertTrue(len(cap_zh) >= 8, f"Empty ZH caption for {gid} step {step_idx}")
                self.assertIn("<svg", svg_en)
                self.assertIn("</svg>", svg_en)
                self.assertTrue(len(cap_en) >= 10, f"Empty EN caption for {gid} step {step_idx}")
                self.assertIsNone(
                    re.search(r"[\u4e00-\u9fff]", svg_en + " " + cap_en),
                    f"Chinese text leaked into EN SVG for {gid} step {step_idx}",
                )

    def test_generic_guides_render_tailored_svgs_for_every_genre_and_step(self):
        genres = ("射击 FPS", "RPG/冒险", "动作/平台", "竞速/物理", "策略/模拟", "益智/解谜", "沙盒/3D 探索", "其他")
        for gr in genres:
            for step_idx in range(1, 6):
                svg_zh, cap_zh = render_step_diagram_svg("custom-oss-game", step_idx, raw_genre=gr, is_3d=(gr != "益智/解谜"), is_en=False)
                svg_en, cap_en = render_step_diagram_svg("custom-oss-game", step_idx, raw_genre=gr, is_3d=(gr != "益智/解谜"), is_en=True)
                self.assertIn("<svg", svg_zh)
                self.assertIn("<svg", svg_en)
                self.assertTrue(cap_zh)
                self.assertTrue(cap_en)
                self.assertIsNone(re.search(r"[\u4e00-\u9fff]", svg_en + " " + cap_en))


if __name__ == "__main__":
    unittest.main()
