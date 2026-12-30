"""Fullscreen-first RGBA overlay renderer (v2) for beginner-friendly viral tech videos.

Every template keeps 70%-95% of the 1920x1080 canvas 100% transparent so full-bleed
1080p gameplay dominates the screen, floating kinetic typography, pointer callouts,
and compact glass drawer/code PiP cards cleanly above the action.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_plates import (  # noqa: E402
    base_html,
    highlight_code_line,
    img_data_uri,
    render_triptych_overlay,
)


def render_fs_kinetic(scene: dict[str, Any], beat: int) -> str:
    """95% unobstructed fullscreen gameplay + bold floating kinetic typography banner."""
    accent = scene.get("accent", "#38BDF8")
    kinetics = scene["kinetics"]
    cur = kinetics[min(beat, len(kinetics) - 1)]
    body = f"""
    <!-- Subtle top/bottom cinematic scrims only, center 75% 100% clear gameplay -->
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.72) 0%, rgba(5,8,16,0.0) 26%, rgba(5,8,16,0.0) 74%, rgba(5,8,16,0.78) 100%);"></div>
    <div class="topbar">
      <div class="pill" style="border-color:{accent}99;">
        <span class="dot" style="background:{accent};box-shadow:0 0 14px {accent};"></span>
        <span>{html.escape(scene['badge'])}</span>
      </div>
      <div class="pill mono" style="font-size:17px;color:#E2E8F0;background:rgba(7,11,20,0.72);">
        {html.escape(scene['credit'])}
      </div>
    </div>
    <!-- Floating kinetic headline card positioned cleanly in upper-left so center action shines -->
    <div style="position:absolute;left:56px;top:116px;max-width:900px;">
      <div style="display:inline-block;padding:6px 16px;border-radius:10px;background:{accent};color:#070B14;font-size:20px;font-weight:900;letter-spacing:0.6px;box-shadow:0 8px 24px rgba(0,0,0,0.45);">
        {html.escape(cur['kicker'])}
      </div>
      <div style="font-size:74px;font-weight:900;line-height:1.12;margin-top:12px;color:#FFFFFF;
                  text-shadow:0 8px 34px rgba(0,0,0,0.92), 0 2px 8px rgba(0,0,0,0.95);">
        {html.escape(cur['big'])}
      </div>
      <div style="display:inline-block;margin-top:12px;padding:10px 20px;border-radius:14px;
                  background:rgba(7,11,20,0.74);border-left:5px solid {accent};
                  font-size:25px;font-weight:700;color:#F1F5F9;box-shadow:0 12px 30px rgba(0,0,0,0.5);">
        {html.escape(cur['sub'])}
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_fs_drawer_card(scene: dict[str, Any], beat: int, cache_dir: Path) -> str:
    """100% fullscreen gameplay with sleek right-side translucent glass trick drawer (~31% width)."""
    accent = scene.get("accent", "#38BDF8")
    steps = scene["steps"]
    step_items = []
    for i, st in enumerate(steps):
        active = (beat == i) or (beat >= len(steps) - 1 and i == len(steps) - 1) or (len(steps) > 2 and beat == 1 and i >= 1 and "lab" in scene["id"])
        # Highlight current step cleanly while keeping all readable
        bc = accent if active else "rgba(148,163,184,0.28)"
        bg = f"rgba(15, 23, 42, 0.90)" if active else "rgba(9, 13, 24, 0.72)"
        glow = f"0 0 26px {accent}40" if active else "none"
        step_items.append(f"""
        <div style="padding:18px 20px;border-radius:16px;background:{bg};border:1.8px solid {bc};box-shadow:{glow};">
          <div style="display:flex;align-items:center;gap:10px;">
            <span style="padding:3px 10px;border-radius:8px;background:{accent}28;color:{accent};font-size:15px;font-weight:800;">{html.escape(st['tag'])}</span>
            <span style="font-size:23px;font-weight:800;color:#FFFFFF;">{html.escape(st['title'])}</span>
          </div>
          <div style="font-size:18px;color:#E2E8F0;margin-top:8px;line-height:1.45;">{html.escape(st['desc'])}</div>
        </div>""")

    shot_block = ""
    if scene.get("drawer_shot"):
        sp = cache_dir / scene["drawer_shot"]
        if sp.exists():
            uri = img_data_uri(sp)
            shot_block = f"""
            <div style="position:relative;border-radius:14px;overflow:hidden;border:1.5px solid {accent}88;height:158px;margin-bottom:14px;">
              <img src="{uri}" style="width:100%;height:100%;object-fit:cover;"/>
              <div style="position:absolute;left:10px;bottom:8px;padding:4px 10px;border-radius:8px;background:rgba(7,11,20,0.84);font-size:14px;color:#FEF3C7;font-weight:700;">
                {html.escape(scene.get('drawer_shot_label', ''))}
              </div>
            </div>"""

    body = f"""
    <!-- Right-edge soft readability vignette only; left 66% is 100% crisp unobstructed gameplay -->
    <div style="position:absolute;inset:0;background:linear-gradient(90deg, rgba(5,8,16,0.0) 54%, rgba(5,8,16,0.72) 100%);"></div>
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.58) 0%, rgba(5,8,16,0.0) 18%, rgba(5,8,16,0.0) 80%, rgba(5,8,16,0.76) 100%);"></div>
    <div class="topbar">
      <div class="pill" style="border-color:{accent}99;">
        <span class="dot" style="background:{accent};box-shadow:0 0 14px {accent};"></span>
        <span>{html.escape(scene['badge'])}</span>
      </div>
      <div class="pill mono" style="font-size:16px;color:#E2E8F0;background:rgba(7,11,20,0.72);">
        {html.escape(scene['credit'])}
      </div>
    </div>
    <!-- Sleek floating right drawer (~590px wide, leaving 1280px+ wide fullscreen gameplay visible!) -->
    <div style="position:absolute;right:44px;top:112px;width:584px;padding:24px;border-radius:24px;
                background:rgba(7, 11, 20, 0.78);border:1.5px solid {accent}66;box-shadow:0 24px 60px rgba(0,0,0,0.65);">
      <div style="font-size:27px;font-weight:900;color:#FFFFFF;margin-bottom:16px;line-height:1.25;">
        {html.escape(scene['drawer_title'])}
      </div>
      {shot_block}
      <div style="display:flex;flex-direction:column;gap:14px;">
        {''.join(step_items)}
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_fs_code_float(scene: dict[str, Any], beat: int) -> str:
    """100% fullscreen gameplay + floating compact plain-language + 4-line real code PiP card on right."""
    accent = scene.get("accent", "#F59E0B")
    pts = []
    for i, p in enumerate(scene["plain_points"]):
        active = i == min(beat, len(scene["plain_points"]) - 1)
        bc = accent if active else "rgba(148,163,184,0.25)"
        bg = "rgba(15, 23, 42, 0.90)" if active else "rgba(9, 13, 24, 0.70)"
        pts.append(f"""
        <div style="padding:16px 18px;border-radius:14px;background:{bg};border:1.8px solid {bc};">
          <div style="font-size:22px;font-weight:800;color:{'#FEF3C7' if active else '#F8FAFC'};">✦ {html.escape(p['title'])}</div>
          <div style="font-size:17px;color:#E2E8F0;margin-top:6px;line-height:1.45;">{html.escape(p['desc'])}</div>
        </div>""")

    code_rows = [
        f'<div class="cl">{highlight_code_line(ln)}</div>'
        for ln in scene["code_lines"]
    ]
    extra_css = ".cl { font-size:15.5px; line-height:1.58; white-space:pre; overflow:hidden; text-overflow:ellipsis; }"
    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(90deg, rgba(5,8,16,0.0) 52%, rgba(5,8,16,0.72) 100%);"></div>
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.58) 0%, rgba(5,8,16,0.0) 18%, rgba(5,8,16,0.0) 80%, rgba(5,8,16,0.76) 100%);"></div>
    <div class="topbar">
      <div class="pill" style="border-color:{accent}99;">
        <span class="dot" style="background:{accent};box-shadow:0 0 14px {accent};"></span>
        <span>{html.escape(scene['badge'])}</span>
      </div>
      <div class="pill mono" style="font-size:16px;color:#E2E8F0;background:rgba(7,11,20,0.72);">
        {html.escape(scene['credit'])}
      </div>
    </div>
    <div style="position:absolute;right:44px;top:112px;width:610px;padding:22px;border-radius:24px;
                background:rgba(7, 11, 20, 0.80);border:1.5px solid {accent}70;box-shadow:0 24px 60px rgba(0,0,0,0.68);">
      <div style="font-size:26px;font-weight:900;color:#FFFFFF;margin-bottom:14px;">{html.escape(scene['float_title'])}</div>
      <div style="display:flex;flex-direction:column;gap:12px;">
        {''.join(pts)}
      </div>
      <div style="margin-top:14px;border-radius:14px;overflow:hidden;border:1px solid {accent}66;background:rgba(2,6,23,0.92);">
        <div class="mono" style="padding:8px 14px;font-size:14px;color:{accent};background:rgba(15,23,42,0.9);border-bottom:1px solid rgba(148,163,184,0.18);">
          {html.escape(scene['code_title'])}
        </div>
        <div class="mono" style="padding:10px 14px;">
          {''.join(code_rows)}
        </div>
      </div>
    </div>"""
    return base_html(body, extra_css=extra_css, transparent=True)


def render_fs_callouts(scene: dict[str, Any], beat: int) -> str:
    """100% fullscreen gameplay + spatial floating callout tags pointing at live features."""
    accent = scene.get("accent", "#10B981")
    tags = []
    for i, c in enumerate(scene["callouts"]):
        # Beat 0 highlights first two; Beat 1 spotlights the 3rd (torch!)
        is_hi = (beat == 0 and i < 2) or (beat >= 1 and i == 2)
        op = "1" if is_hi else "0.52"
        scale = "transform:scale(1.04);" if is_hi else ""
        col = c.get("color", accent)
        tags.append(f"""
        <div style="position:absolute;left:{c['x']}px;top:{c['y']}px;max-width:560px;padding:18px 22px;border-radius:18px;
                    background:rgba(7,11,20,0.82);border:2px solid {col};box-shadow:0 16px 42px rgba(0,0,0,0.65), 0 0 24px {col}44;
                    opacity:{op};{scale}">
          <div style="font-size:23px;font-weight:900;color:{col};">{html.escape(c['tag'])}</div>
          <div style="font-size:19px;color:#F8FAFC;margin-top:6px;line-height:1.45;">{html.escape(c['desc'])}</div>
        </div>""")

    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.62) 0%, rgba(5,8,16,0.0) 18%, rgba(5,8,16,0.0) 80%, rgba(5,8,16,0.78) 100%);"></div>
    <div class="topbar">
      <div class="pill" style="border-color:{accent}99;">
        <span class="dot" style="background:{accent};box-shadow:0 0 14px {accent};"></span>
        <span>{html.escape(scene['badge'])}</span>
      </div>
      <div class="pill mono" style="font-size:16px;color:#E2E8F0;background:rgba(7,11,20,0.72);">
        {html.escape(scene['credit'])}
      </div>
    </div>
    {''.join(tags)}"""
    return base_html(body, transparent=True)


def render_fs_agents_glass(scene: dict[str, Any], beat: int) -> str:
    """Fullscreen live cockpit flight behind a compact translucent glass highlight of AGENTS.md."""
    accent = "#F59E0B"
    hi_style = "background:rgba(245,158,11,0.34);color:#FEF3C7;padding:2px 10px;border-radius:8px;border-bottom:2px solid #F59E0B;" if beat >= 1 else "color:#7DD3FC;"
    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.68) 0%, rgba(5,8,16,0.28) 45%, rgba(5,8,16,0.82) 100%);"></div>
    <div class="topbar">
      <div class="pill" style="border-color:{accent}99;"><span class="dot dot-amber"></span><span>{html.escape(scene['badge'])}</span></div>
      <div class="pill mono" style="font-size:17px;color:#FDE68A;">{html.escape(scene['credit'])}</div>
    </div>
    <!-- Compact translucent card so live plane/clouds remain clearly visible all around! -->
    <div style="position:absolute;left:220px;right:220px;top:168px;padding:40px 48px;border-radius:26px;
                background:rgba(7, 11, 20, 0.78);border:2px solid rgba(245,158,11,0.62);box-shadow:0 28px 80px rgba(0,0,0,0.7);">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:22px;">
        <span style="font-size:32px;font-weight:900;color:#FEF3C7;">作者写给 AI 的 7 行「防翻车验收铁律」</span>
        <span class="mono" style="font-size:17px;color:#F59E0B;">AGENTS.md</span>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:22px;">
        <div style="padding:22px 24px;border-radius:18px;background:rgba(15,23,42,0.86);border-left:5px solid #F59E0B;">
          <div style="font-size:25px;font-weight:800;color:#FBBF24;">铁律 ①：对照真实世界查比例</div>
          <div style="font-size:19px;color:#F1F5F9;margin-top:8px;line-height:1.5;">检查飞机大小、物理关系和动作符不符合真实世界，不许糊弄玩家。</div>
        </div>
        <div style="padding:22px 24px;border-radius:18px;background:rgba(15,23,42,0.86);border-left:5px solid #38BDF8;">
          <div style="font-size:25px;font-weight:800;color:#7DD3FC;">铁律 ②：盯死卡顿、残影、失真</div>
          <div style="font-size:19px;color:#F1F5F9;margin-top:8px;line-height:1.5;">实时画面切换时绝不许出现卡顿、鬼影和比例失真。</div>
        </div>
      </div>
      <div class="mono" style="margin-top:22px;padding:18px 22px;border-radius:14px;background:rgba(2,6,23,0.82);font-size:19px;line-height:1.6;color:#CBD5E1;">
        原文："Judge representations against <span style="{hi_style}">credible references</span>... Watch live WebGPU for <span style="{hi_style}">judder, ghosting and lost scale</span>."
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_fs_outro_glass(scene: dict[str, Any], beat: int) -> str:
    """Fullscreen live gameplay behind 3 crisp beginner-friendly takeaway cards + Atlas CTA."""
    laws = [
        ("01", "先搭「试衣间」", "把单个主角打光调惊艳，再拼大世界，画面绝不糊", "#F59E0B"),
        ("02", "用巧劲「骗眼睛」", "直棍显卡掰弯、云层隔列偷懒，流畅度翻倍", "#10B981"),
        ("03", "写 7 行防翻车清单", "明写哪些画质问题不能忍，让 AI 自己当质检员", "#38BDF8"),
    ]
    cards = []
    for num, title, desc, col in laws:
        glow = f"0 0 28px {col}40" if beat >= 1 else "none"
        cards.append(f"""
        <div style="flex:1;padding:28px 26px;border-radius:22px;background:rgba(7,11,20,0.82);
                    border:2px solid {col};box-shadow:{glow};">
          <div class="grotesk" style="font-size:46px;font-weight:900;color:{col};line-height:1;">{num}</div>
          <div style="font-size:28px;font-weight:900;margin-top:12px;color:#FFFFFF;">{title}</div>
          <div style="font-size:19px;color:#E2E8F0;margin-top:10px;line-height:1.55;">{desc}</div>
        </div>""")

    body = f"""
    <div style="position:absolute;inset:0;background:rgba(6,10,20,0.68);"></div>
    <div style="position:absolute;top:52px;left:72px;right:72px;text-align:center;">
      <div class="pill"><span class="dot"></span><span>小白也能直接抄作业</span></div>
      <div style="font-size:50px;font-weight:900;margin-top:14px;text-shadow:0 6px 24px rgba(0,0,0,0.8);">
        用 AI 做出大作感的三条秘诀
      </div>
    </div>
    <div style="position:absolute;top:224px;left:72px;right:72px;display:flex;gap:28px;">
      {''.join(cards)}
    </div>
    <div style="position:absolute;left:72px;right:72px;top:628px;padding:24px 32px;border-radius:22px;
                background:rgba(7,11,20,0.86);border:2px solid rgba(56,189,248,0.65);
                display:flex;align-items:center;justify-content:space-between;">
      <div>
        <div style="font-size:26px;font-weight:900;color:#FFFFFF;">AI Game Atlas · 每日收录 800+ 可玩 &amp; 开源 AI 游戏</div>
        <div class="mono" style="font-size:19px;color:#7DD3FC;margin-top:6px;">https://{html.escape(scene.get('atlas_url', ''))} &nbsp;·&nbsp; 3 个开源源码见简介</div>
      </div>
      <div class="pill" style="background:rgba(56,189,248,0.24);border-color:#38BDF8;font-size:21px;color:#FFFFFF;">
        评论区点单下期拆什么 👇
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_fs_minimal_tag(scene: dict[str, Any]) -> str:
    """95%+ pure unobstructed fullscreen gameplay with a sleek compact corner title badge."""
    accent = scene.get("accent", "#38BDF8")
    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.45) 0%, rgba(5,8,16,0.0) 18%, rgba(5,8,16,0.0) 78%, rgba(5,8,16,0.68) 100%);"></div>
    <div style="position:absolute;left:48px;top:38px;padding:14px 22px;border-radius:18px;
                background:rgba(7,11,20,0.72);border-left:5px solid {accent};border-top:1px solid rgba(255,255,255,0.14);
                border-right:1px solid rgba(255,255,255,0.14);border-bottom:1px solid rgba(255,255,255,0.14);
                box-shadow:0 14px 36px rgba(0,0,0,0.5);">
      <div class="mono" style="font-size:15px;font-weight:700;color:{accent};letter-spacing:0.5px;">{html.escape(scene['tag_top'])}</div>
      <div style="font-size:32px;font-weight:900;color:#FFFFFF;margin-top:4px;">{html.escape(scene['tag_title'])}</div>
      <div style="font-size:17px;color:#E2E8F0;margin-top:4px;">{html.escape(scene['tag_sub'])}</div>
    </div>"""
    return base_html(body, transparent=True)


def render_fs_slim_drawer(scene: dict[str, Any], beat: int, cache_dir: Path) -> str:
    """75% completely clear fullscreen gameplay + ultra-slim 460px translucent side card."""
    accent = scene.get("accent", "#38BDF8")
    steps = scene["steps"]
    step_items = []
    for i, st in enumerate(steps):
        active = (beat == i) or (beat >= len(steps) - 1 and i == len(steps) - 1) or (len(steps) == 3 and beat == 1 and i >= 1 and "lab" in scene["id"])
        bc = accent if active else "rgba(148,163,184,0.22)"
        bg = "rgba(15, 23, 42, 0.86)" if active else "rgba(9, 13, 24, 0.62)"
        step_items.append(f"""
        <div style="padding:14px 16px;border-radius:14px;background:{bg};border:1.5px solid {bc};">
          <div style="display:flex;align-items:center;gap:9px;">
            <span style="width:26px;height:26px;border-radius:8px;background:{accent}30;color:{accent};display:inline-flex;align-items:center;justify-content:center;font-size:15px;font-weight:900;flex-shrink:0;">{html.escape(st['tag'])}</span>
            <span style="font-size:20px;font-weight:800;color:#FFFFFF;">{html.escape(st['title'])}</span>
          </div>
          <div style="font-size:16px;color:#E2E8F0;margin-top:6px;line-height:1.42;">{html.escape(st['desc'])}</div>
        </div>""")

    shot_block = ""
    if scene.get("drawer_shot"):
        sp = cache_dir / scene["drawer_shot"]
        if sp.exists():
            uri = img_data_uri(sp)
            shot_block = f"""
            <div style="position:relative;border-radius:12px;overflow:hidden;border:1.5px solid {accent}80;height:132px;margin-bottom:12px;">
              <img src="{uri}" style="width:100%;height:100%;object-fit:cover;"/>
              <div style="position:absolute;left:8px;bottom:6px;padding:3px 9px;border-radius:7px;background:rgba(7,11,20,0.82);font-size:13px;color:#FEF3C7;">{html.escape(scene.get('drawer_shot_label', ''))}</div>
            </div>"""

    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(90deg, rgba(5,8,16,0.0) 64%, rgba(5,8,16,0.58) 100%);"></div>
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.35) 0%, rgba(5,8,16,0.0) 14%, rgba(5,8,16,0.0) 80%, rgba(5,8,16,0.68) 100%);"></div>
    <div style="position:absolute;left:44px;top:34px;" class="pill">
      <span class="dot" style="background:{accent};box-shadow:0 0 12px {accent};"></span>
      <span>{html.escape(scene['badge'])}</span>
    </div>
    <div style="position:absolute;right:38px;top:38px;width:458px;padding:20px;border-radius:20px;
                background:rgba(7, 11, 20, 0.72);border:1.5px solid {accent}60;box-shadow:0 20px 50px rgba(0,0,0,0.58);">
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;">
        <span style="font-size:22px;font-weight:900;color:#FFFFFF;">{html.escape(scene['drawer_title'])}</span>
        <span class="mono" style="font-size:13px;color:#94A3B8;">{html.escape(scene['credit'])}</span>
      </div>
      {shot_block}
      <div style="display:flex;flex-direction:column;gap:10px;">
        {''.join(step_items)}
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_fs_slim_code(scene: dict[str, Any], beat: int) -> str:
    """74% clear fullscreen gameplay + slim 490px right glass card with 3-line real code."""
    accent = scene.get("accent", "#F59E0B")
    pts = []
    for i, p in enumerate(scene["plain_points"]):
        active = i == min(beat, len(scene["plain_points"]) - 1)
        bc = accent if active else "rgba(148,163,184,0.22)"
        bg = "rgba(15, 23, 42, 0.86)" if active else "rgba(9, 13, 24, 0.62)"
        pts.append(f"""
        <div style="padding:13px 15px;border-radius:13px;background:{bg};border:1.5px solid {bc};">
          <div style="font-size:19px;font-weight:800;color:{'#FEF3C7' if active else '#F8FAFC'};">{html.escape(p['title'])}</div>
          <div style="font-size:15.5px;color:#E2E8F0;margin-top:4px;line-height:1.4;">{html.escape(p['desc'])}</div>
        </div>""")
    code_rows = [f'<div class="cl">{highlight_code_line(ln)}</div>' for ln in scene["code_lines"]]
    extra_css = ".cl { font-size:13.8px; line-height:1.52; white-space:pre; overflow:hidden; text-overflow:ellipsis; }"
    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(90deg, rgba(5,8,16,0.0) 62%, rgba(5,8,16,0.60) 100%);"></div>
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.35) 0%, rgba(5,8,16,0.0) 14%, rgba(5,8,16,0.0) 80%, rgba(5,8,16,0.68) 100%);"></div>
    <div style="position:absolute;left:44px;top:34px;" class="pill">
      <span class="dot" style="background:{accent};box-shadow:0 0 12px {accent};"></span>
      <span>{html.escape(scene['badge'])}</span>
    </div>
    <div style="position:absolute;right:38px;top:38px;width:492px;padding:18px;border-radius:20px;
                background:rgba(7, 11, 20, 0.74);border:1.5px solid {accent}66;box-shadow:0 20px 50px rgba(0,0,0,0.6);">
      <div style="font-size:21px;font-weight:900;color:#FFFFFF;margin-bottom:10px;">{html.escape(scene['float_title'])}</div>
      <div style="display:flex;flex-direction:column;gap:9px;">{''.join(pts)}</div>
      <div style="margin-top:11px;border-radius:12px;overflow:hidden;border:1px solid {accent}55;background:rgba(2,6,23,0.9);">
        <div class="mono" style="padding:6px 12px;font-size:13px;color:{accent};background:rgba(15,23,42,0.9);">{html.escape(scene['code_title'])}</div>
        <div class="mono" style="padding:8px 12px;">{''.join(code_rows)}</div>
      </div>
    </div>"""
    return base_html(body, extra_css=extra_css, transparent=True)


def render_fs_slim_agents(scene: dict[str, Any]) -> str:
    """Fullscreen flight video + slim right translucent card quoting AGENTS.md."""
    accent = "#F59E0B"
    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(90deg, rgba(5,8,16,0.0) 56%, rgba(5,8,16,0.66) 100%);"></div>
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.35) 0%, rgba(5,8,16,0.0) 14%, rgba(5,8,16,0.0) 80%, rgba(5,8,16,0.68) 100%);"></div>
    <div style="position:absolute;left:44px;top:34px;" class="pill">
      <span class="dot dot-amber"></span>
      <span>{html.escape(scene['badge'])}</span>
    </div>
    <div style="position:absolute;right:38px;top:46px;width:540px;padding:24px;border-radius:20px;
                background:rgba(7, 11, 20, 0.76);border:1.5px solid rgba(245,158,11,0.65);box-shadow:0 22px 54px rgba(0,0,0,0.65);">
      <div class="mono" style="font-size:15px;color:#F59E0B;font-weight:700;">{html.escape(scene['credit'])} · 7 lines</div>
      <div style="font-size:24px;font-weight:900;color:#FFFFFF;margin-top:6px;">写给 AI 的两条验收红线</div>
      <div style="margin-top:14px;padding:14px 16px;border-radius:13px;background:rgba(15,23,42,0.85);border-left:4px solid #F59E0B;">
        <div style="font-size:19px;font-weight:800;color:#FDE68A;">① 对照真实世界查比例和物理</div>
        <div class="mono" style="font-size:14px;color:#CBD5E1;margin-top:5px;">"Check scale, physical relationships and motion."</div>
      </div>
      <div style="margin-top:10px;padding:14px 16px;border-radius:13px;background:rgba(15,23,42,0.85);border-left:4px solid #38BDF8;">
        <div style="font-size:19px;font-weight:800;color:#7DD3FC;">② 紧盯卡顿、重影和比例失真</div>
        <div class="mono" style="font-size:14px;color:#CBD5E1;margin-top:5px;">"Watch live WebGPU for judder, ghosting and lost scale."</div>
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_fs_minimal_outro(scene: dict[str, Any]) -> str:
    """Fullscreen live gameplay + clean 3 open-source GitHub repo cards (no website promo)."""
    body = f"""
    <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(5,8,16,0.52) 0%, rgba(5,8,16,0.22) 55%, rgba(5,8,16,0.78) 100%);"></div>
    <div style="position:absolute;left:96px;right:96px;top:72px;display:flex;justify-content:space-between;align-items:center;">
      <div class="pill"><span class="dot"></span><span>本期 3 个开源项目 · 仓库链接见简介</span></div>
      <div class="pill" style="background:rgba(56,189,248,0.20);border-color:#38BDF8;font-size:18px;">评论区留言下期想看什么</div>
    </div>
    <div style="position:absolute;left:96px;right:96px;top:164px;display:flex;gap:24px;">
      <div class="glass" style="flex:1;padding:26px 26px;border-color:#F59E0B99;background:rgba(7,11,20,0.78);">
        <div class="mono" style="font-size:15px;color:#FBBF24;font-weight:700;">01 · MIT · @AmirMushich</div>
        <div style="font-size:28px;font-weight:900;margin-top:8px;">Worm Rider</div>
        <div style="font-size:17px;color:#CBD5E1;margin-top:8px;">16 个 JS 零贴图沙虫游戏</div>
        <div class="mono" style="font-size:16px;color:#FDE68A;margin-top:14px;">github.com/amirmushichge/worm-rider</div>
      </div>
      <div class="glass" style="flex:1;padding:26px 26px;border-color:#10B98199;background:rgba(7,11,20,0.78);">
        <div class="mono" style="font-size:15px;color:#34D399;font-weight:700;">02 · Open Source · @oviniciuslana</div>
        <div style="font-size:28px;font-weight:900;margin-top:8px;">Aether Engine</div>
        <div style="font-size:17px;color:#CBD5E1;margin-top:8px;">浏览器 11 步延迟渲染 3D 底座</div>
        <div class="mono" style="font-size:16px;color:#A7F3D0;margin-top:14px;">github.com/vinilana/browser-game-engine</div>
      </div>
      <div class="glass" style="flex:1;padding:26px 26px;border-color:#38BDF899;background:rgba(7,11,20,0.78);">
        <div class="mono" style="font-size:15px;color:#7DD3FC;font-weight:700;">03 · Open Source · @gofelixpy</div>
        <div style="font-size:28px;font-weight:900;margin-top:8px;">Tailfin</div>
        <div style="font-size:17px;color:#CBD5E1;margin-top:8px;">WebGPU 实景地球飞行模拟器</div>
        <div class="mono" style="font-size:16px;color:#BAE6FD;margin-top:14px;">github.com/felixpy/tailfin</div>
      </div>
    </div>"""
    return base_html(body, transparent=True)


def render_v2_plates(episode_path: Path, cache_dir: Path, plates_dir: Path) -> dict[str, Any]:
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
                elif tpl == "fs_kinetic":
                    doc = render_fs_kinetic(sc, b)
                elif tpl == "fs_drawer_card":
                    doc = render_fs_drawer_card(sc, b, cache_dir)
                elif tpl == "fs_code_float":
                    doc = render_fs_code_float(sc, b)
                elif tpl == "fs_callouts":
                    doc = render_fs_callouts(sc, b)
                elif tpl == "fs_agents_glass":
                    doc = render_fs_agents_glass(sc, b)
                elif tpl == "fs_outro_glass":
                    doc = render_fs_outro_glass(sc, b)
                elif tpl == "fs_minimal_tag":
                    doc = render_fs_minimal_tag(sc)
                elif tpl == "fs_slim_drawer":
                    doc = render_fs_slim_drawer(sc, b, cache_dir)
                elif tpl == "fs_slim_code":
                    doc = render_fs_slim_code(sc, b)
                elif tpl == "fs_slim_agents":
                    doc = render_fs_slim_agents(sc)
                elif tpl == "fs_minimal_outro":
                    doc = render_fs_minimal_outro(sc)
                else:
                    raise ValueError(f"Unknown v2 template: {tpl}")
                out_png = plates_dir / f"{sid}_b{b}.png"
                page.set_content(doc, wait_until="load")
                page.evaluate("() => document.fonts.ready")
                page.screenshot(path=str(out_png), omit_background=True)
                beat_files[str(b)] = str(out_png.resolve())
            layouts[sid] = {"template": tpl, "beats": beat_files, "pip_rect": None, "split_rect": None}
            print(f"RENDERED {sid} ({len(beats)} beat plates)", flush=True)
        browser.close()

    (plates_dir / "plate_layouts.json").write_text(json.dumps(layouts, ensure_ascii=False, indent=2), encoding="utf-8")
    return layouts


if __name__ == "__main__":
    render_v2_plates(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
