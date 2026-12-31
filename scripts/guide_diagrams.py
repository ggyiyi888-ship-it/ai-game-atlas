"""Generate crisp, beginner-friendly bilingual SVG technical illustrations for every tutorial step."""
from __future__ import annotations

import html
import subprocess
from pathlib import Path

FLAGSHIP_DIAGRAM_IDS: frozenset[str] = frozenset(
    {
        "worm-rider",
        "a-one-shot-browser-game-with-no-libraries",
        "tailfin-an-open-source-flight-sim-for-the-browse",
        "openfrontio",
    }
)

_FONT = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif"
_MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def _e(text: str) -> str:
    return html.escape(str(text))


def _svg_wrap(title: str, body: str, width: int = 760, height: int = 260) -> str:
    return (
        f'<svg class="step-svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="{_e(title)}" xmlns="http://www.w3.org/2000/svg">'
        f"<defs>"
        f'<linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="#0b1220"/><stop offset="100%" stop-color="#111b2e"/>'
        f"</linearGradient>"
        f'<linearGradient id="desertSky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#281d38"/><stop offset="55%" stop-color="#8c4c27"/><stop offset="100%" stop-color="#e39a4b"/>'
        f"</linearGradient>"
        f'<linearGradient id="oceanSky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#0f2544"/><stop offset="65%" stop-color="#1f5382"/><stop offset="100%" stop-color="#5da9d6"/>'
        f"</linearGradient>"
        f'<marker id="arrCyan" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M0 1 L9 5 L0 9 Z" fill="#4cc2ff"/></marker>'
        f'<marker id="arrMint" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M0 1 L9 5 L0 9 Z" fill="#2ee6a6"/></marker>'
        f'<marker id="arrAmber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M0 1 L9 5 L0 9 Z" fill="#ffb84d"/></marker>'
        f'<marker id="arrViolet" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M0 1 L9 5 L0 9 Z" fill="#b794ff"/></marker>'
        f"</defs>"
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="url(#bgGrad)" stroke="#233454"/>'
        f"{body}"
        f"</svg>"
    )


def _box(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    sub: str = "",
    stroke: str = "#4cc2ff",
    fill: str = "#0f192b",
    title_color: str = "#eef5ff",
) -> str:
    cy = y + (h // 2 - 5 if sub else h // 2 + 5)
    sub_el = (
        f'<text x="{x + w // 2}" y="{y + h // 2 + 15}" text-anchor="middle" fill="#9fb2cf" '
        f'font-size="11.5" font-family="{_FONT}">{_e(sub)}</text>'
        if sub
        else ""
    )
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        f'<text x="{x + w // 2}" y="{cy}" text-anchor="middle" fill="{title_color}" '
        f'font-size="13" font-weight="700" font-family="{_FONT}">{_e(title)}</text>'
        f"{sub_el}"
    )


def _pill(x: int, y: int, text: str, bg: str = "#16263f", stroke: str = "#4cc2ff", fg: str = "#cde9ff") -> str:
    w = max(84, len(text) * 9 + 24)
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="12" fill="{bg}" stroke="{stroke}" stroke-width="1"/>'
        f'<text x="{x + w // 2}" y="{y + 16}" text-anchor="middle" fill="{fg}" font-size="11.5" font-weight="600" font-family="{_FONT}">{_e(text)}</text>'
    )


# ---------------------------------------------------------------------------
# Flagship 1: Worm Rider (5 bespoke illustrations)
# ---------------------------------------------------------------------------
def _worm_rider_svg(step: int, is_en: bool) -> tuple[str, str]:
    if step == 1:
        cap = "Step 1 Diagram: Locking low-angle desert sunlight, fog, and layered sine dunes in a static look-dev frame" if is_en else "图解第 1 步：用静态定妆帧锁定低角度夕阳、远景热雾与起伏沙丘层次"
        t_sun = "Low Sun (Directional)" if is_en else "低角度暖阳平行光"
        t_fog = "FogExp2 Warm Haze" if is_en else "暖色指数远景热雾"
        t_dune = "Sine-Wave Dunes (400×400)" if is_en else "正弦叠加起伏沙丘 (400×400)"
        t_cam = "OrbitControls + ACES ToneMap" if is_en else "自由环顾 + 电影色调映射"
        body = (
            f'<rect x="24" y="24" width="440" height="212" rx="10" fill="url(#desertSky)" stroke="#3a4c6e"/>'
            f'<circle cx="115" cy="92" r="28" fill="#ffd97d" opacity="0.95"/>'
            f'<circle cx="115" cy="92" r="46" fill="#ffb84d" opacity="0.22"/>'
            f'<line x1="145" y1="108" x2="290" y2="165" stroke="#ffd97d" stroke-width="2" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>'
            f'<path d="M24 185 Q120 135 220 172 T464 162 L464 236 L24 236 Z" fill="#a8642d" opacity="0.82"/>'
            f'<path d="M24 205 Q150 158 285 196 T464 188 L464 236 L24 236 Z" fill="#d9934c"/>'
            f'<rect x="24" y="138" width="440" height="32" fill="#e9a966" opacity="0.18"/>'
            f'<text x="40" y="52" fill="#fff2d6" font-size="12" font-weight="700" font-family="{_FONT}">{_e(t_sun)}</text>'
            f'<text x="310" y="152" fill="#fff6e0" font-size="11.5" font-family="{_FONT}">{_e(t_fog)}</text>'
            f'<text x="40" y="224" fill="#2c1708" font-size="12" font-weight="700" font-family="{_FONT}">{_e(t_dune)}</text>'
            + _box(492, 30, 242, 54, "look-frame-01.html", "Zero Gameplay · Lighting Only" if is_en else "零玩法干扰 · 专调光影", "#ffb84d")
            + _box(492, 102, 242, 54, "Three.js CDN", "No Bundler · Instant Preview" if is_en else "免打包 · npx serve 秒开", "#4cc2ff")
            + _box(492, 174, 242, 54, t_cam, "Lock Look Before Coding Game" if is_en else "先把电影感钉死再写玩法", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 2:
        cap = "Step 2 Diagram: Isolated lab.html turntable inspecting the 48-segment procedural sandworm" if is_en else "图解第 2 步：独立资产影棚 lab.html 与 48 节纯代码沙虫结构"
        segs = []
        for i in range(13):
            cx = 165 + i * 22
            rx = 12
            ry = max(14, 34 - i * 1.4)
            shade = "#c89558" if i % 2 == 0 else "#9a6c39"
            segs.append(f'<ellipse cx="{cx}" cy="138" rx="{rx}" ry="{ry:.1f}" fill="{shade}" stroke="#593a1a" stroke-width="1.5"/>')
        body = (
            f'<rect x="24" y="20" width="470" height="220" rx="10" fill="#0d1526" stroke="#2c3f63"/>'
            f'<rect x="38" y="32" width="230" height="24" rx="6" fill="#162238" stroke="#364e78"/>'
            f'<text x="50" y="48" fill="#8fd3ff" font-size="11.5" font-family="{_MONO}">lab.html?a=worm</text>'
            f'<ellipse cx="290" cy="186" rx="180" ry="18" fill="#1c2a44" stroke="#3c547d" stroke-dasharray="4 4"/>'
            + "".join(reversed(segs))
            + f'<ellipse cx="145" cy="138" rx="18" ry="34" fill="#3a1912" stroke="#d79b57" stroke-width="2.5"/>'
            + f'<ellipse cx="142" cy="138" rx="11" ry="22" fill="#190806" stroke="#e9c893" stroke-width="2" stroke-dasharray="3 3"/>'
            + f'<text x="86" y="92" fill="#ffd089" font-size="11.5" font-weight="700" font-family="{_FONT}">{_e("Toothed Maw" if is_en else "环形锯齿口器")}</text>'
            + f'<line x1="120" y1="98" x2="136" y2="112" stroke="#ffb84d" stroke-width="1.5" marker-end="url(#arrAmber)"/>'
            + f'<text x="290" y="88" fill="#cde9ff" font-size="11.5" font-family="{_FONT}">{_e("48 Tapered Procedural Rings (Zero .glb)" if is_en else "48 节渐变环片（0 外部 3D 模型）")}</text>'
            + _box(516, 32, 220, 56, "src/worm.js", "buildWormMesh() Straight Z" if is_en else "纯代码沿 Z 轴建直模型", "#ffb84d")
            + _box(516, 106, 220, 56, "castShadow = true", "Matte Roughness 0.88" if is_en else "哑光沙土粗糙材质 + 投影", "#4cc2ff")
            + _box(516, 180, 220, 56, "Isolated Look-Dev" if is_en else "隔离调光不相互干扰", "?a=worm | ?a=rock | ?a=truck", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 3:
        cap = "Step 3 Diagram: Trail-point spine follower (or GPU tSpine DataTexture) curving through dunes" if is_en else "图解第 3 步：沙虫沿历史轨迹点队列（进阶 GPU 脊柱纹理）钻沙贴地折弯"
        pts = [(75, 165), (120, 128), (170, 96), (225, 105), (275, 146), (330, 180), (385, 152), (430, 118)]
        circles = "".join(
            f'<circle cx="{x}" cy="{y}" r="{15 - idx * 0.7:.1f}" fill="{"#e5a45c" if idx == 0 else "#b67a3d"}" stroke="#4e2e12" stroke-width="1.5"/>'
            for idx, (x, y) in enumerate(pts)
        )
        body = (
            f'<rect x="24" y="22" width="466" height="216" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
            f'<path d="M24 148 Q135 110 250 150 T490 138 L490 238 L24 238 Z" fill="#8b5524" opacity="0.45"/>'
            f'<path d="M24 148 Q135 110 250 150 T490 138" fill="none" stroke="#ffb84d" stroke-width="2" stroke-dasharray="6 4"/>'
            f'<path d="M75 165 Q150 75 230 108 T335 182 T430 118" fill="none" stroke="#4cc2ff" stroke-width="3" opacity="0.7"/>'
            + circles
            + f'<text x="38" y="46" fill="#4cc2ff" font-size="12" font-weight="700" font-family="{_FONT}">{_e("200-Point Head Trail → 47 Segments Follow" if is_en else "记录头部 200 个轨迹点 → 47 节身体逐节贴合")}</text>'
            + f'<text x="36" y="222" fill="#ffd089" font-size="11.5" font-family="{_FONT}">{_e("getDuneHeight(x, z): Breach above or dive beneath sand" if is_en else "查 getDuneHeight(x, z)：自动贴地起伏或按 Space 潜沙")}</text>'
            + _box(510, 28, 226, 60, "A / D · W · Space", "Steer S-Curve & Breach" if is_en else "转向甩尾 · 加速 · 潜沙破沙", "#2ee6a6")
            + _box(510, 102, 226, 60, "Spring Chase Cam" if is_en else "弹性追尾第三人称相机", "Smooth Lerp Behind Head" if is_en else "平滑跟随沙虫背部上方", "#4cc2ff")
            + _box(510, 176, 226, 60, "Pro: wormrig.js", "tSpine + customDepthMaterial" if is_en else "进阶：GPU 折弯同步阴影材质", "#b794ff")
        )
        return _svg_wrap(cap, body), cap

    if step == 4:
        cap = "Step 4 Diagram: Fixed 120-particle dust pool, furrow ribbon, and FOV 60°→72° speed push" if is_en else "图解第 4 步：120 颗粒固定沙尘对象池 + 破沙丝带 + 相机 FOV 拉伸"
        puffs = [(210, 130, 16), (235, 114, 21), (264, 126, 18), (195, 146, 13), (288, 142, 15)]
        puff_svg = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#eab676" opacity="0.48"/>' for x, y, r in puffs)
        body = (
            f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
            f'<path d="M55 182 Q165 152 255 162 T435 174" fill="none" stroke="#5c3618" stroke-width="24" stroke-linecap="round" opacity="0.75"/>'
            f'<path d="M55 182 Q165 152 255 162 T435 174" fill="none" stroke="#c88442" stroke-width="3" stroke-dasharray="6 5"/>'
            + puff_svg
            + f'<ellipse cx="250" cy="145" rx="34" ry="16" fill="#d9944c" stroke="#5c3513" stroke-width="2"/>'
            + f'<text x="42" y="52" fill="#ffd089" font-size="12" font-weight="700" font-family="{_FONT}">{_e("120-Particle Object Pool (Zero new Mesh)" if is_en else "120 颗粒对象池循环复用（零 GC 掉帧）")}</text>'
            + f'<text x="42" y="216" fill="#d8b082" font-size="11.5" font-family="{_FONT}">{_e("Furrow Ribbon Illusion (No Expensive Terrain Sculpting)" if is_en else "破沙拖痕丝带（免去高耗能实时地形挖洞）")}</text>'
            + _box(492, 34, 242, 58, "FOV 60° → 72°", "Speed Rush Stretch" if is_en else "冲刺视野动态拉宽", "#4cc2ff")
            + _box(492, 108, 242, 58, "Micro Screen Shake" if is_en else "破沙微震反馈", "Decays Smoothly in 0.4s" if is_en else "破沙瞬间触发 0.4 秒衰减", "#ffb84d")
            + _box(492, 182, 242, 52, "150m Shadow Box" if is_en else "150m 跟随阴影盒", "Crisp 60fps Shadows" if is_en else "主角附近高精度阴影稳 60 帧", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    cap = "Step 5 Diagram: 68-line Web Audio soundscape filter graph driven by speed and depth" if is_en else "图解第 5 步：68 行零素材 Web Audio 三路滤波声场链路图"
    body = (
        _box(24, 92, 132, 64, "White Noise" if is_en else "循环白噪声", "AudioBuffer", "#4cc2ff")
        + '<line x1="156" y1="124" x2="196" y2="124" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
        + _box(200, 92, 126, 64, "Compressor", "Anti-Clip" if is_en else "动态防破音", "#b794ff")
        + '<line x1="326" y1="110" x2="376" y2="54" stroke="#ffb84d" stroke-width="2" marker-end="url(#arrAmber)"/>'
        + '<line x1="326" y1="124" x2="376" y2="124" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
        + '<line x1="326" y1="138" x2="376" y2="194" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
        + _box(382, 26, 178, 54, "85Hz LowPass", "Sub Rumble (depth)" if is_en else "地底闷雷轰鸣", "#ffb84d")
        + _box(382, 97, 178, 54, "2400Hz BandPass", "Sand Hiss (speed)" if is_en else "沙砾刮擦嘶嘶声", "#4cc2ff")
        + _box(382, 168, 178, 54, "38Hz Sub-Sine", "Deep Bass Drone" if is_en else "超低频影院铺底", "#2ee6a6")
        + '<line x1="560" y1="54" x2="604" y2="112" stroke="#ffb84d" stroke-width="1.8" marker-end="url(#arrAmber)"/>'
        + '<line x1="560" y1="124" x2="604" y2="124" stroke="#4cc2ff" stroke-width="1.8" marker-end="url(#arrCyan)"/>'
        + '<line x1="560" y1="194" x2="604" y2="136" stroke="#2ee6a6" stroke-width="1.8" marker-end="url(#arrMint)"/>'
        + _box(610, 82, 128, 84, "Audio Out" if is_en else "实时声场输出", "0 MP3 · 68 LOC", "#2ee6a6", "#0d2621")
        + _pill(24, 212, "Click Start → audioCtx.resume()" if is_en else "点击开始解锁 AudioContext", "#1a1833", "#b794ff", "#e4d4ff")
    )
    return _svg_wrap(cap, body), cap


# ---------------------------------------------------------------------------
# Flagship 2: Aether Engine (5 bespoke illustrations)
# ---------------------------------------------------------------------------
def _aether_svg(step: int, is_en: bool) -> tuple[str, str]:
    if step == 1:
        cap = "Step 1 Diagram: Naive 10,000 cube draw calls vs. hidden-face culled merged BufferGeometry" if is_en else "图解第 1 步：傻瓜式建 1 万个方块 vs 剔除隐藏面合并成 1 个区块网格"
        body = (
            f'<rect x="24" y="24" width="330" height="212" rx="10" fill="#1e1218" stroke="#ff6b8b"/>'
            f'<text x="189" y="50" text-anchor="middle" fill="#ff8ea8" font-size="13.5" font-weight="700" font-family="{_FONT}">{_e("Naive: 10,000 Separate Cubes (12 FPS)" if is_en else "踩坑做法：建 10,000 个独立方块（12 FPS）")}</text>'
            + "".join(
                f'<rect x="{84 + (i % 4) * 52}" y="{76 + (i // 4) * 48}" width="44" height="40" rx="4" fill="#3b1d29" stroke="#ff6b8b" stroke-width="1.5"/>'
                for i in range(8)
            )
            + f'<text x="189" y="212" text-anchor="middle" fill="#f3b8c6" font-size="12" font-family="{_FONT}">{_e("Draws hidden interior walls · 10k Draw Calls" if is_en else "每块 6 个面全画（含被挡住的内墙）· 极度卡顿")}</text>'
            + '<line x1="362" y1="130" x2="396" y2="130" stroke="#2ee6a6" stroke-width="2.5" marker-end="url(#arrMint)"/>'
            + f'<rect x="404" y="24" width="332" height="212" rx="10" fill="#0d221d" stroke="#2ee6a6"/>'
            + f'<text x="570" y="50" text-anchor="middle" fill="#4ff2bc" font-size="13.5" font-weight="700" font-family="{_FONT}">{_e("Chunk Mesher: Exposed Faces Only (60 FPS)" if is_en else "正确做法：隐藏面剔除 + 合并区块（60 FPS）")}</text>'
            + f'<rect x="466" y="76" width="208" height="92" rx="6" fill="#173e34" stroke="#2ee6a6" stroke-width="2.5"/>'
            + f'<line x1="518" y1="76" x2="518" y2="168" stroke="#2ee6a6" stroke-dasharray="4 4" opacity="0.35"/>'
            + f'<line x1="570" y1="76" x2="570" y2="168" stroke="#2ee6a6" stroke-dasharray="4 4" opacity="0.35"/>'
            + f'<line x1="622" y1="76" x2="622" y2="168" stroke="#2ee6a6" stroke-dasharray="4 4" opacity="0.35"/>'
            + f'<line x1="466" y1="122" x2="674" y2="122" stroke="#2ee6a6" stroke-dasharray="4 4" opacity="0.35"/>'
            + f'<text x="570" y="212" text-anchor="middle" fill="#a7f3d0" font-size="12" font-family="{_FONT}">{_e("1 Merged BufferGeometry · < 10 Draw Calls" if is_en else "只保留露在空气中的外表面 · 1 次绘制完成")}</text>'
        )
        return _svg_wrap(cap, body), cap

    if step == 2:
        cap = "Step 2 Diagram: TextureSynth.js turning a string seed into crisp PBR Albedo, Normal, and Roughness maps" if is_en else "图解第 2 步：零外部图片的 TextureSynth.js 程序化 PBR 三贴图生成流水线"
        pixels = []
        cols = ("#5c6b73", "#708089", "#4f5d64", "#81929c", "#62717a", "#788892")
        for r in range(4):
            for c in range(4):
                pixels.append(f'<rect x="{228 + c * 16}" y="{94 + r * 16}" width="16" height="16" fill="{cols[(r * 3 + c) % len(cols)]}"/>')
        body = (
            _box(24, 92, 146, 68, 'Seed("stone")', "Deterministic Hash" if is_en else "固定种子随机数", "#ffb84d")
            + '<line x1="170" y1="126" x2="210" y2="126" stroke="#ffb84d" stroke-width="2" marker-end="url(#arrAmber)"/>'
            + f'<rect x="216" y="64" width="128" height="124" rx="10" fill="#101a2e" stroke="#4cc2ff" stroke-width="1.5"/>'
            + f'<text x="280" y="84" text-anchor="middle" fill="#9adfff" font-size="11.5" font-weight="700" font-family="{_FONT}">{_e("64×64 HeightField" if is_en else "64×64 高度噪声")}</text>'
            + "".join(pixels)
            + f'<text x="280" y="178" text-anchor="middle" fill="#9fb2cf" font-size="10.5" font-family="{_MONO}">NearestFilter</text>'
            + '<line x1="344" y1="100" x2="412" y2="58" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
            + '<line x1="344" y1="126" x2="412" y2="126" stroke="#b794ff" stroke-width="2" marker-end="url(#arrViolet)"/>'
            + '<line x1="344" y1="152" x2="412" y2="194" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
            + _box(420, 28, 314, 56, "1. Albedo Color Map" if is_en else "1. 基础色贴图（Albedo）", "Crisp Pixel Grain · Zero Blurry Upscale" if is_en else "锐利体素颗粒感 · 不发糊", "#4cc2ff")
            + _box(420, 98, 314, 56, "2. Normal Map (Height Gradient)" if is_en else "2. 凹凸法线贴图（NormalMap）", "Auto-Derived Slopes for 3D Sunlight" if is_en else "由相邻像素高度差自动推导立体明暗", "#b794ff")
            + _box(420, 168, 314, 56, "3. Roughness & Cavity AO" if is_en else "3. 粗糙度与缝隙遮蔽（Roughness/AO）", "Darkens Crevices · Matte Stone vs Wet Wood" if is_en else "石缝自动压暗 · 区分哑光石面与反光面", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 3:
        cap = "Step 3 Diagram: First-person crosshair Raycaster hitting a voxel face to mine or place adjacent blocks" if is_en else "图解第 3 步：准星射线检测（Raycaster）实现左键挖方块、右键沿法线放方块"
        body = (
            f'<rect x="24" y="24" width="440" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
            + f'<circle cx="90" cy="130" r="18" fill="#172a45" stroke="#4cc2ff" stroke-width="2"/>'
            + f'<text x="90" y="135" text-anchor="middle" fill="#4cc2ff" font-size="16" font-weight="700" font-family="{_MONO}">+</text>'
            + f'<text x="90" y="166" text-anchor="middle" fill="#9fb2cf" font-size="11" font-family="{_FONT}">{_e("Camera Ray" if is_en else "准星射线")}</text>'
            + '<line x1="112" y1="130" x2="262" y2="130" stroke="#4cc2ff" stroke-width="2.5" stroke-dasharray="6 4" marker-end="url(#arrCyan)"/>'
            + f'<rect x="270" y="88" width="84" height="84" rx="6" fill="#2c445c" stroke="#ffb84d" stroke-width="2.5"/>'
            + f'<text x="312" y="128" text-anchor="middle" fill="#fff" font-size="12" font-weight="700" font-family="{_FONT}">{_e("Hit Block" if is_en else "命中方块")}</text>'
            + f'<text x="312" y="146" text-anchor="middle" fill="#ffd089" font-size="11" font-family="{_MONO}">(x, y, z)</text>'
            + '<line x1="270" y1="130" x2="205" y2="82" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
            + f'<rect x="176" y="42" width="110" height="34" rx="6" fill="#123229" stroke="#2ee6a6" stroke-dasharray="4 3"/>'
            + f'<text x="231" y="63" text-anchor="middle" fill="#a7f3d0" font-size="11" font-family="{_FONT}">{_e("Place: hit + normal" if is_en else "放置：命中格+法线")}</text>'
            + _box(488, 30, 248, 56, "Left Click → Mine" if is_en else "左键 → 挖掉当前方块", "Set voxel = 0 & Rebuild Chunk" if is_en else "坐标清零并即时重建区块网格", "#ff6b8b")
            + _box(488, 102, 248, 56, "Right Click → Place" if is_en else "右键 → 紧贴表面放方块", "hitPos + faceNormal = newBlock" if is_en else "沿命中面法线方向写入新方块", "#2ee6a6")
            + _box(488, 174, 248, 56, "AABB Collision Box" if is_en else "玩家 AABB 碰撞箱", "Prevents Clipping Walls/Floors" if is_en else "防穿墙、防掉出地面与踩台阶", "#4cc2ff")
        )
        return _svg_wrap(cap, body), cap

    if step == 4:
        cap = "Step 4 Diagram: Deferred HDR pipeline showing overlayScene drawn after TAA & clearDepth to stop clipping/ghosting" if is_en else "图解第 4 步：延迟 HDR 渲染链路 + 独立 overlayScene 根治武器穿墙与拖影"
        passes = [
            (24, "G-Buffer", "3-MRT", "#4cc2ff"),
            (142, "Lighting", "+ SSAO", "#ffb84d"),
            (260, "TAA", "16-Halton", "#4cc2ff"),
            (378, "overlayScene", "clearDepth!", "#b794ff"),
            (516, "Bloom", "Glow", "#ffb84d"),
            (634, "Tonemap", "ACES", "#2ee6a6"),
        ]
        els = []
        for idx, (x, t, s, c) in enumerate(passes):
            w = 114 if t == "overlayScene" else 96
            els.append(_box(x, 60, w, 72, t, s, c, "#1e1635" if t == "overlayScene" else "#0f192b"))
            if idx < len(passes) - 1:
                nx = passes[idx + 1][0]
                els.append(f'<line x1="{x + w}" y1="96" x2="{nx - 4}" y2="96" stroke="#85a4cc" stroke-width="2" marker-end="url(#arrCyan)"/>')
        note = (
            "Key Trick: Drawing first-person hands AFTER TAA and after renderer.clearDepth() prevents BOTH motion ghosting and wall clipping!"
            if is_en
            else "关键秘诀：把第一人称手持道具放在 TAA 之后并先执行 clearDepth() 叠加绘制，同时消灭「挥动残影」和「贴墙穿模」！"
        )
        body = (
            f'<text x="24" y="40" fill="#eef5ff" font-size="13" font-weight="700" font-family="{_FONT}">{_e("RenderPipeline.js Simplified Flow" if is_en else "RenderPipeline.js 精简渲染流水线")}</text>'
            + "".join(els)
            + f'<rect x="24" y="164" width="712" height="64" rx="10" fill="#17132b" stroke="#b794ff"/>'
            + f'<text x="380" y="201" text-anchor="middle" fill="#e4d4ff" font-size="12.5" font-weight="600" font-family="{_FONT}">{_e(note)}</text>'
        )
        return _svg_wrap(cap, body), cap

    cap = "Step 5 Diagram: Clean engine/ vs game/ split allowing one codebase to power both VoxelCraft and Reinos" if is_en else "图解第 5 步：src/engine/ 与 src/game/ 两层解耦架构（一套底座跑两款游戏）"
    body = (
        _box(74, 28, 270, 74, "src/games/voxelcraft/", "1st-Person Voxel Sandbox" if is_en else "第一人称体素沙盒（挖矿建造）", "#2ee6a6")
        + _box(416, 28, 270, 74, "src/games/reinos/", "Top-Down RTS Strategy" if is_en else "俯视角即时战略（复用同一底座）", "#ffb84d")
        + '<line x1="209" y1="102" x2="290" y2="146" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
        + '<line x1="551" y1="102" x2="470" y2="146" stroke="#ffb84d" stroke-width="2" marker-end="url(#arrAmber)"/>'
        + f'<rect x="44" y="150" width="672" height="86" rx="12" fill="#0f1d33" stroke="#4cc2ff" stroke-width="2"/>'
        + f'<text x="380" y="176" text-anchor="middle" fill="#4cc2ff" font-size="13.5" font-weight="700" font-family="{_FONT}">{_e("Reusable src/engine/ Foundation" if is_en else "可复用共享底座 src/engine/")}</text>'
        + _box(68, 188, 186, 36, "RenderPipeline", "", "#4cc2ff", "#0b1424")
        + _box(287, 188, 186, 36, "TextureSynth PBR", "", "#b794ff", "#0b1424")
        + _box(506, 188, 186, 36, "Web Audio + Worker", "", "#2ee6a6", "#0b1424")
    )
    return _svg_wrap(cap, body), cap


# ---------------------------------------------------------------------------
# Flagship 3: Tailfin (5 bespoke illustrations)
# ---------------------------------------------------------------------------
def _tailfin_svg(step: int, is_en: bool) -> tuple[str, str]:
    if step == 1:
        cap = "Step 1 Diagram: How a concise 7-line AGENTS.md guards every AI coding turn against scale and jitter bugs" if is_en else "图解第 1 步：根目录 7 行 AGENTS.md 质量红线如何管住 AI 不偷懒翻车"
        body = (
            _box(24, 40, 232, 180, "AGENTS.md (8 Lines)", "Real-World Scale · 60fps" if is_en else "比例 · 帧率 · 防重影红线", "#2ee6a6", "#0d221d")
            + '<line x1="256" y1="130" x2="302" y2="130" stroke="#2ee6a6" stroke-width="2.5" marker-end="url(#arrMint)"/>'
            + _box(308, 30, 200, 56, "1u = 1m Real Scale" if is_en else "1 单位 = 1 米真实比例", "Wing 12m · Peak 400m" if is_en else "翼展 12m · 山峰 400m", "#4cc2ff")
            + _box(308, 102, 200, 56, "Quaternion + deltaTime", "Zero Gimbal Lock" if is_en else "杜绝翻滚锁死与帧率漂移", "#b794ff")
            + _box(308, 174, 200, 56, "Zero Per-Frame GC" if is_en else "主循环零垃圾回收", "Steady 60fps Flight" if is_en else "杜绝飞行中规律卡顿", "#ffb84d")
            + '<line x1="508" y1="58" x2="554" y2="112" stroke="#4cc2ff" stroke-width="1.8" marker-end="url(#arrCyan)"/>'
            + '<line x1="508" y1="130" x2="554" y2="130" stroke="#b794ff" stroke-width="1.8" marker-end="url(#arrViolet)"/>'
            + '<line x1="508" y1="202" x2="554" y2="148" stroke="#ffb84d" stroke-width="1.8" marker-end="url(#arrAmber)"/>'
            + _box(560, 74, 176, 112, "AI Review Pass" if is_en else "AI 每次修改自检", "Catches Bugs Early" if is_en else "写完即按红线验收", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 2:
        cap = "Step 2 Diagram: Floating Origin treadmill keeping aircraft near (0,0,0) while shifting terrain backward" if is_en else "图解第 2 步：Floating Origin「浮动原点跑步机」原理，彻底根治大地图 32 位浮点抖动"
        body = (
            f'<rect x="24" y="24" width="440" height="212" rx="10" fill="url(#oceanSky)" stroke="#385782"/>'
            f'<polygon points="80,184 165,98 250,184" fill="#3a6351"/><polygon points="140,124 165,98 190,124" fill="#eef6ff"/>'
            f'<polygon points="210,184 315,88 415,184" fill="#2e5245"/><polygon points="282,118 315,88 348,118" fill="#eef6ff"/>'
            f'<rect x="24" y="184" width="440" height="52" fill="#113d63" opacity="0.88"/>'
            f'<polygon points="218,108 266,118 218,128 230,118" fill="#ffffff" stroke="#0b1a2e" stroke-width="1.5"/>'
            f'<circle cx="240" cy="118" r="24" fill="none" stroke="#2ee6a6" stroke-width="2" stroke-dasharray="4 3"/>'
            f'<text x="240" y="84" text-anchor="middle" fill="#a7f3d0" font-size="11.5" font-weight="700" font-family="{_FONT}">{_e("Plane Stays Near (0,0,0)" if is_en else "飞机永远留在高精原点 (0,0,0)")}</text>'
            + '<line x1="380" y1="208" x2="120" y2="208" stroke="#ffb84d" stroke-width="2.5" marker-end="url(#arrAmber)"/>'
            + f'<text x="250" y="226" text-anchor="middle" fill="#ffd089" font-size="11.5" font-weight="700" font-family="{_FONT}">{_e("Shift World & Clouds Backward (-Δ)" if is_en else "每飞出 5km，把整片地形与云层反向平移 -Δ")}</text>'
            + _box(488, 34, 248, 58, "32-bit Float Safe" if is_en else "告别大地图抖动", "0.0001m Precision Always" if is_en else "永远保持毫米级顶点精度", "#2ee6a6")
            + _box(488, 106, 248, 58, "src/plane.js", "Wings · Tail · Spinning Prop" if is_en else "机身 · 机翼 · 尾翼 · 旋转桨叶", "#4cc2ff")
            + _box(488, 178, 248, 54, "src/terrain.js", "1600m Island + Reflective Sea" if is_en else "1600m 噪声雪山岛屿 + 海面", "#ffb84d")
        )
        return _svg_wrap(cap, body), cap

    if step == 3:
        cap = "Step 3 Diagram: Quaternion local axes (Pitch, Roll → Banked Turn, Throttle) avoiding Euler Gimbal Lock" if is_en else "图解第 3 步：四元数三轴飞行物理（俯仰 + 滚转带偏航转弯），彻底告别万向节锁"
        body = (
            f'<rect x="24" y="24" width="430" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
            # Stylized top-down plane silhouette
            f'<polygon points="239,58 251,112 342,136 342,150 251,142 247,184 282,198 282,208 239,200 196,208 196,198 231,184 227,142 136,150 136,136 227,112" fill="#29486d" stroke="#7dd3fc" stroke-width="2"/>'
            # Roll arc
            f'<path d="M165 92 Q239 58 313 92" fill="none" stroke="#2ee6a6" stroke-width="2.5" marker-end="url(#arrMint)"/>'
            f'<text x="239" y="50" text-anchor="middle" fill="#2ee6a6" font-size="12" font-weight="700" font-family="{_FONT}">{_e("Roll (A / D) → Auto Banked Turn" if is_en else "滚转 (A/D) → 自动带出压坡转弯")}</text>'
            # Pitch arrow
            f'<line x1="94" y1="84" x2="94" y2="184" stroke="#ffb84d" stroke-width="2.5" marker-end="url(#arrAmber)"/>'
            f'<text x="88" y="204" text-anchor="middle" fill="#ffd089" font-size="11.5" font-weight="700" font-family="{_FONT}">{_e("Pitch (W/S)" if is_en else "俯仰 (W/S)")}</text>'
            # Throttle arrow
            f'<line x1="392" y1="186" x2="392" y2="82" stroke="#4cc2ff" stroke-width="2.5" marker-end="url(#arrCyan)"/>'
            f'<text x="392" y="204" text-anchor="middle" fill="#9adfff" font-size="11.5" font-weight="700" font-family="{_FONT}">{_e("Throttle" if is_en else "油门加速")}</text>'
            + _box(478, 30, 258, 60, "THREE.Quaternion", "Zero 90° Vertical Gimbal Lock" if is_en else "90° 垂直拉升翻筋斗永不卡死", "#b794ff")
            + _box(478, 104, 258, 60, "Climb Drag / Dive Boost" if is_en else "爬升掉速 · 俯冲加速", "Real Energy Feel (40–140 m/s)" if is_en else "自然能量感气动速度曲线", "#ffb84d")
            + _box(478, 178, 258, 54, "Spring Chase Camera" if is_en else "弹性追尾相机", "Smooth Lag + R-Key Reset" if is_en else "压坡延迟跟随 + 按 R 秒重生", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 4:
        cap = "Step 4 Diagram: 160–320m instanced cloud deck, airframe bounding sphere mist, and wingtip trails" if is_en else "图解第 4 步：高空 InstancedMesh 立体云海、机身防鬼影包围球与翼尖拉烟"
        clouds = (
            '<circle cx="155" cy="108" r="28" fill="#dce9f7" opacity="0.72"/>'
            '<circle cx="188" cy="96" r="34" fill="#eef6ff" opacity="0.82"/>'
            '<circle cx="222" cy="108" r="26" fill="#cddff2" opacity="0.74"/>'
            '<circle cx="345" cy="126" r="26" fill="#dce9f7" opacity="0.65"/>'
            '<circle cx="380" cy="116" r="32" fill="#eef6ff" opacity="0.78"/>'
            '<circle cx="412" cy="128" r="24" fill="#cddff2" opacity="0.68"/>'
        )
        body = (
            f'<rect x="24" y="24" width="445" height="212" rx="10" fill="url(#oceanSky)" stroke="#385782"/>'
            + f'<line x1="24" y1="74" x2="469" y2="74" stroke="#9adfff" stroke-dasharray="4 4" opacity="0.4"/>'
            + f'<line x1="24" y1="158" x2="469" y2="158" stroke="#9adfff" stroke-dasharray="4 4" opacity="0.4"/>'
            + f'<text x="36" y="66" fill="#cde9ff" font-size="11" font-family="{_MONO}">320m</text>'
            + f'<text x="36" y="152" fill="#cde9ff" font-size="11" font-family="{_MONO}">160m</text>'
            + clouds
            + '<path d="M90 124 Q190 122 276 116" fill="none" stroke="#ffffff" stroke-width="2" stroke-dasharray="5 3" opacity="0.85"/>'
            + '<polygon points="270,108 312,116 270,124 280,116" fill="#ffb84d" stroke="#182235" stroke-width="1.5"/>'
            + '<circle cx="288" cy="116" r="28" fill="none" stroke="#2ee6a6" stroke-width="2" stroke-dasharray="4 3"/>'
            + f'<text x="292" y="164" text-anchor="middle" fill="#a7f3d0" font-size="11" font-weight="700" font-family="{_FONT}">{_e("Bounding Sphere (Anti-Ghost)" if is_en else "机身包围球防机翼鬼影")}</text>'
            + _box(492, 30, 244, 58, "THREE.InstancedMesh", "60 Clouds in 1 Draw Call" if is_en else "60 朵云合并 1 次绘制稳 60 帧", "#4cc2ff")
            + _box(492, 102, 244, 58, "Proximity Cloud Mist" if is_en else "钻云动态白雾", "Thickens Inside Clouds" if is_en else "穿云朦胧 · 破云豁然开朗", "#2ee6a6")
            + _box(492, 174, 244, 58, "Wingtip Vapor Trails" if is_en else "高 G 转弯翼尖拉烟", "Dynamic Checkerboard (Pro)" if is_en else "进阶：超 100 万像素隔列采样", "#b794ff")
        )
        return _svg_wrap(cap, body), cap

    cap = "Step 5 Diagram: Translucent green aviation HUD (airspeed, artificial horizon, altitude) & Web Audio engine" if is_en else "图解第 5 步：航空 HUD 抬头显示（空速 / 人工地平线 / 高度）+ 空中光环与引擎音"
    body = (
        f'<rect x="24" y="22" width="460" height="216" rx="10" fill="#081318" stroke="#2ee6a6" stroke-width="1.6"/>'
        # Airspeed left tape
        f'<rect x="44" y="54" width="66" height="148" rx="6" fill="none" stroke="#2ee6a6" stroke-width="1.2"/>'
        f'<text x="77" y="46" text-anchor="middle" fill="#2ee6a6" font-size="11" font-family="{_MONO}">SPD KT</text>'
        f'<text x="77" y="134" text-anchor="middle" fill="#5ff7c0" font-size="18" font-weight="700" font-family="{_MONO}">118</text>'
        # Altitude right tape
        f'<rect x="398" y="54" width="66" height="148" rx="6" fill="none" stroke="#2ee6a6" stroke-width="1.2"/>'
        f'<text x="431" y="46" text-anchor="middle" fill="#2ee6a6" font-size="11" font-family="{_MONO}">ALT FT</text>'
        f'<text x="431" y="134" text-anchor="middle" fill="#5ff7c0" font-size="18" font-weight="700" font-family="{_MONO}">840</text>'
        # Artificial horizon center tilted
        f'<g transform="rotate(-14 254 128)">'
        f'<line x1="176" y1="128" x2="226" y2="128" stroke="#2ee6a6" stroke-width="2.5"/>'
        f'<line x1="282" y1="128" x2="332" y2="128" stroke="#2ee6a6" stroke-width="2.5"/>'
        f'<line x1="208" y1="98" x2="300" y2="98" stroke="#2ee6a6" stroke-width="1.3" stroke-dasharray="6 4"/>'
        f'<line x1="208" y1="158" x2="300" y2="158" stroke="#2ee6a6" stroke-width="1.3" stroke-dasharray="6 4"/>'
        f"</g>"
        f'<circle cx="254" cy="128" r="42" fill="none" stroke="#ffb84d" stroke-width="2.5" stroke-dasharray="8 4" opacity="0.8"/>'
        f'<text x="254" y="216" text-anchor="middle" fill="#a7f3d0" font-size="11.5" font-family="{_FONT}">{_e("Live Tilting Artificial Horizon + Glowing Sky Ring" if is_en else "随滚转倾斜的人工地平线 + 发光空中检查环")}</text>'
        + _box(506, 30, 230, 60, "SVG / Canvas HUD", "Zero DOM Reflow Overhead" if is_en else "轻量叠加层 · 不拖慢 3D 渲染", "#2ee6a6")
        + _box(506, 104, 230, 60, "10 Sky Rings" if is_en else "10 个空中穿环赛道", "Timed Valley & Cloud Course" if is_en else "穿梭山谷云海计时挑战", "#ffb84d")
        + _box(506, 178, 230, 54, "Web Audio Prop + Wind" if is_en else "螺旋桨 + 风声合成", "Pitch Follows Throttle" if is_en else "声调随油门和空速实时变化", "#4cc2ff")
    )
    return _svg_wrap(cap, body), cap


# ---------------------------------------------------------------------------
# Flagship 4: OpenFrontIO (5 bespoke illustrations)
# ---------------------------------------------------------------------------
def _openfrontio_svg(step: int, is_en: bool) -> tuple[str, str]:
    if step == 1:
        cap = "Step 1 Diagram: TerrainBytes.ts packing every world tile into 1 byte (Uint8Array) for instant ImageData blits" if is_en else "图解第 1 步：1 字节（Uint8Array）装下全部地形信息 + 256 项查表秒画 10 万格地图"
        bits = [
            ("bit 7", "Land" if is_en else "陆地", "#2ee6a6"),
            ("bit 6", "Coast" if is_en else "海岸", "#4cc2ff"),
            ("bit 5", "Ocean" if is_en else "深海", "#5b8def"),
            ("bit 4", "Elev", "#ffb84d"),
            ("bit 3", "Elev", "#ffb84d"),
            ("bit 2", "Elev", "#ffb84d"),
            ("bit 1", "Elev", "#ffb84d"),
            ("bit 0", "31=Mtn" if is_en else "31=高山", "#ff6b8b"),
        ]
        bit_boxes = "".join(
            f'<rect x="{28 + i * 88}" y="44" width="80" height="58" rx="8" fill="#0f1b2e" stroke="{c}" stroke-width="1.6"/>'
            f'<text x="{68 + i * 88}" y="66" text-anchor="middle" fill="{c}" font-size="11.5" font-weight="700" font-family="{_MONO}">{b}</text>'
            f'<text x="{68 + i * 88}" y="88" text-anchor="middle" fill="#dce7fa" font-size="11.5" font-family="{_FONT}">{_e(lbl)}</text>'
            for i, (b, lbl, c) in enumerate(bits)
        )
        body = (
            f'<text x="28" y="30" fill="#eef5ff" font-size="13" font-weight="700" font-family="{_FONT}">{_e("1 Tile = 1 Byte (Uint8Array) · 100,000 Tiles = Only 100 KB!" if is_en else "1 格地图 = 1 字节（Uint8Array）· 10 万格仅占 100 KB 内存！")}</text>'
            + bit_boxes
            + '<line x1="380" y1="104" x2="380" y2="146" stroke="#4cc2ff" stroke-width="2.5" marker-end="url(#arrCyan)"/>'
            + _box(28, 152, 218, 76, "KIND[256] LUT", "O(1) Lookup · Zero Branches" if is_en else "256 项查表 · 免位判断分支", "#b794ff")
            + '<line x1="246" y1="190" x2="274" y2="190" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
            + _box(280, 152, 218, 76, "Offscreen ImageData", "Write 100k RGBA Pixels Fast" if is_en else "整块写入 10 万像素极速贴图", "#4cc2ff")
            + '<line x1="498" y1="190" x2="526" y2="190" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
            + _box(532, 152, 200, 76, "60fps Pan & Zoom" if is_en else "60fps 丝滑滚轮缩放", "Cursor-Centered Camera" if is_en else "以光标为中心平滑缩放拖拽", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 2:
        cap = "Step 2 Diagram: Parallel Int16Array ownership grid with automatic dark border outline and centroid labels" if is_en else "图解第 2 步：Int16Array 领土归属数组 + 四邻比对画国境线 + 中心兵力标注"
        body = (
            f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#103457" stroke="#2c4e75"/>'
            # Stylized island blobs with sharp dark borders
            f'<path d="M72 150 Q92 64 195 66 Q245 70 250 132 Q242 192 156 196 Q82 194 72 150 Z" fill="#2b8be6" stroke="#08121f" stroke-width="4"/>'
            f'<path d="M250 132 Q256 64 358 68 Q432 82 426 146 Q414 202 320 198 Q256 194 250 132 Z" fill="#e6536c" stroke="#08121f" stroke-width="4"/>'
            f'<path d="M196 184 Q248 158 312 186 Q296 220 226 220 Z" fill="#e6a43c" stroke="#08121f" stroke-width="4"/>'
            f'<text x="162" y="128" text-anchor="middle" fill="#fff" font-size="13" font-weight="700" font-family="{_FONT}">{_e("Player (12.4k)" if is_en else "玩家首都 (12.4k)")}</text>'
            f'<text x="342" y="128" text-anchor="middle" fill="#fff" font-size="13" font-weight="700" font-family="{_FONT}">{_e("AI Red (9.8k)" if is_en else "AI 红国 (9.8k)")}</text>'
            f'<text x="255" y="205" text-anchor="middle" fill="#1f1305" font-size="11" font-weight="700" font-family="{_FONT}">AI #2</text>'
            + _box(492, 30, 244, 58, "Int16Array owner[]", "-1 Neutral · 0 You · 1..15 AI" if is_en else "-1 无主 · 0 玩家 · 1~15 AI", "#4cc2ff")
            + _box(492, 102, 244, 58, "Border Rule" if is_en else "国境线绘制公式", "owner[i] != neighbor → Dark" if is_en else "相邻 4 格归属不同即描深色边", "#ffb84d")
            + _box(492, 174, 244, 58, "Centroid Labels" if is_en else "国家重心文字标注", "Avg (x,y) + Clamped Min Scale" if is_en else "按领土中心算位置 + 缩放保底", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 3:
        cap = "Step 3 Diagram: Decoupling 10Hz frontier simulation ticks from 60fps Canvas/WebGL2 pan & zoom" if is_en else "图解第 3 步：10Hz 领土扩张模拟与 60fps 镜头渲染彻底解耦的双循环架构"
        body = (
            f'<rect x="24" y="24" width="712" height="92" rx="10" fill="#16142e" stroke="#b794ff" stroke-width="1.5"/>'
            f'<text x="42" y="48" fill="#d3b8ff" font-size="12.5" font-weight="700" font-family="{_FONT}">{_e("Simulation Lane · 10Hz (Every 100ms)" if is_en else "逻辑模拟通道 · 固定 10Hz（每 100ms 跑 1 步）")}</text>'
            + _box(42, 60, 194, 44, "S-Curve Troop Growth" if is_en else "按面积增长兵力", "", "#b794ff", "#0e0c1f")
            + '<line x1="236" y1="82" x2="268" y2="82" stroke="#b794ff" stroke-width="2" marker-end="url(#arrViolet)"/>'
            + _box(274, 60, 212, 44, "BFS Border Flood" if is_en else "边境队列沿陆地吞并", "", "#ffb84d", "#0e0c1f")
            + '<line x1="486" y1="82" x2="518" y2="82" stroke="#ffb84d" stroke-width="2" marker-end="url(#arrAmber)"/>'
            + _box(524, 60, 194, 44, "Mutate FrameData" if is_en else "原地复写 FrameData", "", "#2ee6a6", "#0e0c1f")
            + '<line x1="621" y1="104" x2="621" y2="144" stroke="#2ee6a6" stroke-width="2.5" marker-end="url(#arrMint)"/>'
            + f'<rect x="24" y="148" width="712" height="88" rx="10" fill="#0d1e2b" stroke="#4cc2ff" stroke-width="1.5"/>'
            + f'<text x="42" y="172" fill="#9adfff" font-size="12.5" font-weight="700" font-family="{_FONT}">{_e("Render Lane · 60fps (Every 16.6ms · Never Blocked by AI Logic)" if is_en else "渲染交互通道 · 独立 60fps（每 16.6ms 刷屏 · 绝不被模拟计算拖卡）")}</text>'
            + _box(42, 184, 310, 40, "Smooth Mouse Zoom & Drag" if is_en else "丝滑滚轮缩放与右键拖拽", "", "#4cc2ff", "#09131d")
            + _box(378, 184, 340, 40, "Draw Cached Map + Labels + Fronts" if is_en else "绘制缓存地图 + 国家文字 + 战线", "", "#2ee6a6", "#09131d")
        )
        return _svg_wrap(cap, body), cap

    if step == 4:
        cap = "Step 4 Diagram: Seeded Mulberry32 world generation, naval beachhead crossing, and troop commitment slider" if is_en else "图解第 4 步：固定种子地图复现 + 跨海运兵船登陆抢滩 + 派兵比例滑条"
        body = (
            f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#103457" stroke="#2c4e75"/>'
            f'<path d="M52 136 Q66 64 156 68 Q210 82 198 152 Q178 206 98 200 Q48 188 52 136 Z" fill="#2b8be6" stroke="#08121f" stroke-width="3"/>'
            f'<path d="M312 132 Q328 58 418 72 Q456 106 444 176 Q414 218 338 204 Q300 180 312 132 Z" fill="#e6536c" stroke="#08121f" stroke-width="3"/>'
            f'<circle cx="316" cy="134" r="14" fill="#2ee6a6" opacity="0.88" stroke="#08121f" stroke-width="2"/>'
            f'<path d="M196 130 Q254 112 302 132" fill="none" stroke="#ffffff" stroke-width="2.5" stroke-dasharray="6 4" marker-end="url(#arrMint)"/>'
            f'<polygon points="246,115 264,121 246,127" fill="#ffffff"/>'
            f'<text x="128" y="138" text-anchor="middle" fill="#fff" font-size="12" font-weight="700" font-family="{_FONT}">{_e("Your Coast" if is_en else "己方海岸")}</text>'
            f'<text x="386" y="138" text-anchor="middle" fill="#fff" font-size="12" font-weight="700" font-family="{_FONT}">{_e("Target Island" if is_en else "敌方海岛")}</text>'
            f'<text x="255" y="102" text-anchor="middle" fill="#e4f6ff" font-size="11.5" font-weight="700" font-family="{_FONT}">{_e("Naval Boat → Beachhead" if is_en else "运兵船渡海开辟滩头")}</text>'
            + _box(492, 30, 244, 56, "Mulberry32 Seed PRNG", "Same Seed = Identical Map" if is_en else "同种子百分百复现同张地图", "#b794ff")
            + _box(492, 102, 244, 56, "Troop Slider (10–90%)" if is_en else "派兵比例滑条 + 倍速", "1x / 2x / 4x Speed Toggle" if is_en else "1x / 2x / 4x 随时切换", "#ffb84d")
            + _box(492, 174, 244, 58, "Minimap + Top 5" if is_en else "缩略小地图 + 排行榜", "Conservative Strait Scaling" if is_en else "海峡与山隘清晰保留", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    cap = "Step 5 Diagram: Dirty-tick ImageData pixel cache & deterministic Intent→Turn→Worker lockstep architecture" if is_en else "图解第 5 步：脏标记缓存刷屏优化 + 服务器极简帧同步（Intent → Turn → Worker）"
    body = (
        _box(24, 34, 154, 78, "Player Action" if is_en else "玩家点击操作", "Tiny Binary Intent" if is_en else "极小二进制 Intent", "#4cc2ff")
        + '<line x1="178" y1="73" x2="210" y2="73" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
        + _box(216, 34, 154, 78, "Turn Relay" if is_en else "服务器打包广播", "Zero Sim Logic" if is_en else "只转发不跑逻辑", "#ffb84d")
        + '<line x1="370" y1="73" x2="402" y2="73" stroke="#ffb84d" stroke-width="2" marker-end="url(#arrAmber)"/>'
        + _box(408, 34, 154, 78, "Worker DetMath", "Bit-Identical 10Hz" if is_en else "确定性数学 10Hz", "#b794ff")
        + '<line x1="562" y1="73" x2="594" y2="73" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
        + _box(600, 34, 136, 78, "Dirty Cache" if is_en else "脏标记缓存", "Only Redraw Changes" if is_en else "有变才刷像素", "#2ee6a6")
        + f'<rect x="24" y="144" width="712" height="86" rx="10" fill="#0d221d" stroke="#2ee6a6"/>'
        + f'<text x="380" y="176" text-anchor="middle" fill="#4ff2bc" font-size="13" font-weight="700" font-family="{_FONT}">{_e("Result: 60fps Pan/Zoom + Procedural War Drums + Victory Modal at 80% Control" if is_en else "最终闭环：脏缓存稳 60fps + 纯代码战鼓音效 + 占领 80% 陆地弹出战报")}</text>'
        + f'<text x="380" y="204" text-anchor="middle" fill="#a7f3d0" font-size="12" font-family="{_FONT}">{_e("Single-player prototype runs 100% locally in browser — ready to share on GitHub Pages!" if is_en else "单机复刻版纯前端零后端即可运行，做完直接免费部署发给朋友玩！")}</text>'
    )
    return _svg_wrap(cap, body), cap


# ---------------------------------------------------------------------------
# Generic 5-Step Diagrams for ALL 33 Auto-Generated Open-Source Guides
# ---------------------------------------------------------------------------
def _generic_step_svg(step: int, raw_genre: str, is_3d: bool, is_en: bool) -> tuple[str, str]:
    stack = "Three.js / WebGL" if is_3d else "HTML5 Canvas 2D"
    if step == 1:
        cap = f"Step 1 Diagram: Dissecting the open-source repo's 4 core modules ({stack})" if is_en else f"图解第 1 步：克隆开源仓库后先找准这 4 块核心骨架（{stack}）"
        body = (
            _box(24, 92, 152, 72, "index.html", "Entry & Canvas" if is_en else "入口页与画布容器", "#4cc2ff")
            + '<line x1="176" y1="128" x2="210" y2="128" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
            + _box(216, 92, 158, 72, "Input Handler" if is_en else "输入监听模块", "Keys / Mouse / Touch" if is_en else "键盘 / 鼠标 / 触控", "#ffb84d")
            + '<line x1="374" y1="128" x2="408" y2="128" stroke="#ffb84d" stroke-width="2" marker-end="url(#arrAmber)"/>'
            + _box(414, 92, 152, 72, "Update Loop" if is_en else "主循环物理逻辑", "deltaTime ≤ 0.05s", "#b794ff")
            + '<line x1="566" y1="128" x2="600" y2="128" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
            + _box(606, 92, 130, 72, "Renderer" if is_en else "画面渲染层", stack, "#2ee6a6")
            + '<path d="M671 164 L671 214 L490 214 L490 170" fill="none" stroke="#2ee6a6" stroke-width="1.8" stroke-dasharray="5 4" marker-end="url(#arrMint)"/>'
            + f'<text x="580" y="232" text-anchor="middle" fill="#a7f3d0" font-size="11.5" font-family="{_MONO}">requestAnimationFrame (60fps)</text>'
            + _pill(24, 24, "git clone → npx serve . → F12 Inspect" if is_en else "先本地跑起来 → 按 F12 看清模块职责", "#142238", "#4cc2ff", "#cde9ff")
        )
        return _svg_wrap(cap, body), cap

    if step == 2:
        # Genre-specific stage visual!
        if raw_genre == "射击 FPS":
            cap = "Step 2 Diagram: Minimal FPS stage with Pointer Lock mouse look, WASD, and center raycast" if is_en else "图解第 2 步：FPS 最小舞台（鼠标锁屏瞄准 + WASD 移动 + 准星射线）"
            scene = (
                f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
                f'<line x1="24" y1="176" x2="469" y2="176" stroke="#35517a" stroke-width="1.5"/>'
                f'<circle cx="246" cy="118" r="24" fill="none" stroke="#2ee6a6" stroke-width="2"/>'
                f'<line x1="212" y1="118" x2="280" y2="118" stroke="#2ee6a6" stroke-width="1.5"/>'
                f'<line x1="246" y1="84" x2="246" y2="152" stroke="#2ee6a6" stroke-width="1.5"/>'
                f'<rect x="230" y="102" width="32" height="32" rx="4" fill="#ff6b8b" opacity="0.72"/>'
                f'<text x="246" y="206" text-anchor="middle" fill="#cde9ff" font-size="12" font-family="{_FONT}">{_e("Pointer Lock + Raycaster Hit Check" if is_en else "鼠标锁屏视角 + 中心准星射线命中检测")}</text>'
            )
        elif raw_genre == "竞速/物理":
            cap = "Step 2 Diagram: Minimal racing stage with track curve, drift physics, and spring follow camera" if is_en else "图解第 2 步：竞速物理最小舞台（赛道弯道 + 转向惯性 + 弹性追尾相机）"
            scene = (
                f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
                f'<path d="M52 204 Q165 162 248 118 T442 64" fill="none" stroke="#27364f" stroke-width="56" stroke-linecap="round"/>'
                f'<path d="M52 204 Q165 162 248 118 T442 64" fill="none" stroke="#ffb84d" stroke-width="2" stroke-dasharray="10 8"/>'
                f'<rect x="204" y="114" width="46" height="24" rx="6" transform="rotate(-26 227 126)" fill="#4cc2ff" stroke="#fff" stroke-width="1.5"/>'
                f'<text x="246" y="216" text-anchor="middle" fill="#cde9ff" font-size="12" font-family="{_FONT}">{_e("Acceleration · Drift Inertia · Spring Chase Cam" if is_en else "加速与漂移惯性 + 平滑弹性跟随相机")}</text>'
            )
        elif raw_genre == "动作/平台":
            cap = "Step 2 Diagram: Platformer stage showing jump arc, gravity, coyote time, and AABB collisions" if is_en else "图解第 2 步：平台动作最小舞台（抛物线跳跃 + 土狼时间 + 方块碰撞）"
            scene = (
                f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
                f'<rect x="52" y="176" width="120" height="24" rx="5" fill="#2b456b" stroke="#4cc2ff"/>'
                f'<rect x="278" y="144" width="146" height="24" rx="5" fill="#1b4d3e" stroke="#2ee6a6"/>'
                f'<rect x="132" y="146" width="28" height="28" rx="5" fill="#ffb84d"/>'
                f'<path d="M164 150 Q222 64 294 134" fill="none" stroke="#2ee6a6" stroke-width="2.5" stroke-dasharray="6 4" marker-end="url(#arrMint)"/>'
                f'<text x="246" y="220" text-anchor="middle" fill="#a7f3d0" font-size="12" font-family="{_FONT}">{_e("Jump Gravity · Coyote Time · Solid AABB Landings" if is_en else "重力抛物线 · 边缘宽容跳跃 · 稳固平台落地")}</text>'
            )
        elif raw_genre == "策略/模拟":
            cap = "Step 2 Diagram: Strategy/Sim grid map with pan/zoom camera and live resource economy bar" if is_en else "图解第 2 步：策略模拟最小舞台（网格地图缩放 + 资源数值面板）"
            grid = "".join(
                f'<rect x="{64 + (i % 6) * 58}" y="{64 + (i // 6) * 40}" width="52" height="34" rx="4" fill="{"#1a4236" if i in (7,8,13) else "#16243b"}" stroke="{"#2ee6a6" if i in (7,8,13) else "#2d4366"}"/>'
                for i in range(18)
            )
            scene = (
                f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
                + grid
                + f'<text x="246" y="216" text-anchor="middle" fill="#cde9ff" font-size="12" font-family="{_FONT}">{_e("Grid Coordinates · Pan/Zoom · Resource Tick" if is_en else "棋盘/地图坐标定位 + 拖拽缩放 + 资源产出")}</text>'
            )
        elif raw_genre == "益智/解谜":
            cap = "Step 2 Diagram: Clean puzzle board state matrix paired with Undo and Reset controls" if is_en else "图解第 2 步：益智解谜最小舞台（干净状态矩阵 + 一步撤销/重开）"
            cells = "".join(
                f'<rect x="{124 + (i % 4) * 60}" y="{50 + (i // 4) * 48}" width="52" height="40" rx="7" fill="{"#2c214a" if i % 3 == 0 else "#15253d"}" stroke="{"#b794ff" if i % 3 == 0 else "#4cc2ff"}"/>'
                for i in range(12)
            )
            scene = (
                f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
                + cells
                + f'<text x="246" y="216" text-anchor="middle" fill="#e4d4ff" font-size="12" font-family="{_FONT}">{_e("Deterministic Grid State · Undo Stack · Instant Reset" if is_en else "清晰棋盘二维状态 + 历史栈撤销 + 秒重开")}</text>'
            )
        else:
            cap = f"Step 2 Diagram: Minimal playable {stack} stage with lighting, camera, and placeholder player" if is_en else f"图解第 2 步：{stack} 最小可玩舞台（基础光照 + 视角相机 + 几何体主角）"
            scene = (
                f'<rect x="24" y="24" width="445" height="212" rx="10" fill="#0d1626" stroke="#2c3f63"/>'
                f'<polygon points="64,186 246,134 428,186 246,216" fill="#172c47" stroke="#4cc2ff" stroke-width="1.5"/>'
                f'<rect x="224" y="106" width="44" height="44" rx="6" fill="#2ee6a6" stroke="#fff" stroke-width="1.5"/>'
                f'<circle cx="110" cy="68" r="18" fill="#ffb84d"/>'
                f'<line x1="128" y1="80" x2="216" y2="116" stroke="#ffb84d" stroke-width="2" stroke-dasharray="5 4" marker-end="url(#arrAmber)"/>'
                f'<text x="246" y="226" text-anchor="middle" fill="#cde9ff" font-size="11.5" font-family="{_FONT}">{_e("Lit Ground + Player Proxy + Smooth Camera" if is_en else "纯几何体占位主角 + 清晰光照 + 顺滑操控")}</text>'
            )
        body = (
            scene
            + _box(492, 30, 244, 56, stack, "No External Assets Yet" if is_en else "先不用任何外部素材", "#4cc2ff")
            + _box(492, 102, 244, 56, "clamped deltaTime", "dt = Math.min(dt, 0.05)", "#b794ff")
            + _box(492, 174, 244, 58, "Verify 60fps First" if is_en else "先验收手感与 60 帧", "Zero Console Errors" if is_en else "确保 F12 控制台零报错", "#2ee6a6")
        )
        return _svg_wrap(cap, body), cap

    if step == 3:
        cap = "Step 3 Diagram: Core gameplay loop wired to a centralized top-level CONFIG tuning block" if is_en else "图解第 3 步：核心玩法闭环 + 文件顶部统一 CONFIG 手感调参区"
        body = (
            _box(24, 30, 224, 198, "CONFIG = { ... }", "speed · gravity · cooldown" if is_en else "速度 · 重力 · 刷新频率", "#ffb84d", "#1f190f")
            + '<line x1="248" y1="128" x2="288" y2="128" stroke="#ffb84d" stroke-width="2.5" marker-end="url(#arrAmber)"/>'
            + _box(294, 34, 194, 54, "1. Spawn & Rules" if is_en else "1. 生成挑战与规则", "Obstacles / Enemies / Goals" if is_en else "障碍 / 敌人 / 任务目标", "#4cc2ff")
            + '<line x1="391" y1="88" x2="391" y2="108" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
            + _box(294, 114, 194, 54, "2. Collision & Score" if is_en else "2. 碰撞判定与得分", "Hit Feedback / Damage" if is_en else "命中反馈 / 扣血加分", "#b794ff")
            + '<line x1="391" y1="168" x2="391" y2="188" stroke="#b794ff" stroke-width="2" marker-end="url(#arrViolet)"/>'
            + _box(294, 192, 194, 44, "3. Win / Game Over" if is_en else "3. 胜负结算与重开", "", "#2ee6a6")
            + _box(518, 66, 218, 126, "Tune Feel Fast" if is_en else "改参数立刻换手感", "Tweak Numbers Only — Never Rewrite Rendering" if is_en else "只调顶部数字，绝不误伤渲染代码", "#2ee6a6", "#0d221d")
            + '<line x1="488" y1="140" x2="514" y2="140" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
        )
        return _svg_wrap(cap, body), cap

    if step == 4:
        cap = "Step 4 Diagram: Upgrading visual contrast, HUD overlay, and zero-asset Web Audio synthesis" if is_en else "图解第 4 步：画面对比度光影升级 + HUD 界面 + 零素材 Web Audio 音效合成"
        body = (
            _box(24, 34, 214, 86, "Visual Polish" if is_en else "光影与反馈拉满", "Contrast · Fog · Particles" if is_en else "明暗对比 · 雾效 · 命中粒子", "#ffb84d")
            + _box(24, 140, 214, 86, "Start + R Restart" if is_en else "开始界面 + R 秒重开", "Score / HP / Timer HUD" if is_en else "清爽 HUD 计分与血条", "#4cc2ff")
            + '<line x1="238" y1="183" x2="280" y2="148" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
            + f'<rect x="286" y="34" width="450" height="192" rx="12" fill="#13162c" stroke="#b794ff" stroke-width="1.6"/>'
            + f'<text x="511" y="62" text-anchor="middle" fill="#d8c2ff" font-size="13.5" font-weight="700" font-family="{_FONT}">{_e("Built-in Browser Web Audio API (Zero MP3 Files)" if is_en else "浏览器原生 Web Audio 合成链（无需找 MP3 音效）")}</text>'
            + _box(308, 86, 120, 56, "Osc / Noise" if is_en else "波形/噪声源", "Sine · Saw · Noise", "#b794ff", "#0d0f20")
            + '<line x1="428" y1="114" x2="454" y2="114" stroke="#b794ff" stroke-width="2" marker-end="url(#arrViolet)"/>'
            + _box(460, 86, 114, 56, "Filter + Gain" if is_en else "滤波 + 包络", "ADSR Decay", "#4cc2ff", "#0d0f20")
            + '<line x1="574" y1="114" x2="600" y2="114" stroke="#2ee6a6" stroke-width="2" marker-end="url(#arrMint)"/>'
            + _box(606, 86, 108, 56, "Speaker" if is_en else "即时播放", "0 KB Audio", "#2ee6a6", "#0d0f20")
            + _pill(344, 174, "Unlock on 1st Click: audioCtx.resume()" if is_en else "记得在点击开始按钮时调用 audioCtx.resume()", "#1d1838", "#b794ff", "#e9dcff")
        )
        return _svg_wrap(cap, body), cap

    cap = "Step 5 Diagram: Pre-release performance audit (object pool, resize guard) and free web publishing" if is_en else "图解第 5 步：发布前性能体检（对象池防掉帧 + 缩放适配）→ 免费部署上线"
    body = (
        _box(24, 34, 214, 56, "1. Reuse Object Pools" if is_en else "1. 循环复用对象池", "Zero per-frame new Mesh()" if is_en else "消灭主循环重复创建对象", "#ffb84d")
        + _box(24, 104, 214, 56, "2. Window Resize Guard" if is_en else "2. 窗口缩放自适应", "Update Aspect & Renderer" if is_en else "拖动缩放画面永不变形", "#4cc2ff")
        + _box(24, 174, 214, 56, "3. Clean Restart Audit" if is_en else "3. 连续重开防残留", "Clear Timers & Entities" if is_en else "清空定时器/粒子/分数", "#b794ff")
        + '<line x1="238" y1="62" x2="294" y2="118" stroke="#ffb84d" stroke-width="2" marker-end="url(#arrAmber)"/>'
        + '<line x1="238" y1="132" x2="294" y2="132" stroke="#4cc2ff" stroke-width="2" marker-end="url(#arrCyan)"/>'
        + '<line x1="238" y1="202" x2="294" y2="146" stroke="#b794ff" stroke-width="2" marker-end="url(#arrViolet)"/>'
        + _box(300, 82, 186, 100, "git push / Upload" if is_en else "一键部署上线", "GitHub / Cloudflare Pages" if is_en else "免费静态托管（0 服务器费）", "#2ee6a6", "#0d221d")
        + '<line x1="486" y1="132" x2="526" y2="132" stroke="#2ee6a6" stroke-width="2.5" marker-end="url(#arrMint)"/>'
        + _box(532, 82, 204, 100, "Live Playable URL!" if is_en else "生成专属在线试玩链接", "Share With Friends Anywhere" if is_en else "发给朋友点开浏览器即玩", "#4cc2ff", "#102138")
    )
    return _svg_wrap(cap, body), cap


def _namespace_svg_ids(svg: str, prefix: str) -> str:
    """Scope internal SVG gradient/marker IDs so multiple inline SVGs on one page never collide."""
    for base in ("bgGrad", "desertSky", "oceanSky", "arrCyan", "arrMint", "arrAmber", "arrViolet"):
        svg = svg.replace(f'id="{base}"', f'id="{prefix}{base}"')
        svg = svg.replace(f"url(#{base})", f"url(#{prefix}{base})")
    return svg


def render_step_diagram_svg(
    game_id: str,
    step_idx: int,
    raw_genre: str = "其他",
    is_3d: bool = True,
    is_en: bool = False,
) -> tuple[str, str]:
    """Return (svg_markup, caption) for a tutorial step (1-indexed)."""
    gid = str(game_id or "").strip().lower()
    idx = max(1, min(5, int(step_idx)))
    if gid == "worm-rider":
        svg, cap = _worm_rider_svg(idx, is_en)
    elif gid == "a-one-shot-browser-game-with-no-libraries":
        svg, cap = _aether_svg(idx, is_en)
    elif gid == "tailfin-an-open-source-flight-sim-for-the-browse":
        svg, cap = _tailfin_svg(idx, is_en)
    elif gid == "openfrontio":
        svg, cap = _openfrontio_svg(idx, is_en)
    else:
        svg, cap = _generic_step_svg(idx, raw_genre, is_3d, is_en)
    prefix = f"s{idx}_{'e' if is_en else 'z'}_"
    return _namespace_svg_ids(svg, prefix), cap


def extract_guide_keyframes(
    mp4_path: Path,
    out_dir: Path,
    game_id: str,
    fractions: tuple[float, ...] = (0.15, 0.50, 0.82),
) -> list[str]:
    """Extract 3 crisp real-gameplay WebP keyframes from an existing HD MP4 preview."""
    if not mp4_path.exists():
        return []
    out_dir.mkdir(parents=True, exist_ok=True)
    # Probe duration via ffprobe
    try:
        r = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(mp4_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        )
        dur = max(1.0, float((r.stdout or "3.0").strip()))
    except Exception:
        dur = 3.0

    rel_paths: list[str] = []
    for idx, frac in enumerate(fractions, 1):
        ts = max(0.1, min(dur - 0.15, dur * frac))
        dst = out_dir / f"{game_id}_f{idx}.webp"
        if not dst.exists() or dst.stat().st_size < 1000:
            try:
                subprocess.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-ss",
                        f"{ts:.2f}",
                        "-i",
                        str(mp4_path),
                        "-frames:v",
                        "1",
                        "-vf",
                        "scale=640:-2",
                        "-c:v",
                        "libwebp",
                        "-q:v",
                        "78",
                        str(dst),
                    ],
                    capture_output=True,
                    timeout=15,
                    check=True,
                )
            except Exception:
                continue
        if dst.exists() and dst.stat().st_size >= 1000:
            rel_paths.append(f"assets/media/guides/{game_id}_f{idx}.webp")
    return rel_paths
