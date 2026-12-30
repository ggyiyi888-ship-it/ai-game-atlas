"""Playwright-based 1920x1080 RGBA plate & cover renderer for video_studio.

Renders broadcast-grade transparent PNG overlays, multi-beat syntax-highlighted
code cards, custom SVG architecture diagrams, and a 16:9 YouTube/Bilibili cover.
All video viewports use exact pixel coordinates exported in plate_layouts.json
so FFmpeg can composite live 60fps/30fps gameplay underneath with zero misalignment.
"""
from __future__ import annotations

import base64
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

SVF_FONT_DIR = Path.home() / ".svf" / "templates" / "assets" / "fonts"

# Standard PiP box (top-right inside dark editorial plates)
PIP_RECT = {"x": 1316, "y": 112, "w": 544, "h": 306}
# Large gameplay split box (left 63% for gameplay_spec scenes)
SPLIT_LEFT_RECT = {"x": 56, "y": 124, "w": 1190, "h": 740}

_CODE_KW = (
    "const|let|var|void|float|int|vec2|vec3|vec4|ivec2|new|return|for|if|else|"
    "function|class|export|import|from|this|true|false"
)
_CODE_FN = (
    "texelFetch|normalize|cross|mix|clamp|floor|sin|cos|max|min|"
    "DataTexture|MeshDepthMaterial|Scene|Float32Array|onBeforeCompile|bendable|loop|set|update|halton|push"
)
_TOKEN_HL = re.compile(
    rf"(?P<comment>//.*$)|"
    rf"(?P<string>'[^']*'|\"[^\"]*\")|"
    rf"(?P<kw>\b(?:{_CODE_KW})\b)|"
    rf"(?P<fn>\b(?:{_CODE_FN})\b)|"
    rf"(?P<num>\b\d+(?:\.\d+)?\b)"
)


def highlight_code_line(line: str) -> str:
    """Apply clean VS Code / Tokyo-Night syntax highlighting to a single code line."""
    out: list[str] = []
    pos = 0
    for m in _TOKEN_HL.finditer(line):
        if m.start() > pos:
            out.append(html.escape(line[pos : m.start()]))
        kind = m.lastgroup
        txt = html.escape(m.group(0))
        if kind == "comment":
            out.append(f'<span class="tok-cm">{txt}</span>')
        elif kind == "string":
            out.append(f'<span class="tok-str">{txt}</span>')
        elif kind == "kw":
            out.append(f'<span class="tok-kw">{txt}</span>')
        elif kind == "fn":
            out.append(f'<span class="tok-fn">{txt}</span>')
        elif kind == "num":
            out.append(f'<span class="tok-num">{txt}</span>')
        pos = m.end()
    if pos < len(line):
        out.append(html.escape(line[pos:]))
    return "".join(out) or "&nbsp;"


def img_data_uri(path: Path) -> str:
    mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _font_css() -> str:
    rules = []
    mapping = [
        ("Noto Sans SC", SVF_FONT_DIR / "noto-sans-sc-cjk-700.woff2"),
        ("JetBrains Mono", SVF_FONT_DIR / "jetbrains-mono-latin-700.woff2"),
        ("Space Grotesk", SVF_FONT_DIR / "space-grotesk-latin-700.woff2"),
    ]
    for family, fpath in mapping:
        if fpath.exists():
            uri = fpath.as_uri()
            rules.append(
                f"@font-face {{ font-family: '{family}'; src: url('{uri}') format('woff2'); font-weight: 400 800; }}"
            )
    return "\n".join(rules)


def base_html(body: str, extra_css: str = "", transparent: bool = True) -> str:
    bg = "transparent" if transparent else "#070B14"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
{_font_css()}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 1920px; height: 1080px; overflow: hidden;
  background: {bg};
  font-family: 'Noto Sans SC', 'Microsoft YaHei', sans-serif;
  color: #F8FAFC;
  -webkit-font-smoothing: antialiased;
}}
.mono {{ font-family: 'JetBrains Mono', 'Consolas', monospace; }}
.grotesk {{ font-family: 'Space Grotesk', 'Noto Sans SC', sans-serif; }}

/* Shared top bar & glass tokens */
.topbar {{
  position: absolute; top: 32px; left: 56px; right: 56px; height: 56px;
  display: flex; align-items: center; justify-content: space-between;
}}
.pill {{
  display: inline-flex; align-items: center; gap: 10px;
  padding: 10px 20px; border-radius: 999px;
  background: rgba(15, 23, 42, 0.82);
  border: 1px solid rgba(148, 163, 184, 0.28);
  font-size: 20px; font-weight: 700; letter-spacing: 0.4px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
}}
.dot {{ width: 10px; height: 10px; border-radius: 50%; background: #38BDF8; box-shadow: 0 0 14px #38BDF8; }}
.dot-amber {{ background: #F59E0B; box-shadow: 0 0 14px #F59E0B; }}
.dot-emerald {{ background: #10B981; box-shadow: 0 0 14px #10B981; }}

.glass {{
  background: linear-gradient(160deg, rgba(15, 23, 42, 0.90), rgba(9, 13, 24, 0.94));
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-radius: 24px;
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.55);
}}

/* Syntax colors */
.tok-cm {{ color: #64748B; font-style: italic; }}
.tok-str {{ color: #86EFAC; }}
.tok-kw {{ color: #C084FC; }}
.tok-fn {{ color: #38BDF8; }}
.tok-num {{ color: #FBBF24; }}

/* Cutout frame glow */
.viewport-frame {{
  position: absolute;
  border-radius: 22px;
  border: 2px solid rgba(148, 163, 184, 0.35);
  box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.20), 0 24px 60px rgba(0, 0, 0, 0.65);
  pointer-events: none;
}}
.pip-label {{
  position: absolute; top: 12px; left: 14px;
  padding: 5px 12px; border-radius: 999px;
  background: rgba(7, 11, 20, 0.78);
  border: 1px solid rgba(248, 250, 252, 0.18);
  font-size: 14px; font-weight: 700; color: #E2E8F0;
  display: inline-flex; align-items: center; gap: 7px;
}}
.live-dot {{ width: 8px; height: 8px; border-radius: 50%; background: #EF4444; box-shadow: 0 0 10px #EF4444; }}
{extra_css}
</style>
</head>
<body>
{body}
</body>
</html>"""


def _bg_canvas_with_hole(hole: dict[str, int] | None, accent: str = "#38BDF8") -> str:
    """Create a 1920x1080 dark editorial studio backdrop with an optional transparent cutout."""
    if not hole:
        return f"""
        <svg width="1920" height="1080" style="position:absolute;inset:0;z-index:0">
          <defs>
            <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#070B14"/>
              <stop offset="55%" stop-color="#0B1324"/>
              <stop offset="100%" stop-color="#070A12"/>
            </linearGradient>
            <radialGradient id="g1" cx="18%" cy="15%" r="48%">
              <stop offset="0%" stop-color="{accent}" stop-opacity="0.18"/>
              <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
            </radialGradient>
            <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">
              <path d="M 48 0 L 0 0 0 48" fill="none" stroke="rgba(148,163,184,0.06)" stroke-width="1"/>
            </pattern>
          </defs>
          <rect width="1920" height="1080" fill="url(#bg)"/>
          <rect width="1920" height="1080" fill="url(#grid)"/>
          <rect width="1920" height="1080" fill="url(#g1)"/>
        </svg>"""
    x, y, w, h = hole["x"], hole["y"], hole["w"], hole["h"]
    return f"""
    <svg width="1920" height="1080" style="position:absolute;inset:0;z-index:0">
      <defs>
        <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#070B14"/>
          <stop offset="55%" stop-color="#0B1324"/>
          <stop offset="100%" stop-color="#070A12"/>
        </linearGradient>
        <radialGradient id="g1" cx="18%" cy="15%" r="48%">
          <stop offset="0%" stop-color="{accent}" stop-opacity="0.18"/>
          <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
        </radialGradient>
        <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">
          <path d="M 48 0 L 0 0 0 48" fill="none" stroke="rgba(148,163,184,0.06)" stroke-width="1"/>
        </pattern>
        <mask id="cutout">
          <rect width="1920" height="1080" fill="white"/>
          <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" ry="20" fill="black"/>
        </mask>
      </defs>
      <g mask="url(#cutout)">
        <rect width="1920" height="1080" fill="url(#bg)"/>
        <rect width="1920" height="1080" fill="url(#grid)"/>
        <rect width="1920" height="1080" fill="url(#g1)"/>
      </g>
    </svg>"""


def render_triptych_overlay(scene: dict[str, Any], beat: int) -> str:
    """Transparent overlay over 3 live vertical 640x1080 gameplay strips."""
    clips = scene["clips"]
    cards = []
    accents = ["#F59E0B", "#10B981", "#38BDF8"]
    for i, c in enumerate(clips):
        active = (beat == i + 1)
        dim = (beat in (1, 2, 3) and not active)
        left = i * 640
        border_c = accents[i] if active else "rgba(248,250,252,0.18)"
        bg_dim = "rgba(5, 8, 16, 0.56)" if dim else "rgba(5, 8, 16, 0.08)"
        scale = "transform: translateY(-6px);" if active else ""
        cards.append(f"""
        <div style="position:absolute;left:{left}px;top:0;width:640px;height:1080px;background:{bg_dim};border-right:2px solid rgba(15,23,42,0.9);">
          <div style="position:absolute;left:28px;right:28px;bottom:164px;padding:18px 22px;border-radius:18px;
                      background:rgba(7,11,20,0.84);border:2px solid {border_c};box-shadow:0 14px 40px rgba(0,0,0,0.55);{scale}">
            <div class="grotesk" style="font-size:15px;font-weight:700;color:{accents[i]};letter-spacing:1.2px;">CASE 0{i+1}</div>
            <div style="font-size:30px;font-weight:800;margin-top:4px;">{html.escape(c['label'])}</div>
            <div style="font-size:19px;color:#CBD5E1;margin-top:6px;">{html.escape(c['tag'])}</div>
          </div>
        </div>""")

    body = f"""
    {''.join(cards)}
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(7,11,20,0.82) 0%, rgba(7,11,20,0.12) 24%, rgba(7,11,20,0.0) 65%, rgba(7,11,20,0.86) 100%);pointer-events:none;"></div>
    <div style="position:absolute;top:40px;left:0;right:0;text-align:center;">
      <div class="pill" style="margin-bottom:14px;">
        <span class="dot"></span>
        <span>AI GAME ATLAS · 开源源码深度拆解 EP.01</span>
      </div>
      <div style="font-size:50px;font-weight:800;text-shadow:0 6px 28px rgba(0,0,0,0.75);letter-spacing:0.5px;">
        {html.escape(scene['headline'])}
      </div>
      <div style="font-size:26px;color:#FBBF24;font-weight:700;margin-top:8px;text-shadow:0 4px 18px rgba(0,0,0,0.85);">
        {html.escape(scene['subheadline'])}
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_repo_overview(scene: dict[str, Any], beat: int) -> str:
    repos = [
        ("01", "amirmushichge/worm-rider", "src/wormrig.js", "16 JS · GPU 脊柱折弯 + 68行纯代码音效", "#F59E0B", "MIT"),
        ("02", "vinilana/browser-game-engine", "RenderPipeline.js", "87 模块 · 浏览器 11 级延迟 HDR 引擎", "#10B981", "Open Source"),
        ("03", "felixpy/tailfin", "AGENTS.md + clouds/", "WebGPU 实景地球 · 防机翼鬼影 + 7行审查铁律", "#38BDF8", "Open Source"),
    ]
    cards = []
    for num, repo, key_file, desc, color, lic in repos:
        glow = f"0 0 36px {color}44" if beat == 1 else "0 20px 50px rgba(0,0,0,0.5)"
        border = color if beat == 1 else "rgba(148,163,184,0.25)"
        cards.append(f"""
        <div class="glass" style="flex:1;padding:34px 30px;border-color:{border};box-shadow:{glow};display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span class="grotesk" style="font-size:20px;font-weight:800;color:{color};">LEVEL {num}</span>
              <span class="mono" style="font-size:14px;padding:4px 12px;border-radius:999px;background:rgba(255,255,255,0.08);color:#CBD5E1;">{lic}</span>
            </div>
            <div class="mono" style="font-size:24px;font-weight:700;margin-top:18px;color:#F8FAFC;">{repo}</div>
            <div style="font-size:22px;color:#CBD5E1;margin-top:14px;line-height:1.5;">{desc}</div>
          </div>
          <div style="margin-top:28px;padding:16px 18px;border-radius:14px;background:rgba(2,6,23,0.85);border:1px solid {color}66;">
            <div style="font-size:14px;color:#94A3B8;margin-bottom:6px;">核心拆解入口</div>
            <div class="mono" style="font-size:21px;color:{color};font-weight:700;">&gt; {key_file}</div>
          </div>
        </div>""")

    body = f"""
    <div style="position:absolute;inset:0;background:rgba(6,10,20,0.82);backdrop-filter:blur(6px);"></div>
    <div style="position:absolute;top:76px;left:72px;right:72px;text-align:center;">
      <div class="pill"><span class="dot"></span><span>拒绝浅层盘点 · 直接看真实 GitHub 源码</span></div>
      <div style="font-size:54px;font-weight:800;margin-top:24px;">三套拉开差距的硬核工程打法</div>
      <div style="font-size:24px;color:#94A3B8;margin-top:10px;">从 16 个零构建脚本 → 自研 WebGL2 延迟引擎 → WebGPU 实景地球</div>
    </div>
    <div style="position:absolute;top:310px;left:72px;right:72px;height:470px;display:flex;gap:32px;">
      {''.join(cards)}
    </div>"""
    return base_html(body, transparent=True)


def render_gameplay_spec(scene: dict[str, Any], beat: int) -> str:
    accent = "#F59E0B" if "01" in scene["badge"] else ("#10B981" if "02" in scene["badge"] else "#38BDF8")
    hole = SPLIT_LEFT_RECT
    metric_cards = []
    for idx, m in enumerate(scene["metrics"]):
        hi = (beat >= 1)
        bcol = f"{accent}99" if hi else "rgba(148,163,184,0.2)"
        metric_cards.append(f"""
        <div style="padding:18px 22px;border-radius:18px;background:rgba(15,23,42,0.85);border:1.5px solid {bcol};">
          <div class="grotesk" style="font-size:40px;font-weight:800;color:{accent};line-height:1.1;">{html.escape(m['value'])}</div>
          <div style="font-size:19px;color:#CBD5E1;margin-top:6px;">{html.escape(m['label'])}</div>
        </div>""")

    body = f"""
    {_bg_canvas_with_hole(hole, accent=accent)}
    <div class="topbar" style="z-index:2;">
      <div class="pill"><span class="dot" style="background:{accent};box-shadow:0 0 14px {accent};"></span><span>{html.escape(scene['badge'])}</span></div>
      <div class="pill mono" style="font-size:18px;color:#CBD5E1;">github.com/{html.escape(scene['repo'])}</div>
    </div>
    <div class="viewport-frame" style="left:{hole['x']}px;top:{hole['y']}px;width:{hole['w']}px;height:{hole['h']}px;border-color:{accent}88;">
      <div class="pip-label"><span class="live-dot"></span><span>原生实机画面 · {html.escape(scene['credit'])}</span></div>
    </div>
    <div class="glass" style="position:absolute;left:1278px;top:124px;width:586px;height:740px;padding:34px 32px;z-index:2;display:flex;flex-direction:column;justify-content:space-between;">
      <div>
        <div style="font-size:17px;color:{accent};font-weight:700;letter-spacing:1px;">REPOSITORY X-RAY</div>
        <div style="font-size:38px;font-weight:800;margin-top:8px;line-height:1.2;">{html.escape(scene['project_name'])}</div>
        <div class="mono" style="font-size:17px;color:#94A3B8;margin-top:8px;">{html.escape(scene['credit'])}</div>
        <div style="display:grid;grid-template-columns:1fr;gap:16px;margin-top:28px;">
          {''.join(metric_cards)}
        </div>
      </div>
      <div style="padding:14px 18px;border-radius:14px;background:rgba(2,6,23,0.75);border-left:4px solid {accent};font-size:18px;color:#E2E8F0;">
        开源地址已收录至简介与 AI Game Atlas
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_asset_lab(scene: dict[str, Any], beat: int, cache_dir: Path) -> str:
    accent = "#F59E0B"
    steps = [
        ("01", "look-frame-01.html", "先定死一张静态光照基准帧", "锁定沙漠色温、雾效与光比，不急着写交互"),
        ("02", "lab.html?a=truck|rock|worm", "搭建隔离资产实验室", "卡车 / 岩石 / 沙虫单独丢进真实场景光打磨"),
        ("03", "world.js → game.js", "达标后再拼主世界与循环", "光照与主体质感锁死，AI 不会越改越糊"),
        ("04", "src/capture.js", "内置 60fps 锁帧录屏工具", "离线渲染音画并导出帧序列，零掉帧出片"),
    ]
    step_html = []
    for i, (num, fn, title, desc) in enumerate(steps):
        active = (beat == 0 and i < 2) or (beat >= 1)
        bcol = "#F59E0B" if (beat == 1 and i in (1, 2)) or (beat == 0 and i == 0) else "rgba(148,163,184,0.22)"
        op = "1" if active else "0.55"
        step_html.append(f"""
        <div class="glass" style="padding:20px 24px;border-color:{bcol};opacity:{op};display:flex;align-items:center;gap:20px;">
          <div class="grotesk" style="width:54px;height:54px;border-radius:16px;background:rgba(245,158,11,0.16);border:1.5px solid #F59E0B;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;color:#FBBF24;flex-shrink:0;">{num}</div>
          <div>
            <div style="display:flex;align-items:baseline;gap:14px;">
              <span style="font-size:25px;font-weight:800;">{title}</span>
              <span class="mono" style="font-size:17px;color:#FBBF24;">{fn}</span>
            </div>
            <div style="font-size:18px;color:#CBD5E1;margin-top:5px;">{desc}</div>
          </div>
        </div>""")

    shots_html = []
    shot_labels = ["01-breach.jpg · 破沙基准", "07-fangs.jpg · 沙虫口器实验室", "03-chase.jpg · 主世界追逐"]
    for sname, slabel in zip(scene.get("shots", []), shot_labels):
        sp = cache_dir / sname
        if sp.exists():
            uri = img_data_uri(sp)
            shots_html.append(f"""
            <div style="position:relative;border-radius:16px;overflow:hidden;border:1.5px solid rgba(245,158,11,0.45);height:132px;">
              <img src="{uri}" style="width:100%;height:100%;object-fit:cover;"/>
              <div style="position:absolute;left:10px;bottom:8px;padding:3px 10px;border-radius:8px;background:rgba(7,11,20,0.82);font-size:14px;color:#FDE68A;">{slabel}</div>
            </div>""")

    body = f"""
    {_bg_canvas_with_hole(PIP_RECT, accent=accent)}
    <div class="topbar" style="z-index:2;">
      <div class="pill"><span class="dot dot-amber"></span><span>AI 协作工作流拆解 · ASSET LAB FIRST</span></div>
      <div class="pill mono" style="font-size:18px;color:#CBD5E1;">{html.escape(scene['credit'])}</div>
    </div>
    <div style="position:absolute;left:56px;top:112px;width:1216px;z-index:2;">
      <div style="font-size:40px;font-weight:800;margin-bottom:8px;">为什么别人一写大世界就糊，他单次会话不翻车？</div>
      <div style="font-size:21px;color:#94A3B8;margin-bottom:22px;">把「光照定调 → 单资产打磨 → 主循环拼装」拆成独立 HTML 入口</div>
      <div style="display:flex;flex-direction:column;gap:16px;">
        {''.join(step_html)}
      </div>
    </div>
    <div class="viewport-frame" style="left:{PIP_RECT['x']}px;top:{PIP_RECT['y']}px;width:{PIP_RECT['w']}px;height:{PIP_RECT['h']}px;border-color:#F59E0B88;">
      <div class="pip-label"><span class="live-dot"></span><span>Worm Rider 实机</span></div>
    </div>
    <div style="position:absolute;left:1316px;top:444px;width:544px;display:flex;flex-direction:column;gap:14px;z-index:2;">
      <div style="font-size:17px;font-weight:700;color:#FBBF24;letter-spacing:0.6px;">原仓库 shots/ 资产与场景实拍</div>
      {''.join(shots_html)}
    </div>"""
    return base_html(body, transparent=True)


def render_code_deep_dive(scene: dict[str, Any], beat: int) -> str:
    accent = "#F59E0B"
    beats_cfg = scene["beats_config"]
    cur = beats_cfg[min(beat, len(beats_cfg) - 1)]
    hi_lines = set(cur["highlight"])

    code_rows = []
    for idx, raw in enumerate(scene["code_lines"], start=1):
        is_hi = idx in hi_lines
        cls = "code-line hi" if is_hi else "code-line dim"
        code_rows.append(
            f'<div class="{cls}"><span class="ln">{idx:02d}</span><span class="src">{highlight_code_line(raw)}</span></div>'
        )

    step_pills = []
    for i, b in enumerate(beats_cfg):
        active = i == min(beat, len(beats_cfg) - 1)
        bg = "rgba(245,158,11,0.18)" if active else "rgba(15,23,42,0.6)"
        bc = "#F59E0B" if active else "rgba(148,163,184,0.2)"
        tc = "#FEF3C7" if active else "#94A3B8"
        step_pills.append(f"""
        <div style="padding:16px 20px;border-radius:16px;background:{bg};border:1.5px solid {bc};">
          <div style="font-size:21px;font-weight:800;color:{tc};">{html.escape(b['callout_title'])}</div>
          <div style="font-size:17px;color:#CBD5E1;margin-top:6px;line-height:1.45;">{html.escape(b['callout_body'])}</div>
        </div>""")

    extra_css = """
    .code-line { display:flex; align-items:baseline; padding:5px 16px; border-left:4px solid transparent; font-size:17.5px; line-height:1.52; }
    .code-line.hi { background:rgba(245,158,11,0.15); border-left-color:#F59E0B; opacity:1; }
    .code-line.dim { opacity:0.42; }
    .ln { width:36px; color:#64748B; user-select:none; flex-shrink:0; font-size:15px; }
    .src { white-space:pre; overflow:hidden; text-overflow:ellipsis; }
    """
    body = f"""
    {_bg_canvas_with_hole(PIP_RECT, accent=accent)}
    <div class="topbar" style="z-index:2;">
      <div class="pill"><span class="dot dot-amber"></span><span>{html.escape(scene['badge'])}</span></div>
      <div class="pill mono" style="font-size:17px;color:#CBD5E1;">{html.escape(scene['file_meta'])}</div>
    </div>
    <div class="glass" style="position:absolute;left:56px;top:112px;width:1224px;height:786px;z-index:2;overflow:hidden;">
      <div style="height:54px;padding:0 22px;background:rgba(2,6,23,0.9);border-bottom:1px solid rgba(148,163,184,0.18);display:flex;align-items:center;justify-content:space-between;">
        <div style="display:flex;align-items:center;gap:10px;">
          <span style="width:12px;height:12px;border-radius:50%;background:#EF4444;"></span>
          <span style="width:12px;height:12px;border-radius:50%;background:#F59E0B;"></span>
          <span style="width:12px;height:12px;border-radius:50%;background:#10B981;"></span>
          <span class="mono" style="margin-left:14px;font-size:18px;color:#FDE68A;font-weight:700;">{html.escape(scene['filename'])}</span>
        </div>
        <span class="mono" style="font-size:14px;color:#94A3B8;">REAL REPO CODE · GLSL + JS</span>
      </div>
      <div class="mono" style="padding:18px 8px;">
        {''.join(code_rows)}
      </div>
    </div>
    <div class="viewport-frame" style="left:{PIP_RECT['x']}px;top:{PIP_RECT['y']}px;width:{PIP_RECT['w']}px;height:{PIP_RECT['h']}px;border-color:#F59E0B88;">
      <div class="pip-label"><span class="live-dot"></span><span>实时 GPU 脊柱折弯</span></div>
    </div>
    <div style="position:absolute;left:1316px;top:442px;width:544px;display:flex;flex-direction:column;gap:14px;z-index:2;">
      {''.join(step_pills)}
    </div>"""
    return base_html(body, extra_css=extra_css, transparent=True)


def render_audio_and_tradeoffs(scene: dict[str, Any], beat: int) -> str:
    accent = "#F59E0B"
    code_rows = []
    for idx, raw in enumerate(scene["code_lines"], start=1):
        cls = "code-line hi" if beat == 0 else "code-line dim"
        code_rows.append(
            f'<div class="{cls}"><span class="ln">{idx:02d}</span><span class="src">{highlight_code_line(raw)}</span></div>'
        )
    trade_cards = []
    for t in scene["tradeoffs"]:
        bc = "#F59E0B" if beat >= 1 else "rgba(148,163,184,0.22)"
        op = "1" if beat >= 1 else "0.52"
        trade_cards.append(f"""
        <div class="glass" style="padding:18px 22px;border-color:{bc};opacity:{op};">
          <div style="font-size:22px;font-weight:800;color:#FDE68A;">✦ {html.escape(t['title'])}</div>
          <div style="font-size:18px;color:#CBD5E1;margin-top:6px;line-height:1.45;">{html.escape(t['desc'])}</div>
        </div>""")

    extra_css = """
    .code-line { display:flex; align-items:baseline; padding:7px 16px; border-left:4px solid transparent; font-size:18.5px; line-height:1.5; }
    .code-line.hi { background:rgba(245,158,11,0.14); border-left-color:#F59E0B; opacity:1; }
    .code-line.dim { opacity:0.45; }
    .ln { width:34px; color:#64748B; flex-shrink:0; font-size:15px; }
    .src { white-space:pre; }
    """
    body = f"""
    {_bg_canvas_with_hole(PIP_RECT, accent=accent)}
    <div class="topbar" style="z-index:2;">
      <div class="pill"><span class="dot dot-amber"></span><span>零资产 Web Audio 合成 + 务实工程减法</span></div>
      <div class="pill mono" style="font-size:17px;color:#CBD5E1;">{html.escape(scene['filename'])}</div>
    </div>
    <div style="position:absolute;left:56px;top:112px;width:1224px;display:flex;flex-direction:column;gap:22px;z-index:2;">
      <div class="glass" style="overflow:hidden;border-color:{'#F59E0B' if beat == 0 else 'rgba(148,163,184,0.22)'};">
        <div style="padding:12px 22px;background:rgba(2,6,23,0.9);border-bottom:1px solid rgba(148,163,184,0.18);display:flex;justify-content:space-between;">
          <span class="mono" style="font-size:18px;color:#FDE68A;font-weight:700;">src/audio.js — 68 行纯代码沙丘声场</span>
          <span class="mono" style="font-size:15px;color:#94A3B8;">DynamicsCompressor + 3x BiquadFilter + 37Hz Sub</span>
        </div>
        <div class="mono" style="padding:14px 8px;">{''.join(code_rows)}</div>
      </div>
      <div style="padding:22px 28px;border-radius:20px;background:linear-gradient(90deg, rgba(245,158,11,0.22), rgba(15,23,42,0.88));border:1.5px solid #F59E0B;">
        <div style="font-size:25px;font-weight:800;color:#FEF3C7;">{html.escape(scene['takeaway'])}</div>
      </div>
    </div>
    <div class="viewport-frame" style="left:{PIP_RECT['x']}px;top:{PIP_RECT['y']}px;width:{PIP_RECT['w']}px;height:{PIP_RECT['h']}px;border-color:#F59E0B88;">
      <div class="pip-label"><span class="live-dot"></span><span>Worm Rider 沙尘与阴影</span></div>
    </div>
    <div style="position:absolute;left:1316px;top:442px;width:544px;display:flex;flex-direction:column;gap:14px;z-index:2;">
      <div style="font-size:18px;font-weight:800;color:#FBBF24;">三条「聪明偷懒」的工程妥协</div>
      {''.join(trade_cards)}
    </div>"""
    return base_html(body, extra_css=extra_css, transparent=True)


def render_pipeline_diagram(scene: dict[str, Any], beat: int) -> str:
    accent = "#10B981"
    row1 = [
        ("01", "ShadowCascades", "CSM 级联阴影"),
        ("02", "Atmosphere", "大气散射 & 天空"),
        ("03", "G-Buffer", "3 MRT 多目标输出"),
        ("04", "SSAO + Blur", "屏幕空间遮蔽"),
        ("05", "Lighting", "延迟主光照"),
    ]
    row2 = [
        ("06", "Forward Pass", "水体 / 玻璃 / 特效"),
        ("07", "Volumetric", "体积光散射"),
        ("08", "TAA (16x)", "Halton 抖动抗锯齿"),
        ("09", "Bloom", "多级泛光"),
        ("10", "Auto Exposure", "自动曝光 & Tonemap"),
    ]

    def node_box(num: str, title: str, sub: str, active: bool) -> str:
        bc = "#10B981" if active else "rgba(148,163,184,0.22)"
        bg = "rgba(16,185,129,0.16)" if active else "rgba(15,23,42,0.75)"
        tc = "#A7F3D0" if active else "#94A3B8"
        return f"""
        <div style="flex:1;padding:14px 12px;border-radius:16px;background:{bg};border:1.5px solid {bc};text-align:center;">
          <div class="mono" style="font-size:13px;color:{tc};">{num}</div>
          <div class="grotesk" style="font-size:18px;font-weight:800;color:#F8FAFC;margin-top:4px;">{title}</div>
          <div style="font-size:14px;color:#CBD5E1;margin-top:4px;">{sub}</div>
        </div>"""

    r1_html = '<div style="font-size:22px;color:#10B981;align-self:center;">→</div>'.join(
        node_box(n, t, s, beat == 0) for n, t, s in row1
    )
    r2_html = '<div style="font-size:22px;color:#38BDF8;align-self:center;">→</div>'.join(
        node_box(n, t, s, beat == 1) for n, t, s in row2
    )

    code_lines = [
        "// RenderPipeline.js — 16 采样 Halton 低差异抖动序列 (TAA)",
        "for (let i = 1; i <= 16; i++)",
        "  HALTON.push([halton(i, 2) - 0.5, halton(i, 3) - 0.5]);",
        "",
        "// First-person overlay (hands/items): rendered AFTER TAA, before tonemapping.",
        "this.overlayScene = new Scene();",
        "this.overlayCamera = new PerspectiveCamera(70, 1, 0.01, 20);",
    ]
    hi_set = {1, 2, 3} if beat == 1 else ({5, 6, 7} if beat == 2 else set())
    code_rows = []
    for i, ln in enumerate(code_lines, start=1):
        cls = "code-line hi" if i in hi_set else ("code-line" if not hi_set else "code-line dim")
        code_rows.append(f'<div class="{cls}"><span class="ln">{i:02d}</span><span class="src">{highlight_code_line(ln)}</span></div>')

    extra_css = """
    .code-line { display:flex; padding:5px 16px; border-left:4px solid transparent; font-size:17.5px; line-height:1.5; }
    .code-line.hi { background:rgba(16,185,129,0.16); border-left-color:#10B981; opacity:1; }
    .code-line.dim { opacity:0.42; }
    .ln { width:34px; color:#64748B; font-size:14px; }
    .src { white-space:pre; }
    """
    overlay_callout_border = "#10B981" if beat == 2 else "rgba(148,163,184,0.25)"
    body = f"""
    {_bg_canvas_with_hole(PIP_RECT, accent=accent)}
    <div class="topbar" style="z-index:2;">
      <div class="pill"><span class="dot dot-emerald"></span><span>自研 WebGL2 延迟 HDR 渲染管线 · 11 STAGE GRAPH</span></div>
      <div class="pill mono" style="font-size:17px;color:#CBD5E1;">RenderPipeline.js (536 lines)</div>
    </div>
    <div style="position:absolute;left:56px;top:112px;width:1224px;display:flex;flex-direction:column;gap:20px;z-index:2;">
      <div class="glass" style="padding:22px 24px;">
        <div style="font-size:17px;color:#34D399;font-weight:700;margin-bottom:14px;">PHASE A · 几何与延迟光照（不透明世界）</div>
        <div style="display:flex;gap:10px;">{r1_html}</div>
        <div style="font-size:17px;color:#38BDF8;font-weight:700;margin:18px 0 14px;">PHASE B · 前向透明 + 体积光 + 时域后处理</div>
        <div style="display:flex;gap:10px;">{r2_html}</div>
      </div>
      <div class="glass" style="overflow:hidden;">
        <div style="padding:11px 20px;background:rgba(2,6,23,0.9);border-bottom:1px solid rgba(148,163,184,0.18);">
          <span class="mono" style="font-size:17px;color:#6EE7B7;font-weight:700;">src/engine/render/RenderPipeline.js</span>
        </div>
        <div class="mono" style="padding:14px 8px;">{''.join(code_rows)}</div>
      </div>
    </div>
    <div class="viewport-frame" style="left:{PIP_RECT['x']}px;top:{PIP_RECT['y']}px;width:{PIP_RECT['w']}px;height:{PIP_RECT['h']}px;border-color:#10B98188;">
      <div class="pip-label"><span class="live-dot"></span><span>Aether Engine 实机光影</span></div>
    </div>
    <div style="position:absolute;left:1316px;top:444px;width:544px;display:flex;flex-direction:column;gap:16px;z-index:2;">
      <div class="glass" style="padding:22px 24px;border-color:{'#10B981' if beat == 1 else 'rgba(148,163,184,0.22)'};">
        <div style="font-size:21px;font-weight:800;color:#6EE7B7;">16 采样 Halton 序列 TAA</div>
        <div style="font-size:17px;color:#CBD5E1;margin-top:8px;line-height:1.5;">每帧按 Halton(2, 3) 亚像素微移投影矩阵并融合历史帧，消除体素边缘闪烁锯齿。</div>
      </div>
      <div class="glass" style="padding:22px 24px;border-color:{overlay_callout_border};box-shadow:{'0 0 32px rgba(16,185,129,0.3)' if beat == 2 else 'none'};">
        <div style="font-size:21px;font-weight:800;color:#FDE68A;">★ 专业图形学细节：overlayScene</div>
        <div style="font-size:17px;color:#CBD5E1;margin-top:8px;line-height:1.5;">第一人称手部/工具不走 TAA 历史混合，独立在 TAA 后、Tonemap 前合成——彻底消灭挥动残影！</div>
      </div>
    </div>"""
    return base_html(body, extra_css=extra_css, transparent=True)


def render_pbr_synth(scene: dict[str, Any], beat: int) -> str:
    accent = "#10B981"
    layers = [
        ("Layer 1 · Albedo", "sRGB 颜色 + Alpha (切边/染色遮罩)", "#38BDF8"),
        ("Layer 2 · Normal + Height", "由高度场自动求导切线空间法线 (xyz*0.5+0.5)", "#A78BFA"),
        ("Layer 3 · Material", "Roughness · Metalness · Cavity AO · Emission", "#34D399"),
    ]
    layer_cards = []
    for title, desc, col in layers:
        layer_cards.append(f"""
        <div style="padding:18px 22px;border-radius:16px;background:rgba(15,23,42,0.82);border-left:5px solid {col};border-top:1px solid rgba(148,163,184,0.16);border-right:1px solid rgba(148,163,184,0.16);border-bottom:1px solid rgba(148,163,184,0.16);">
          <div class="grotesk" style="font-size:22px;font-weight:800;color:{col};">{title}</div>
          <div style="font-size:18px;color:#CBD5E1;margin-top:6px;">{desc}</div>
        </div>""")

    code_lines = [
        "this.seed = seedFromString(name);           // 确定性种子，零图片下载",
        "this.noise = new TileNoise(this.seed);      // 无缝平铺程序化噪声",
        "this.h = new Float32Array(n).fill(0.5);     // 浮点高度场 -> 反推法线 & AO",
        "this.rough = new Float32Array(n).fill(0.8); // 粗糙度 / 金属度 / 自发光",
    ]
    code_rows = [
        f'<div class="code-line hi"><span class="ln">{i:02d}</span><span class="src">{highlight_code_line(ln)}</span></div>'
        for i, ln in enumerate(code_lines, start=1)
    ]
    extra_css = """
    .code-line { display:flex; padding:6px 16px; border-left:4px solid #10B981; background:rgba(16,185,129,0.08); font-size:18px; line-height:1.5; }
    .ln { width:34px; color:#64748B; font-size:14px; }
    .src { white-space:pre; }
    """
    body = f"""
    {_bg_canvas_with_hole(PIP_RECT, accent=accent)}
    <div class="topbar" style="z-index:2;">
      <div class="pill"><span class="dot dot-emerald"></span><span>全代码程序化 PBR 烘焙 · ZERO EXTERNAL TEXTURES</span></div>
      <div class="pill mono" style="font-size:17px;color:#CBD5E1;">TextureSynth.js (214 lines)</div>
    </div>
    <div style="position:absolute;left:56px;top:112px;width:1224px;display:flex;flex-direction:column;gap:20px;z-index:2;">
      <div class="glass" style="overflow:hidden;">
        <div style="padding:11px 20px;background:rgba(2,6,23,0.9);border-bottom:1px solid rgba(148,163,184,0.18);">
          <span class="mono" style="font-size:17px;color:#6EE7B7;font-weight:700;">src/engine/voxel/TextureSynth.js — 3 层 RGBA8 PBR 纹理自动烘焙</span>
        </div>
        <div class="mono" style="padding:14px 8px;">{''.join(code_rows)}</div>
      </div>
      <div style="display:flex;flex-direction:column;gap:14px;">
        {''.join(layer_cards)}
      </div>
      <div style="padding:20px 26px;border-radius:18px;background:linear-gradient(90deg, rgba(16,185,129,0.22), rgba(15,23,42,0.88));border:1.5px solid #10B981;">
        <div style="font-size:24px;font-weight:800;color:#D1FAE5;">第二条真相：先让 AI 搭出干净的渲染与资产底座，上层游戏才能批量起飞。</div>
      </div>
    </div>
    <div class="viewport-frame" style="left:{PIP_RECT['x']}px;top:{PIP_RECT['y']}px;width:{PIP_RECT['w']}px;height:{PIP_RECT['h']}px;border-color:#10B98188;">
      <div class="pip-label"><span class="live-dot"></span><span>VoxelCraft / Reinos 同引擎</span></div>
    </div>
    <div class="glass" style="position:absolute;left:1316px;top:444px;width:544px;padding:26px;z-index:2;border-color:{'#10B981' if beat >= 1 else 'rgba(148,163,184,0.22)'};">
      <div class="mono" style="font-size:16px;color:#34D399;font-weight:700;">OFF-MAIN-THREAD</div>
      <div style="font-size:26px;font-weight:800;margin-top:8px;">cloudNoise.worker.js</div>
      <div style="font-size:18px;color:#CBD5E1;margin-top:12px;line-height:1.6;">
        重计算量的三维云层噪声直接丢进后台 Web Worker 线程计算，主渲染线程零卡顿。
      </div>
      <div style="margin-top:20px;padding-top:16px;border-top:1px solid rgba(148,163,184,0.18);display:flex;justify-content:space-between;font-size:16px;color:#94A3B8;">
        <span>Mesher.js · 贪心网格合并</span>
        <span>Pathfinder.js · RTS 寻路</span>
      </div>
    </div>"""
    return base_html(body, extra_css=extra_css, transparent=True)


def render_tailfin_architecture(scene: dict[str, Any], beat: int) -> str:
    accent = "#38BDF8"
    blocks = [
        (
            "01 · Floating Origin 浮动原点",
            "src/world/streaming/atlas-streamer.ts",
            "随飞机飞行实时重置局部坐标系原点，同步重投影空域内所有 AI 航班与空投物资，彻底消灭大地图浮点精度抖动。",
            beat == 0,
        ),
        (
            "02 · 体积云防机翼鬼影（Anti-Ghosting）",
            "cloud-raymarch-shader.ts + cloud-composite-shader.ts",
            "云层通道只积分飞机后方云墙，防止高速机翼在时域历史里挖黑洞；合成阶段用「机型等大球体」识别机身表面，机外空投仍走正常深度遮挡。",
            beat == 1,
        ),
        (
            "03 · 稳帧狠活：隔列采样 + 双 3D 缓存 + 24 对象池",
            "cloud-volume.ts + cloud-sampling.ts + airdrop.ts",
            "两张随模拟时钟形变的移动 3D 网格缓存广域光照；超 100 万像素自动隔列交替步进，切镜头/急转弯/闪电瞬间切回全采样；空投共享 24 网格池。",
            beat == 2,
        ),
    ]
    cards = []
    for title, path, desc, active in blocks:
        bc = "#38BDF8" if active else "rgba(148,163,184,0.22)"
        bg = "rgba(56,189,248,0.14)" if active else "rgba(15,23,42,0.78)"
        op = "1" if active else "0.52"
        cards.append(f"""
        <div class="glass" style="padding:24px 28px;border-color:{bc};background:{bg};opacity:{op};">
          <div style="display:flex;justify-content:space-between;align-items:baseline;gap:14px;">
            <span style="font-size:26px;font-weight:800;color:#E0F2FE;">{title}</span>
            <span class="mono" style="font-size:15px;color:#7DD3FC;">{path}</span>
          </div>
          <div style="font-size:19px;color:#CBD5E1;margin-top:10px;line-height:1.55;">{desc}</div>
        </div>""")

    # Mini schematic diagram on bottom-right illustrating the anti-ghosting sphere & column sampling
    schematic = """
    <svg viewBox="0 0 500 290" style="width:100%;height:260px;">
      <rect x="8" y="8" width="484" height="274" rx="16" fill="rgba(2,6,23,0.85)" stroke="rgba(56,189,248,0.35)"/>
      <!-- Cloud bank behind -->
      <ellipse cx="365" cy="145" rx="95" ry="62" fill="rgba(148,163,184,0.22)" stroke="#7DD3FC" stroke-dasharray="6 4"/>
      <text x="365" y="140" fill="#E0F2FE" font-size="16" text-anchor="middle" font-weight="700">机后云墙积分</text>
      <text x="365" y="162" fill="#94A3B8" font-size="13" text-anchor="middle">时域历史无黑洞</text>
      <!-- Aircraft model sphere -->
      <circle cx="195" cy="145" r="56" fill="rgba(56,189,248,0.16)" stroke="#38BDF8" stroke-width="2.5"/>
      <polygon points="168,145 214,132 204,145 214,158" fill="#F8FAFC"/>
      <text x="195" y="222" fill="#7DD3FC" font-size="14" text-anchor="middle" font-weight="700">机型等大球体边界</text>
      <!-- Camera ray -->
      <circle cx="52" cy="145" r="14" fill="#F59E0B"/>
      <text x="52" y="182" fill="#FDE68A" font-size="14" text-anchor="middle">相机</text>
      <line x1="68" y1="145" x2="266" y2="145" stroke="#FBBF24" stroke-width="2" stroke-dasharray="5 4"/>
      <!-- Detached airdrop outside sphere -->
      <rect x="278" y="44" width="18" height="18" rx="3" fill="#34D399"/>
      <text x="348" y="58" fill="#6EE7B7" font-size="13" text-anchor="middle">球外空投：正常深度遮挡</text>
    </svg>"""

    body = f"""
    {_bg_canvas_with_hole(PIP_RECT, accent=accent)}
    <div class="topbar" style="z-index:2;">
      <div class="pill"><span class="dot"></span><span>WebGPU 体积云与大世界工程拆解 · TAILFIN</span></div>
      <div class="pill mono" style="font-size:17px;color:#CBD5E1;">{html.escape(scene['filename'])}</div>
    </div>
    <div style="position:absolute;left:56px;top:112px;width:1224px;display:flex;flex-direction:column;gap:22px;z-index:2;">
      {''.join(cards)}
    </div>
    <div class="viewport-frame" style="left:{PIP_RECT['x']}px;top:{PIP_RECT['y']}px;width:{PIP_RECT['w']}px;height:{PIP_RECT['h']}px;border-color:#38BDF888;">
      <div class="pip-label"><span class="live-dot"></span><span>Tailfin WebGPU 实机</span></div>
    </div>
    <div class="glass" style="position:absolute;left:1316px;top:444px;width:544px;padding:22px;z-index:2;">
      <div style="font-size:17px;font-weight:800;color:#7DD3FC;margin-bottom:10px;">防机翼重影深度分层原理图</div>
      {schematic}
      <div style="font-size:15px;color:#94A3B8;margin-top:8px;">&gt;1MP 画面隔列交替采样 · 急转弯/切镜头/闪电立即切回 100% 全采样</div>
    </div>"""
    return base_html(body, transparent=True)


def render_agents_spotlight(scene: dict[str, Any], beat: int) -> str:
    hi = "background:rgba(245,158,11,0.28);color:#FEF3C7;padding:2px 10px;border-radius:8px;border-bottom:2px solid #F59E0B;" if beat >= 1 else "color:#7DD3FC;"
    body = f"""
    <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 45%, rgba(7,11,20,0.74), rgba(5,8,16,0.92));"></div>
    <div class="topbar">
      <div class="pill"><span class="dot dot-amber"></span><span>仓库最值钱的 7 行文件 · AI 质量护栏</span></div>
      <div class="pill mono" style="font-size:18px;color:#FDE68A;">felixpy/tailfin/AGENTS.md</div>
    </div>
    <div class="glass" style="position:absolute;left:140px;right:140px;top:176px;padding:56px 64px;border-color:rgba(245,158,11,0.55);box-shadow:0 30px 90px rgba(0,0,0,0.75);">
      <div class="mono" style="font-size:20px;color:#F59E0B;margin-bottom:28px;"># Tailfin &nbsp;/&nbsp; ## Code Review Rules (verbatim · 7 lines)</div>
      <div class="mono" style="font-size:31px;line-height:1.68;color:#F8FAFC;">
        Judge representations of the real world against <span style="{hi}">credible references</span>. Check <span style="{hi}">scale, physical relationships and motion</span> in the running simulator. Identify simplifications that could mislead a player.
      </div>
      <div class="mono" style="font-size:31px;line-height:1.68;color:#F8FAFC;margin-top:34px;">
        Watch transitions in live WebGPU for <span style="{hi}">judder, ghosting and lost scale</span>. When inputs or external data change or disappear, can the pilot still understand and control the flight?
      </div>
      <div style="margin-top:42px;padding-top:24px;border-top:1px solid rgba(148,163,184,0.22);display:flex;gap:28px;font-size:22px;color:#CBD5E1;">
        <span>✦ 对照真实参考核查尺度与物理</span>
        <span>✦ 紧盯 WebGPU 卡顿 / 重影 / 比例失真</span>
        <span>✦ 把「什么叫翻车」写死成 AI 自检红线</span>
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_outro_takeaways(scene: dict[str, Any], beat: int) -> str:
    laws = [
        ("01", "先搭基准帧与资产实验室", "别一句 Prompt 硬生大世界：学 Worm Rider 用 lab.html 把单个核心资产调到惊艳，再拼主循环。", "#F59E0B"),
        ("02", "着色器 + 程序化 + 聪明妥协", "GPU 脊柱折弯、代码烘焙 PBR、150m 动态阴影、隔列采样体积云——用工程欺骗换高帧率。", "#10B981"),
        ("03", "把边界与雷区写进 AGENTS.md", "写清渲染管线阶段、补齐核心物理单测，把卡顿/重影/失真定成 AI 必须自检的验收红线。", "#38BDF8"),
    ]
    cards = []
    for i, (num, title, desc, col) in enumerate(laws):
        active = (beat >= i + 1) or (beat == 0)
        hi = (beat == i + 1) or (beat >= 3)
        op = "1" if active else "0.35"
        bc = col if hi else "rgba(148,163,184,0.22)"
        cards.append(f"""
        <div class="glass" style="flex:1;padding:34px 30px;border-color:{bc};opacity:{op};display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div class="grotesk" style="font-size:52px;font-weight:800;color:{col};line-height:1;">{num}</div>
            <div style="font-size:28px;font-weight:800;margin-top:16px;line-height:1.3;">{title}</div>
            <div style="font-size:19px;color:#CBD5E1;margin-top:14px;line-height:1.6;">{desc}</div>
          </div>
          <div style="height:4px;border-radius:4px;background:{col};opacity:{'0.9' if hi else '0.25'};margin-top:24px;"></div>
        </div>""")

    body = f"""
    <div style="position:absolute;inset:0;background:rgba(6,10,20,0.86);"></div>
    <div style="position:absolute;top:58px;left:72px;right:72px;text-align:center;">
      <div class="pill"><span class="dot"></span><span>可复用的 AI 做游戏方法论</span></div>
      <div style="font-size:48px;font-weight:800;margin-top:18px;">三条直接抄作业的硬核铁律</div>
    </div>
    <div style="position:absolute;top:226px;left:72px;right:72px;height:450px;display:flex;gap:30px;">
      {''.join(cards)}
    </div>
    <div class="glass" style="position:absolute;left:72px;right:72px;top:714px;padding:24px 34px;border-color:rgba(56,189,248,0.45);display:flex;align-items:center;justify-content:space-between;">
      <div>
        <div style="font-size:24px;font-weight:800;color:#F8FAFC;">AI Game Atlas · 每日收录 800+ 可试玩 &amp; 开源 AI 游戏</div>
        <div class="mono" style="font-size:18px;color:#7DD3FC;margin-top:6px;">https://{html.escape(scene.get('atlas_url', ''))} &nbsp;·&nbsp; 本期 3 个 GitHub 源码见简介</div>
      </div>
      <div class="pill" style="background:rgba(56,189,248,0.2);border-color:#38BDF8;font-size:20px;color:#E0F2FE;">
        评论区点单下期拆什么 👇
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_cover_html(shots: list[Path]) -> str:
    imgs = [img_data_uri(p) for p in shots if p.exists()]
    while len(imgs) < 3:
        imgs.append(imgs[0])
    body = f"""
    <div style="position:absolute;inset:0;display:flex;background:#070B14;">
      <div style="flex:1;position:relative;overflow:hidden;border-right:4px solid #070B14;">
        <img src="{imgs[0]}" style="width:100%;height:100%;object-fit:cover;filter:brightness(0.75) contrast(1.08);"/>
      </div>
      <div style="flex:1;position:relative;overflow:hidden;border-right:4px solid #070B14;">
        <img src="{imgs[1]}" style="width:100%;height:100%;object-fit:cover;filter:brightness(0.75) contrast(1.08);"/>
      </div>
      <div style="flex:1;position:relative;overflow:hidden;">
        <img src="{imgs[2]}" style="width:100%;height:100%;object-fit:cover;filter:brightness(0.75) contrast(1.08);"/>
      </div>
    </div>
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(6,10,20,0.88) 0%, rgba(6,10,20,0.35) 38%, rgba(6,10,20,0.88) 100%);"></div>
    <div style="position:absolute;top:52px;left:64px;display:flex;gap:14px;">
      <div class="pill" style="background:rgba(245,158,11,0.92);border-color:#FDE68A;color:#090D16;font-size:26px;padding:10px 26px;">100% 开源源码拆解</div>
      <div class="pill" style="font-size:24px;padding:10px 24px;">浏览器直跑 · 无吹水</div>
    </div>
    <div style="position:absolute;left:64px;right:64px;bottom:64px;">
      <div style="font-size:108px;font-weight:900;line-height:1.08;letter-spacing:-1px;text-shadow:0 10px 36px rgba(0,0,0,0.92);">
        扒开 <span style="color:#FBBF24;">3 个</span> 开源 AI 游戏源码
      </div>
      <div style="font-size:48px;font-weight:800;color:#E2E8F0;margin-top:18px;text-shadow:0 6px 24px rgba(0,0,0,0.9);">
        0模型《沙丘》 · 自研11级HDR引擎 · WebGPU实景地球
      </div>
    </div>"""
    return base_html(body, transparent=False)


def render_episode_plates(episode_path: Path, cache_dir: Path, plates_dir: Path, cover_shots: list[Path] | None = None) -> dict[str, Any]:
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    plates_dir.mkdir(parents=True, exist_ok=True)
    layouts: dict[str, Any] = {}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)

        for sc in ep["scenes"]:
            sid = sc["id"]
            tpl = sc["template"]
            beats = sorted({int(c.get("beat", 0)) for c in sc["clauses"]})
            beat_files: dict[str, str] = {}
            for b in beats:
                if tpl == "triptych_hook":
                    doc = render_triptych_overlay(sc, b)
                elif tpl == "repo_overview":
                    doc = render_repo_overview(sc, b)
                elif tpl == "gameplay_spec":
                    doc = render_gameplay_spec(sc, b)
                elif tpl == "asset_lab_workflow":
                    doc = render_asset_lab(sc, b, cache_dir)
                elif tpl == "code_deep_dive":
                    doc = render_code_deep_dive(sc, b)
                elif tpl == "audio_and_tradeoffs":
                    doc = render_audio_and_tradeoffs(sc, b)
                elif tpl == "render_pipeline_diagram":
                    doc = render_pipeline_diagram(sc, b)
                elif tpl == "pbr_synth_diagram":
                    doc = render_pbr_synth(sc, b)
                elif tpl == "tailfin_architecture":
                    doc = render_tailfin_architecture(sc, b)
                elif tpl == "agents_spotlight":
                    doc = render_agents_spotlight(sc, b)
                elif tpl == "outro_takeaways":
                    doc = render_outro_takeaways(sc, b)
                else:
                    raise ValueError(f"Unknown template: {tpl}")

                out_png = plates_dir / f"{sid}_b{b}.png"
                page.set_content(doc, wait_until="load")
                page.evaluate("() => document.fonts.ready")
                page.screenshot(path=str(out_png), omit_background=True)
                beat_files[str(b)] = str(out_png.resolve())

            layouts[sid] = {
                "template": tpl,
                "beats": beat_files,
                "pip_rect": PIP_RECT if "pip_clip" in sc else None,
                "split_rect": SPLIT_LEFT_RECT if tpl == "gameplay_spec" else None,
            }
            print(f"RENDERED {sid} ({len(beats)} beat plates)", flush=True)

        if cover_shots:
            cover_path = plates_dir / "cover_16x9.png"
            page.set_content(render_cover_html(cover_shots), wait_until="load")
            page.evaluate("() => document.fonts.ready")
            page.screenshot(path=str(cover_path), omit_background=False)
            layouts["cover_16x9"] = str(cover_path.resolve())
            print(f"RENDERED cover_16x9.png", flush=True)

        browser.close()

    (plates_dir / "plate_layouts.json").write_text(
        json.dumps(layouts, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return layouts


if __name__ == "__main__":
    ep_file = Path(sys.argv[1])
    c_dir = Path(sys.argv[2])
    p_dir = Path(sys.argv[3])
    render_episode_plates(ep_file, c_dir, p_dir)
