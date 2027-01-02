"""Generate 60 bilingual (zh/en) 800x324 step-by-step SVG diagrams for the Top 6 flagship games."""
from __future__ import annotations

import math
from html import escape
from pathlib import Path

FONT = "Segoe UI,Microsoft YaHei,sans-serif"
BG = "#0d1729"
PANEL = "#121f36"
CYAN = "#4de1cd"
GOLD = "#ffcf66"
VIOLET = "#aea2ff"
CORAL = "#ff7a7a"
TEXT = "#eaf2ff"
MUTED = "#9ab0cc"


def _card(tag: str, step: int, title: str, bullets: list[tuple[str, str]], art: str) -> str:
    b_svg = []
    for idx, (color, label) in enumerate(bullets[:3]):
        cy = 151 + idx * 54
        b_svg.append(
            f'<circle cx="415" cy="{cy}" r="5" fill="{color}"/>'
            f'<text x="433" y="{cy + 7}" fill="{TEXT}" font-size="18" font-weight="500" '
            f'text-anchor="start" font-family="{FONT}">{escape(label)}</text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 324" width="800" height="324" role="img">'
        f'<title>{escape(title)}</title>'
        f'<rect width="800" height="324" rx="18" fill="{BG}"/>'
        f'<rect x="18" y="16" width="358" height="292" rx="12" fill="{PANEL}"/>'
        f'<text x="404" y="54" fill="{CYAN}" font-size="15.5" font-weight="700" '
        f'text-anchor="start" font-family="{FONT}">{escape(tag)}    /    0{step}    /    05</text>'
        f'<text x="404" y="101" fill="{TEXT}" font-size="23.5" font-weight="700" '
        f'text-anchor="start" font-family="{FONT}">{escape(title)}</text>'
        f'{"".join(b_svg)}{art}</svg>'
    )


def _hex_pts(cx: float, cy: float, r: float) -> str:
    pts = []
    for i in range(6):
        ang = math.radians(60 * i - 30)
        pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
    return " ".join(pts)


def _usaciv_art(step: int) -> str:
    # Axial hex grid (4x3)
    hexes = []
    r = 28
    dx = r * math.sqrt(3)
    dy = r * 1.5
    for row in range(3):
        for col in range(4):
            cx = 92 + col * dx + (dx / 2 if row % 2 else 0)
            cy = 104 + row * dy
            fill = "#1c3354"
            stroke = "#3f628f"
            if step >= 2:
                if (row, col) in ((0, 1), (1, 1), (1, 2)):
                    fill = "#245c6b"
                elif (row, col) in ((2, 0), (2, 1)):
                    fill = "#4f4a28"
            if step >= 3 and (row, col) == (1, 1):
                stroke = "#ffcf66"
                fill = "#336b7a"
            if step >= 4 and (row, col) in ((1, 1), (1, 2), (0, 2)):
                stroke = "#4de1cd"
            hexes.append(f'<polygon points="{_hex_pts(cx, cy, r - 2)}" fill="{fill}" stroke="{stroke}" stroke-width="2.2"/>')
            if step == 1:
                hexes.append(f'<text x="{cx:.1f}" y="{cy + 4:.1f}" fill="{MUTED}" font-size="11" text-anchor="middle" font-family="{FONT}">{col},{row}</text>')
            elif step == 2 and (row, col) == (1, 1):
                hexes.append(f'<text x="{cx:.1f}" y="{cy + 4:.1f}" fill="{GOLD}" font-size="12" font-weight="700" text-anchor="middle" font-family="{FONT}">GDP</text>')
            elif step >= 3 and (row, col) == (1, 1):
                hexes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="{GOLD}"/>')
    extra = ""
    if step == 3:
        extra = f'<rect x="64" y="256" width="266" height="30" rx="6" fill="#1d304e"/><text x="197" y="276" fill="{GOLD}" font-size="13" font-weight="700" text-anchor="middle" font-family="{FONT}">CLICK HEX (1,1): POP 820K · +4 PWR</text>'
    elif step == 4:
        extra = f'<path d="M165 146 L214 146 L238 104" fill="none" stroke="{CYAN}" stroke-width="4" stroke-linecap="round"/><text x="197" y="274" fill="{CYAN}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">SUPPLY LINE: PORT -> CITY</text>'
    elif step == 5:
        extra = f'<rect x="58" y="252" width="278" height="36" rx="8" fill="#1d304e" stroke="{VIOLET}" stroke-width="2"/><text x="197" y="275" fill="{VIOLET}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">TURN +1 -> +12 GOLD / +6 ENERGY</text>'
    return "".join(hexes) + extra


def _salmon_art(step: int) -> str:
    # River channel + sashimi slice + logs/rocks
    bg = '<rect x="44" y="64" width="306" height="196" rx="14" fill="#12304c"/><path d="M56 112 Q120 96 184 112 T338 112" fill="none" stroke="#2c6b96" stroke-width="3"/><path d="M56 212 Q120 196 184 212 T338 212" fill="none" stroke="#2c6b96" stroke-width="3"/>'
    sashimi = '<ellipse cx="122" cy="162" rx="28" ry="14" fill="#ff8466" stroke="#fff0e8" stroke-width="2"/><path d="M108 152 L114 172 M122 150 L128 174 M136 152 L142 172" stroke="#ffe1d4" stroke-width="2.5"/>'
    if step == 1:
        return bg + sashimi + f'<path d="M296 162 H234 M242 154 L232 162 L242 170" fill="none" stroke="{CYAN}" stroke-width="3.5" stroke-linecap="round"/><text x="197" y="286" fill="{CYAN}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">CURRENT DRIFT + WASD SWIM</text>'
    if step == 2:
        return bg + '<rect x="214" y="82" width="28" height="160" rx="10" fill="#7c5438" stroke="#c89a74" stroke-width="2"/>' + sashimi + f'<path d="M154 162 H260" stroke="{VIOLET}" stroke-width="3" stroke-dasharray="6 5"/><text x="197" y="54" fill="{VIOLET}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">HOLD S: DIVE UNDER LOG</text>'
    if step == 3:
        return bg + '<circle cx="228" cy="162" r="24" fill="#647892" stroke="#9eb2cc" stroke-width="2"/>' + sashimi + f'<path d="M148 154 Q228 72 308 154" fill="none" stroke="{GOLD}" stroke-width="3.5" stroke-dasharray="6 5"/><text x="197" y="54" fill="{GOLD}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">SPACE: LEAP OVER ROCK</text>'
    if step == 4:
        return bg + '<rect x="192" y="106" width="110" height="44" rx="10" fill="#4de1cd" fill-opacity="0.22" stroke="#4de1cd" stroke-width="2"/>' + sashimi + f'<path d="M210 128 H284 M276 121 L286 128 L276 135" fill="none" stroke="{CYAN}" stroke-width="3.5"/><text x="197" y="284" fill="{CYAN}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">RAPIDS BOOST ZONE: 1.8x SPEED</text>'
    return bg + sashimi + f'<rect x="76" y="250" width="242" height="34" rx="8" fill="#1d304e" stroke="{GOLD}" stroke-width="2"/><text x="197" y="272" fill="{GOLD}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">UPSTREAM: 320m · COMBO x4</text>'


def _starry_art(step: int) -> str:
    sky = '<rect x="34" y="34" width="326" height="256" rx="10" fill="#0f2042"/>'
    swirls = '<circle cx="116" cy="96" r="24" fill="none" stroke="#ffcf66" stroke-width="3" stroke-dasharray="10 6"/><circle cx="116" cy="96" r="12" fill="none" stroke="#4de1cd" stroke-width="2.5" stroke-dasharray="6 4"/><circle cx="272" cy="84" r="28" fill="none" stroke="#ffcf66" stroke-width="3" stroke-dasharray="12 6"/>'
    hill = '<path d="M34 236 Q120 170 198 214 T360 194 L360 290 L34 290 Z" fill="#1c3560" stroke="#4de1cd" stroke-width="2.5"/>'
    bike = '<circle cx="132" cy="190" r="12" fill="none" stroke="#ffcf66" stroke-width="3"/><circle cx="166" cy="194" r="12" fill="none" stroke="#ffcf66" stroke-width="3"/><path d="M132 190 L149 174 L166 194" fill="none" stroke="#eaf2ff" stroke-width="3"/>'
    if step == 1:
        return sky + hill + f'<text x="197" y="106" fill="{CYAN}" font-size="15" font-weight="700" text-anchor="middle" font-family="{FONT}">y = sin(x*0.012)*42 + sin(x*0.03)*16</text>'
    if step == 2:
        return sky + hill + bike + f'<path d="M150 162 L188 152" stroke="{GOLD}" stroke-width="3" stroke-linecap="round"/><text x="197" y="74" fill="{GOLD}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">SLOPE TANGENT + GRAVITY</text>'
    if step == 3:
        return sky + swirls + hill + bike + f'<text x="197" y="150" fill="{GOLD}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">FLOW-FIELD BRUSH STROKES</text>'
    if step == 4:
        return sky + swirls + hill + '<circle cx="242" cy="134" r="10" fill="#ffcf66"/>' + f'<path d="M148 186 Q196 104 242 134" fill="none" stroke="{VIOLET}" stroke-width="3.5" stroke-dasharray="6 5"/><text x="197" y="274" fill="{VIOLET}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">LAUNCH OFF CREST -> COLLECT STARS</text>'
    return sky + swirls + hill + bike + f'<rect x="74" y="248" width="246" height="32" rx="8" fill="#1d304e" stroke="{CYAN}" stroke-width="2"/><text x="197" y="269" fill="{CYAN}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">3-LAYER PARALLAX · 60 FPS</text>'


def _aftershock_art(step: int) -> str:
    ground = '<line x1="42" y1="258" x2="352" y2="258" stroke="#45658e" stroke-width="3"/>'
    if step == 1:
        b = []
        for r in range(4):
            for c in range(4):
                b.append(f'<rect x="{118 + c*38}" y="{222 - r*34}" width="34" height="30" rx="4" fill="#2c5982" stroke="#4de1cd" stroke-width="1.8"/>')
        return ground + "".join(b) + f'<text x="197" y="72" fill="{CYAN}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">STACKED RIGID BLOCKS (vx, vy)</text>'
    if step == 2:
        return (
            ground
            + '<circle cx="197" cy="168" r="58" fill="#ff7a7a" fill-opacity="0.18" stroke="#ff7a7a" stroke-width="2.5" stroke-dasharray="6 4"/>'
            + '<circle cx="197" cy="168" r="14" fill="#ffcf66"/>'
            + '<path d="M197 148 V116 M217 168 H249 M177 168 H145 M211 154 L234 131 M183 154 L160 131" stroke="#ffcf66" stroke-width="3" stroke-linecap="round"/>'
            + f'<text x="197" y="72" fill="{CORAL}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">IMPULSE = F / (1 + dist)</text>'
        )
    if step == 3:
        return (
            ground
            + '<rect x="104" y="182" width="42" height="32" rx="4" fill="#2c5982" transform="rotate(-18 125 198)"/>'
            + '<rect x="184" y="128" width="42" height="32" rx="4" fill="#ffcf66" transform="rotate(24 205 144)"/>'
            + '<rect x="248" y="188" width="42" height="32" rx="4" fill="#aea2ff" transform="rotate(35 269 204)"/>'
            + f'<text x="197" y="72" fill="{GOLD}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">JOINT BREAK THRESHOLD</text>'
        )
    if step == 4:
        # Capsize tilting ship hull
        return (
            '<rect x="36" y="204" width="322" height="72" rx="8" fill="#133352"/>'
            '<g transform="rotate(19 197 196)">'
            '<polygon points="82,198 312,198 292,232 102,232" fill="#3a6b94" stroke="#4de1cd" stroke-width="2.5"/>'
            '<rect x="132" y="154" width="130" height="42" rx="4" fill="#5e87ad"/>'
            '</g>'
            + f'<text x="197" y="72" fill="{CYAN}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">CAPSIZE: TILT GRAVITY VECTOR</text>'
        )
    return (
        ground
        + '<circle cx="136" cy="182" r="7" fill="#ffcf66"/><circle cx="176" cy="144" r="5" fill="#ff7a7a"/><circle cx="232" cy="166" r="8" fill="#4de1cd"/><circle cx="268" cy="134" r="6" fill="#aea2ff"/>'
        + f'<rect x="74" y="204" width="246" height="38" rx="8" fill="#1d304e" stroke="{GOLD}" stroke-width="2"/>'
        + f'<text x="197" y="228" fill="{GOLD}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">DESTRUCTION: 84% · 120 DEBRIS</text>'
    )


def _prince_art(step: int) -> str:
    planet = '<circle cx="197" cy="176" r="68" fill="#21466e" stroke="#4de1cd" stroke-width="3"/>'
    if step == 1:
        return planet + '<circle cx="197" cy="96" r="10" fill="#ffcf66"/>' + f'<line x1="197" y1="106" x2="197" y2="176" stroke="{GOLD}" stroke-width="2.5" stroke-dasharray="5 4"/><text x="197" y="54" fill="{GOLD}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">GRAVITY TOWARD PLANET CENTER</text>'
    if step == 2:
        return planet + '<g transform="rotate(48 197 176)"><rect x="191" y="88" width="12" height="20" rx="3" fill="#ffcf66"/><line x1="197" y1="108" x2="197" y2="176" stroke="#4de1cd" stroke-width="2" stroke-dasharray="4 4"/></g>' + f'<text x="197" y="54" fill="{CYAN}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">WALK 360° BY ANGLE THETA</text>'
    if step == 3:
        return planet + '<circle cx="197" cy="96" r="8" fill="#ff7a7a"/><circle cx="272" cy="176" r="8" fill="#4de1cd"/><circle cx="122" cy="176" r="8" fill="#aea2ff"/>' + f'<text x="197" y="54" fill="{CORAL}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">PROPS ALIGNED TO SURFACE NORMAL</text>'
    if step == 4:
        return (
            '<circle cx="118" cy="196" r="46" fill="#21466e" stroke="#4de1cd" stroke-width="2.5"/>'
            '<circle cx="276" cy="128" r="42" fill="#3a2f66" stroke="#aea2ff" stroke-width="2.5"/>'
            '<path d="M150 162 Q196 100 242 126" fill="none" stroke="#ffcf66" stroke-width="3.5" stroke-dasharray="6 5"/>'
            + f'<text x="197" y="274" fill="{GOLD}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">SWITCH NEAREST PLANET IN MID-AIR</text>'
        )
    return planet + '<rect x="76" y="46" width="242" height="44" rx="10" fill="#1d304e" stroke="#ffcf66" stroke-width="2"/>' + f'<text x="197" y="73" fill="{GOLD}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">E: "WATER THE ROSE" (3/3)</text>'


def _saltline_art(step: int) -> str:
    if step == 1:
        # 2D map + raycast fan
        return (
            '<rect x="58" y="64" width="278" height="196" rx="8" fill="#172742" stroke="#45658e" stroke-width="2"/>'
            '<rect x="220" y="98" width="54" height="54" rx="4" fill="#5e728e"/>'
            '<circle cx="114" cy="186" r="10" fill="#4de1cd"/>'
            '<path d="M114 186 L220 112 M114 186 L220 144 M114 186 L286 186 M114 186 L256 232" stroke="#ffcf66" stroke-width="2" stroke-dasharray="5 4"/>'
            + f'<text x="197" y="284" fill="{CYAN}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">FIRST-PERSON RAYCAST ARENA</text>'
        )
    if step == 2:
        # Crosshair + hitscan ray
        return (
            '<rect x="58" y="64" width="278" height="196" rx="8" fill="#172742"/>'
            '<circle cx="197" cy="162" r="24" fill="none" stroke="#4de1cd" stroke-width="2.5"/>'
            '<line x1="163" y1="162" x2="231" y2="162" stroke="#4de1cd" stroke-width="2"/>'
            '<line x1="197" y1="128" x2="197" y2="196" stroke="#4de1cd" stroke-width="2"/>'
            '<circle cx="197" cy="162" r="6" fill="#ff5e6c"/>'
            + f'<text x="197" y="284" fill="{CORAL}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">HITSCAN RAY + HITMARKER</text>'
        )
    if step == 3:
        # Procedural canvas texture grid
        cells = []
        for r in range(5):
            for c in range(7):
                col = "#2b4d70" if (r + c) % 2 == 0 else "#1f3957"
                cells.append(f'<rect x="{84 + c*32}" y="{82 + r*32}" width="30" height="30" rx="2" fill="{col}"/>')
        return "".join(cells) + f'<text x="197" y="274" fill="{GOLD}" font-size="13.5" font-weight="700" text-anchor="middle" font-family="{FONT}">ZERO PNGs: PROCEDURAL TEXTURES</text>'
    if step == 4:
        # Web Audio gunshot waveform
        pts = " ".join(f"{62 + i*9},{162 + math.sin(i*0.9)*math.exp(-i*0.08)*64:.1f}" for i in range(31))
        return (
            f'<polyline points="{pts}" fill="none" stroke="{VIOLET}" stroke-width="3.5"/>'
            f'<text x="197" y="84" fill="{VIOLET}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">WEB AUDIO NOISE + PITCH DROP</text>'
            f'<text x="197" y="264" fill="{MUTED}" font-size="13" text-anchor="middle" font-family="{FONT}">0 KB MP3 ASSETS REQUIRED</text>'
        )
    return (
        '<rect x="74" y="86" width="246" height="44" rx="10" fill="#1d304e" stroke="#ff7a7a" stroke-width="2"/>'
        '<rect x="84" y="96" width="160" height="24" rx="5" fill="#ff7a7a"/>'
        f'<text x="197" y="72" fill="{CORAL}" font-size="14" font-weight="700" text-anchor="middle" font-family="{FONT}">TARGET HP + PATROL AI</text>'
        f'<rect x="74" y="176" width="246" height="54" rx="10" fill="#1d304e" stroke="{CYAN}" stroke-width="2"/>'
        f'<text x="197" y="209" fill="{CYAN}" font-size="15" font-weight="700" text-anchor="middle" font-family="{FONT}">WAVE 2 CLEARED · 12 / 12</text>'
    )


SPECS = {
    "usaciv-the-united-states-as-a-strategy-game": {
        "tag": "USACIV",
        "art": _usaciv_art,
        "zh": [
            ("先画六边形地图与轴向坐标", [(CYAN, "用 (q, r) 轴向坐标定位每格"), (GOLD, "统一 6 邻格距离公式"), (VIOLET, "先把棋盘骨架立稳")]),
            ("给每格绑定人口、GDP 与资源", [(GOLD, "每个六边形存独立数据对象"), (CYAN, "按数值自动切换热力配色"), (VIOLET, "用假数据先跑通真实结构")]),
            ("点击选中六边形，弹出情报面板", [(GOLD, "把鼠标像素反算成 (q, r)"), (CYAN, "高亮选中格并展示资源"), (VIOLET, "支持直接建造电厂或港口")]),
            ("连起港口与城市的补给网络", [(CYAN, "BFS 校验城市是否联通港口"), (GOLD, "连通后贸易产出翻倍"), (VIOLET, "直观展示真实基建逻辑")]),
            ("加上“下一回合”经济结算闭环", [(VIOLET, "每回合汇总金币与电力"), (GOLD, "校验缺电时产出下降"), (CYAN, "跑通完整《文明》式循环")]),
        ],
        "en": [
            ("Draw an axial hex grid first", [(CYAN, "Address tiles by (q, r)"), (GOLD, "Clean 6-neighbor geometry"), (VIOLET, "Solid strategy board base")]),
            ("Attach GDP, pop & power data", [(GOLD, "Per-hex structured stats"), (CYAN, "Auto heat-map coloring"), (VIOLET, "Mock data proves schema")]),
            ("Pick hexes & show live HUD", [(GOLD, "Pixel-to-hex math lookup"), (CYAN, "Highlight selected tile"), (VIOLET, "Build plants or ports")]),
            ("Connect cities to port supply", [(CYAN, "BFS checks route links"), (GOLD, "Connected ports boost output"), (VIOLET, "Visual supply network")]),
            ("Wire Next Turn resource loop", [(VIOLET, "Sum gold & power per turn"), (GOLD, "Power deficit slows growth"), (CYAN, "Complete Civ-style loop")]),
        ],
    },
    "salmon-run": {
        "tag": "SALMON RUN",
        "art": _salmon_art,
        "zh": [
            ("画一条带水流推力的动态河道", [(CYAN, "水流持续把刺身往后推"), (GOLD, "WASD 逆流游动保持手感"), (VIOLET, "先把“逆水行舟”做出来")]),
            ("按 S 潜游，钻过横在河面的倒木", [(VIOLET, "按住 S 切换水下潜行状态"), (CYAN, "水面浮木放行、不扣血"), (GOLD, "松手立刻浮回水面")]),
            ("按空格跃出水面，跨过急流石礁", [(GOLD, "跳跃抛物线抬高离地高度"), (CYAN, "空中越过河底暗礁障碍"), (VIOLET, "与潜游形成上下双择")]),
            ("加上急流加速带与浪花粒子", [(CYAN, "踩中青色激流获 1.8 倍冲刺"), (GOLD, "尾迹水花强化速度爽感"), (VIOLET, "风险与收益自然拉满")]),
            ("补齐逆流里程、连击与失败重开", [(GOLD, "实时统计逆流推进米数"), (CYAN, "连续躲避叠加高分连击"), (VIOLET, "撞障即刻结算一键重来")]),
        ],
        "en": [
            ("Build a river with steady drift", [(CYAN, "Current pushes sashimi back"), (GOLD, "WASD fights upstream"), (VIOLET, "Nail the core flow feel")]),
            ("Hold S to dive under logs", [(VIOLET, "Submerge state shrinks icon"), (CYAN, "Slip safely below surface logs"), (GOLD, "Release to pop back up")]),
            ("Press Space to leap over rocks", [(GOLD, "Parabolic arc clears boulders"), (CYAN, "High/low dodge rhythm"), (VIOLET, "Distinct jump shadow cue")]),
            ("Add rapids boost & splash FX", [(CYAN, "Rapids lanes grant 1.8x speed"), (GOLD, "White-water wake trails"), (VIOLET, "Rewards bold lane picks")]),
            ("Track distance, combos & reset", [(GOLD, "Live upstream meter count"), (CYAN, "Near-miss combo multiplier"), (VIOLET, "Instant crash-to-retry")]),
        ],
    },
    "starry-nightrider": {
        "tag": "NIGHTRIDER",
        "art": _starry_art,
        "zh": [
            ("用正弦波叠加出连绵起伏山丘", [(CYAN, "双频率 sin 叠加自然坡度"), (GOLD, "无限向右滚动不卡顿"), (VIOLET, "每点高度可 O(1) 精确查出")]),
            ("让自行车贴合坡度切线与重力", [(GOLD, "车身角度随地形斜率旋转"), (CYAN, "下坡蓄势加速、上坡减速"), (VIOLET, "做出丝滑冲坡手感")]),
            ("用漩涡流场画出会动的《星夜》", [(GOLD, "短弧笔触绕星心旋转"), (CYAN, "深蓝夜空叠加金黄星晕"), (VIOLET, "纯代码复刻梵高油画氛围")]),
            ("冲上坡顶腾空飞跃，收集星光", [(VIOLET, "离地速度沿山坡切线起飞"), (GOLD, "空中收集漂浮金色星团"), (CYAN, "顺坡落地额外奖励加速")]),
            ("三层视差远景，稳跑 60 帧漫游", [(CYAN, "远山、柏树与近坡分速滚动"), (GOLD, "画面瞬间拥有电影纵深感"), (VIOLET, "无外部贴图单文件即玩")]),
        ],
        "en": [
            ("Generate rolling hills with math", [(CYAN, "Layered sine-wave terrain"), (GOLD, "Infinite smooth scrolling"), (VIOLET, "Exact height at any x")]),
            ("Align bike to slope & gravity", [(GOLD, "Rotate bike to ground tangent"), (CYAN, "Downhills build momentum"), (VIOLET, "Natural pump-and-coast feel")]),
            ("Paint animated Starry Night sky", [(GOLD, "Swirling brush-stroke rings"), (CYAN, "Deep indigo + golden halos"), (VIOLET, "Pure-code Van Gogh vibe")]),
            ("Launch off crests to grab stars", [(VIOLET, "Takeoff follows slope vector"), (GOLD, "Collect floating star clusters"), (CYAN, "Clean landings boost speed")]),
            ("Add 3-layer parallax at 60 fps", [(CYAN, "Mountains, cypress & foreground"), (GOLD, "Instant cinematic depth"), (VIOLET, "Zero external image files")]),
        ],
    },
    "aftershock": {
        "tag": "AFTERSHOCK",
        "art": _aftershock_art,
        "zh": [
            ("先搭可受重力坍塌的积木大楼", [(CYAN, "每个方块独立存位置与速度"), (GOLD, "地面与方块间做基础碰撞"), (VIOLET, "先把“稳稳站住”跑通")]),
            ("点击触发冲击波，按距离衰减推力", [(CORAL, "越靠近爆心冲量越猛烈"), (GOLD, "公式 F / (1 + dist) 算推力"), (CYAN, "点击哪儿就从哪儿炸开")]),
            ("加入结构连接断裂与旋转飞散", [(GOLD, "受力超阈值才断开连接"), (VIOLET, "飞散方块自带角速度旋转"), (CYAN, "坍塌瞬间真实感暴涨")]),
            ("倾斜重力向量，复刻邮轮倾覆", [(CYAN, "滑杆旋转整场重力方向"), (GOLD, "模仿 Capsize 邮轮侧翻"), (VIOLET, "船舱物件集体滑向一侧")]),
            ("补齐破坏率统计与碎片粒子", [(GOLD, "实时计算大楼倒塌百分比"), (CYAN, "飞溅尘土火花强化打击感"), (VIOLET, "一键重置反复爽炸")]),
        ],
        "en": [
            ("Stack gravity-driven rigid blocks", [(CYAN, "Per-block position & velocity"), (GOLD, "Stable ground & stack rest"), (VIOLET, "Prove tower stands before blast")]),
            ("Click to fire radial shockwaves", [(CORAL, "Force falls off with distance"), (GOLD, "Impulse = F / (1 + dist)"), (CYAN, "Blast any weak point live")]),
            ("Add joint snapping & tumble spin", [(GOLD, "Links snap past stress limit"), (VIOLET, "Flying debris gains angular spin"), (CYAN, "Satisfying chain collapses")]),
            ("Tilt gravity for Capsize ship mode", [(CYAN, "Rotate global gravity vector"), (GOLD, "Recreates sinking liner tilt"), (VIOLET, "Everything slides dramatically")]),
            ("Track destruction % & debris FX", [(GOLD, "Live collapse percentage HUD"), (CYAN, "Dust puffs & spark bursts"), (VIOLET, "One-click reset to replay")]),
        ],
    },
    "the-little-prince-across-the-stars": {
        "tag": "LITTLE PRINCE",
        "art": _prince_art,
        "zh": [
            ("把向下重力改成“指向球心”", [(GOLD, "引力向量 = 球心减玩家位置"), (CYAN, "无论站哪面都稳踩星球表面"), (VIOLET, "迷你星球玩法的第一步")]),
            ("按极角绕星球 360° 自由漫步", [(CYAN, "A/D 增减极角 theta 环绕行走"), (GOLD, "角色头顶始终朝向球外法线"), (VIOLET, "走完一圈刚好回到玫瑰旁")]),
            ("把玫瑰、火山和路灯种在球面上", [(CORAL, "所有物件按法线垂直立在表面"), (CYAN, "星球瞬间变得生动可爱"), (VIOLET, "相机平滑跟随角色旋转")]),
            ("跳向邻近星球，空中自动切引力", [(GOLD, "按空格朝外法线方向跃起"), (VIOLET, "检测最近星球实时切换球心"), (CYAN, "在星海间自由跳岛漫游")]),
            ("加入互动对话与照料玫瑰目标", [(GOLD, "靠近物件按 E 弹出温暖对白"), (CYAN, "完成 3 项小任务点亮星空"), (VIOLET, "完整叙事探索小闭环")]),
        ],
        "en": [
            ("Point gravity toward planet core", [(GOLD, "Pull = planetCenter - playerPos"), (CYAN, "Stand anywhere on the sphere"), (VIOLET, "Core trick of tiny planets")]),
            ("Walk 360 degrees by polar angle", [(CYAN, "A/D advances angle theta"), (GOLD, "Align head with outward normal"), (VIOLET, "Loop right back to your rose")]),
            ("Plant roses & lamps on normals", [(CORAL, "Every prop stands perpendicular"), (CYAN, "Instant storybook charm"), (VIOLET, "Smooth upright camera follow")]),
            ("Jump between planets mid-air", [(GOLD, "Space leaps along outward normal"), (VIOLET, "Switch gravity to nearest orb"), (CYAN, "Hop freely across the stars")]),
            ("Add warm dialogues & rose care", [(GOLD, "Press E near props for story"), (CYAN, "Complete 3 tasks to light sky"), (VIOLET, "Cozy narrative adventure loop")]),
        ],
    },
    "saltline-first-person-shooter": {
        "tag": "SALTLINE FPS",
        "art": _saltline_art,
        "zh": [
            ("先用光线投射搭出第一人称走廊", [(CYAN, "2D 网格地图实时投射 3D 墙面"), (GOLD, "WASD 移动 + 鼠标/方向键转身"), (VIOLET, "零素材跑出经典 FPS 视角")]),
            ("加上中心准星、射线命中与准星反馈", [(CORAL, "开火沿准星发射即时命中射线"), (CYAN, "命中目标瞬间弹出 X 形击中标"), (GOLD, "清脆反馈立刻拉满打击感")]),
            ("用 Canvas 代码生成墙面程序化贴图", [(GOLD, "不依赖任何外部 PNG 图片"), (CYAN, "几行循环画出金属板与砖纹"), (VIOLET, "单 HTML 文件也能有质感")]),
            ("用 Web Audio 纯代码合成枪声", [(VIOLET, "白噪声滤波 + 频率速降造枪声"), (CYAN, "0 KB 外部音频即开即响"), (GOLD, "复刻零素材全代码精髓")]),
            ("加入巡逻标靶血量与波次通关", [(CORAL, "标靶带血条与受击闪白反馈"), (CYAN, "清完当前波次自动刷下一波"), (VIOLET, "完整 FPS 射击闭环")]),
        ],
        "en": [
            ("Build a raycast first-person arena", [(CYAN, "2D grid projects to 3D walls"), (GOLD, "WASD movement + smooth turning"), (VIOLET, "Classic FPS with zero assets")]),
            ("Add crosshair & hitscan feedback", [(CORAL, "Instant ray checks target hits"), (CYAN, "Crisp X hitmarker flashes on hit"), (GOLD, "Makes every shot feel punchy")]),
            ("Generate procedural wall textures", [(GOLD, "Zero external PNG files needed"), (CYAN, "Code-drawn panels & masonry"), (VIOLET, "Clean single-file visuals")]),
            ("Synthesize gunshots via Web Audio", [(VIOLET, "Filtered noise + pitch drop"), (CYAN, "0 KB external audio assets"), (GOLD, "True all-code FPS craft")]),
            ("Add target HP, patrol & waves", [(CORAL, "Live HP bars & hit flash"), (CYAN, "Clear all targets to advance"), (VIOLET, "Complete playable FPS loop")]),
        ],
    },
}


def generate_all(guides_media_dir: Path) -> list[Path]:
    guides_media_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for gid, cfg in SPECS.items():
        art_fn = cfg["art"]
        tag = cfg["tag"]
        for lang in ("zh", "en"):
            for step_idx, (title, bullets) in enumerate(cfg[lang], start=1):
                svg = _card(tag, step_idx, title, bullets, art_fn(step_idx))
                out = guides_media_dir / f"{gid}-{lang}-{step_idx}.svg"
                out.write_text(svg, encoding="utf-8")
                written.append(out)
    return written


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out = generate_all(root / "docs" / "assets" / "media" / "guides")
    print(f"Generated {len(out)} Top-6 SVG diagrams.")
