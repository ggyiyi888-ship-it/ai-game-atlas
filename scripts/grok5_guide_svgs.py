"""Generate 40 bilingual (zh/en) 800x324 step-by-step SVG diagrams for the 4 Grok 5 deep guides."""
from __future__ import annotations

from html import escape
from pathlib import Path

FONT = "Segoe UI,Microsoft YaHei,sans-serif"
BG = "#0d1729"
PANEL = "#121f36"
CYAN = "#4de1cd"
GOLD = "#ffcf66"
VIOLET = "#aea2ff"
CORAL = "#ff7a7a"
BLUE = "#6bb8ff"
TEXT = "#eaf2ff"
MUTED = "#9ab0cc"
TILE = "#1d304e"


def _card(
    tag: str,
    step: int,
    title: str,
    bullets: list[tuple[str, str]],
    art: str,
) -> str:
    b_svg = []
    for idx, (color, label) in enumerate(bullets[:3]):
        cy = 151 + idx * 54
        b_svg.append(
            f'<circle cx="415" cy="{cy}" r="5" fill="{color}"/>'
            f'<text x="433" y="{cy + 7}" fill="{TEXT}" font-size="18.5" font-weight="500" '
            f'text-anchor="start" font-family="{FONT}">{escape(label)}</text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 324" width="800" height="324" role="img">'
        f'<title>{escape(title)}</title>'
        f'<rect width="800" height="324" rx="18" fill="{BG}"/>'
        f'<rect x="18" y="16" width="358" height="292" rx="12" fill="{PANEL}"/>'
        f'<text x="404" y="54" fill="{CYAN}" font-size="15.5" font-weight="700" '
        f'text-anchor="start" font-family="{FONT}">{escape(tag)}    /    0{step}    /    05</text>'
        f'<text x="404" y="101" fill="{TEXT}" font-size="24" font-weight="700" '
        f'text-anchor="start" font-family="{FONT}">{escape(title)}</text>'
        f'{"".join(b_svg)}{art}</svg>'
    )


def _brick_nyc_art(step: int) -> str:
    if step == 1:
        # Three buildings as bounding boxes with (w, d, h)
        return (
            '<line x1="36" y1="258" x2="358" y2="258" stroke="#314b70" stroke-width="2"/>'
            '<rect x="64" y="168" width="64" height="90" rx="4" fill="#1b3556" stroke="#4de1cd" stroke-width="2.5"/>'
            '<rect x="158" y="92" width="82" height="166" rx="4" fill="#1d3d5a" stroke="#ffcf66" stroke-width="2.5"/>'
            '<rect x="268" y="138" width="62" height="120" rx="4" fill="#1e3157" stroke="#aea2ff" stroke-width="2.5"/>'
            '<text x="96" y="218" fill="#4de1cd" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">B1 (4x4x6)</text>'
            '<text x="199" y="178" fill="#ffcf66" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">B2 (6x5x12)</text>'
            '<text x="299" y="202" fill="#aea2ff" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">B3 (4x4x8)</text>'
        )
    if step == 2:
        # Staggered brick courses (even/odd offset)
        bricks = []
        colors = ["#2b6a88", "#357ca0", "#2f7496"]
        for row in range(6):
            y = 228 - row * 28
            offset = 18 if row % 2 else 0
            for col in range(5):
                x = 58 + col * 52 + offset
                w = 48 if (x + 48 <= 340) else max(18, 340 - x)
                if x >= 332:
                    continue
                fill = "#ffcf66" if (row == 3 and col == 1) else colors[(row + col) % 3]
                bricks.append(f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="3" fill="{fill}" stroke="#0d1729" stroke-width="2"/>')
        return (
            "".join(bricks)
            + '<text x="197" y="64" fill="#9ab0cc" font-size="14" font-weight="600" text-anchor="middle" font-family="' + FONT + '">odd row: x + 0.5 brick</text>'
        )
    if step == 3:
        # Top studs via InstancedMesh
        studs = []
        for r in range(3):
            for c in range(5):
                cx = 84 + c * 56
                cy = 114 + r * 54
                studs.append(f'<rect x="{cx-24}" y="{cy-16}" width="48" height="32" rx="4" fill="#23486b" stroke="#4de1cd" stroke-width="1.5"/>')
                studs.append(f'<circle cx="{cx-10}" cy="{cy}" r="6" fill="#ffcf66"/>')
                studs.append(f'<circle cx="{cx+10}" cy="{cy}" r="6" fill="#ffcf66"/>')
        return (
            "".join(studs)
            + '<text x="197" y="66" fill="#4de1cd" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">InstancedMesh: 1 Draw Call</text>'
            + '<text x="197" y="276" fill="#9ab0cc" font-size="13.5" text-anchor="middle" font-family="' + FONT + '">N studs = 1 geometry + N matrices</text>'
        )
    if step == 4:
        # Aerial vs Street camera toggle (V key)
        return (
            '<rect x="52" y="192" width="290" height="72" rx="6" fill="#1b304c"/>'
            '<rect x="86" y="136" width="54" height="128" rx="3" fill="#2a527a"/>'
            '<rect x="164" y="108" width="66" height="156" rx="3" fill="#326694"/>'
            '<rect x="252" y="150" width="52" height="114" rx="3" fill="#2a527a"/>'
            '<circle cx="90" cy="64" r="14" fill="#4de1cd"/>'
            '<text x="90" y="69" fill="#0d1729" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">AIR</text>'
            '<circle cx="298" cy="242" r="14" fill="#ffcf66"/>'
            '<text x="298" y="247" fill="#0d1729" font-size="12" font-weight="700" text-anchor="middle" font-family="' + FONT + '">WASD</text>'
            '<path d="M106 72 Q220 96 286 228" fill="none" stroke="#aea2ff" stroke-width="3" stroke-dasharray="6 5"/>'
            '<rect x="172" y="48" width="50" height="28" rx="6" fill="#aea2ff"/>'
            '<text x="197" y="67" fill="#0d1729" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">Key V</text>'
        )
    # step 5: Parametric rebuild of one building without disturbing others
    return (
        '<line x1="36" y1="258" x2="358" y2="258" stroke="#314b70" stroke-width="2"/>'
        '<rect x="62" y="178" width="58" height="80" rx="3" fill="#234162" stroke="#4de1cd" stroke-width="2"/>'
        '<rect x="156" y="74" width="84" height="184" rx="3" fill="#2e5f87" stroke="#ffcf66" stroke-width="3"/>'
        '<rect x="156" y="74" width="84" height="44" rx="3" fill="#ffcf66" fill-opacity="0.25" stroke="#ffcf66" stroke-dasharray="5 4" stroke-width="2"/>'
        '<rect x="272" y="148" width="58" height="110" rx="3" fill="#234162" stroke="#4de1cd" stroke-width="2"/>'
        '<path d="M198 62 V42 M191 49 L198 42 L205 49" fill="none" stroke="#ffcf66" stroke-width="2.5" stroke-linecap="round"/>'
        '<text x="91" y="224" fill="#4de1cd" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">KEEP</text>'
        '<text x="198" y="102" fill="#ffcf66" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">+4 ROWS</text>'
        '<text x="301" y="208" fill="#4de1cd" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">KEEP</text>'
    )


def _chomp_kart_art(step: int) -> str:
    if step == 1:
        # Loop track + dots
        return (
            '<rect x="62" y="64" width="270" height="196" rx="88" fill="none" stroke="#254266" stroke-width="36"/>'
            '<rect x="62" y="64" width="270" height="196" rx="88" fill="none" stroke="#4de1cd" stroke-width="2" stroke-dasharray="8 8"/>'
            '<circle cx="128" cy="64" r="6" fill="#ffcf66"/>'
            '<circle cx="198" cy="64" r="6" fill="#aea2ff"/>'
            '<circle cx="268" cy="64" r="6" fill="#ff7a7a"/>'
            '<circle cx="332" cy="162" r="6" fill="#ffcf66"/>'
            '<circle cx="268" cy="260" r="6" fill="#4de1cd"/>'
            '<circle cx="128" cy="260" r="6" fill="#aea2ff"/>'
            '<circle cx="68" cy="162" r="14" fill="#4de1cd"/>'
            '<path d="M68 154 L73 166 L63 166 Z" fill="#0d1729"/>'
        )
    if step == 2:
        # Mass -> sqrt(mass) radius scaling
        return (
            '<circle cx="96" cy="176" r="18" fill="#4de1cd" fill-opacity="0.25" stroke="#4de1cd" stroke-width="3"/>'
            '<text x="96" y="181" fill="#eaf2ff" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">m=10</text>'
            '<circle cx="190" cy="164" r="30" fill="#ffcf66" fill-opacity="0.25" stroke="#ffcf66" stroke-width="3"/>'
            '<text x="190" y="169" fill="#eaf2ff" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">m=28</text>'
            '<circle cx="300" cy="148" r="44" fill="#aea2ff" fill-opacity="0.25" stroke="#aea2ff" stroke-width="3"/>'
            '<text x="300" y="153" fill="#eaf2ff" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">m=60</text>'
            '<text x="197" y="266" fill="#9ab0cc" font-size="15" font-weight="700" text-anchor="middle" font-family="' + FONT + '">radius = k * sqrt(mass)</text>'
        )
    if step == 3:
        # Engulf threshold: big >= 1.15 * small
        return (
            '<circle cx="144" cy="158" r="54" fill="#4de1cd" fill-opacity="0.22" stroke="#4de1cd" stroke-width="3"/>'
            '<text x="144" y="154" fill="#eaf2ff" font-size="16" font-weight="700" text-anchor="middle" font-family="' + FONT + '">m = 46</text>'
            '<text x="144" y="176" fill="#4de1cd" font-size="12.5" font-weight="700" text-anchor="middle" font-family="' + FONT + '">&gt;= 1.15x</text>'
            '<circle cx="258" cy="158" r="28" fill="#ff7a7a" fill-opacity="0.25" stroke="#ff7a7a" stroke-width="3"/>'
            '<text x="258" y="163" fill="#eaf2ff" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">m = 32</text>'
            '<path d="M202 158 H224 M218 152 L225 158 L218 164" fill="none" stroke="#ffcf66" stroke-width="3" stroke-linecap="round"/>'
            '<text x="197" y="262" fill="#ffcf66" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">m_big &gt;= 1.15 * m_small -&gt; CHOMP</text>'
        )
    if step == 4:
        # Split lunge: m=60 -> 30 + 30 vs rival m=35 (risk!)
        return (
            '<circle cx="94" cy="162" r="32" fill="#4de1cd" fill-opacity="0.25" stroke="#4de1cd" stroke-width="3"/>'
            '<text x="94" y="167" fill="#eaf2ff" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">30</text>'
            '<path d="M132 162 H186 M178 155 L187 162 L178 169" fill="none" stroke="#ffcf66" stroke-width="3" stroke-dasharray="5 4" stroke-linecap="round"/>'
            '<circle cx="222" cy="162" r="32" fill="#ffcf66" fill-opacity="0.25" stroke="#ffcf66" stroke-width="3"/>'
            '<text x="222" y="167" fill="#eaf2ff" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">30</text>'
            '<circle cx="310" cy="162" r="36" fill="#ff7a7a" fill-opacity="0.25" stroke="#ff7a7a" stroke-width="3"/>'
            '<text x="310" y="167" fill="#eaf2ff" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">35!</text>'
            '<rect x="132" y="64" width="130" height="28" rx="6" fill="#1d304e" stroke="#ffcf66" stroke-width="1.5"/>'
            '<text x="197" y="83" fill="#ffcf66" font-size="13.5" font-weight="700" text-anchor="middle" font-family="' + FONT + '">SPACE: 60 -&gt; 30+30</text>'
        )
    # step 5: Drift + merge cooldown
    return (
        '<path d="M62 232 Q144 82 262 128 T338 220" fill="none" stroke="#29486e" stroke-width="26" stroke-linecap="round"/>'
        '<path d="M62 232 Q144 82 262 128 T338 220" fill="none" stroke="#aea2ff" stroke-width="3" stroke-dasharray="7 5"/>'
        '<circle cx="152" cy="126" r="18" fill="#4de1cd"/>'
        '<circle cx="212" cy="122" r="18" fill="#4de1cd" fill-opacity="0.6" stroke="#ffcf66" stroke-width="2"/>'
        '<path d="M172 125 H192" stroke="#ffcf66" stroke-width="2.5" stroke-dasharray="3 3"/>'
        '<rect x="86" y="246" width="222" height="32" rx="8" fill="#1d304e"/>'
        '<text x="197" y="267" fill="#4de1cd" font-size="13.5" font-weight="700" text-anchor="middle" font-family="' + FONT + '">MERGE COOLDOWN: 5.0s</text>'
    )


def _ghost_driver_art(step: int) -> str:
    if step == 1:
        # Three-lane highway + red car + barrier
        return (
            '<rect x="86" y="34" width="222" height="256" rx="8" fill="#172742"/>'
            '<line x1="160" y1="42" x2="160" y2="282" stroke="#45658e" stroke-width="2" stroke-dasharray="12 10"/>'
            '<line x1="234" y1="42" x2="234" y2="282" stroke="#45658e" stroke-width="2" stroke-dasharray="12 10"/>'
            '<rect x="96" y="88" width="54" height="16" rx="4" fill="#ff7a7a"/>'
            '<rect x="170" y="88" width="54" height="16" rx="4" fill="#ff7a7a"/>'
            '<rect x="179" y="204" width="36" height="58" rx="8" fill="#ff5b5b" stroke="#ffd2d2" stroke-width="2"/>'
            '<text x="197" y="238" fill="#0d1729" font-size="12" font-weight="700" text-anchor="middle" font-family="' + FONT + '">CAR</text>'
        )
    if step == 2:
        # Pursuer tracks lastVisiblePos dot
        return (
            '<rect x="86" y="34" width="222" height="256" rx="8" fill="#172742"/>'
            '<line x1="160" y1="42" x2="160" y2="282" stroke="#45658e" stroke-width="2" stroke-dasharray="12 10"/>'
            '<line x1="234" y1="42" x2="234" y2="282" stroke="#45658e" stroke-width="2" stroke-dasharray="12 10"/>'
            '<rect x="179" y="72" width="36" height="52" rx="8" fill="#ff5b5b"/>'
            '<circle cx="197" cy="144" r="8" fill="#ffcf66"/>'
            '<line x1="197" y1="152" x2="197" y2="210" stroke="#4de1cd" stroke-width="3" stroke-dasharray="6 4"/>'
            '<rect x="179" y="214" width="36" height="52" rx="8" fill="#4de1cd"/>'
            '<text x="197" y="245" fill="#0d1729" font-size="11" font-weight="700" text-anchor="middle" font-family="' + FONT + '">COP</text>'
        )
    if step == 3:
        # Space vanish: player changes lane while dot stays put
        return (
            '<rect x="86" y="34" width="222" height="256" rx="8" fill="#172742"/>'
            '<line x1="160" y1="42" x2="160" y2="282" stroke="#45658e" stroke-width="2" stroke-dasharray="12 10"/>'
            '<line x1="234" y1="42" x2="234" y2="282" stroke="#45658e" stroke-width="2" stroke-dasharray="12 10"/>'
            '<rect x="252" y="74" width="36" height="52" rx="8" fill="#ff5b5b" fill-opacity="0.3" stroke="#aea2ff" stroke-width="2.5" stroke-dasharray="5 3"/>'
            '<circle cx="197" cy="120" r="9" fill="#ffcf66"/>'
            '<path d="M206 116 Q232 104 250 100" fill="none" stroke="#aea2ff" stroke-width="2.5" stroke-dasharray="4 4"/>'
            '<line x1="197" y1="132" x2="197" y2="212" stroke="#4de1cd" stroke-width="3"/>'
            '<rect x="179" y="214" width="36" height="52" rx="8" fill="#4de1cd"/>'
            '<text x="197" y="156" fill="#ffcf66" font-size="12" font-weight="700" text-anchor="middle" font-family="' + FONT + '">OLD POS</text>'
        )
    if step == 4:
        # Phase through roadblock while ghost timer > 0
        return (
            '<rect x="86" y="34" width="222" height="256" rx="8" fill="#172742"/>'
            '<rect x="94" y="144" width="206" height="20" rx="4" fill="#ff7a7a" fill-opacity="0.75"/>'
            '<rect x="179" y="126" width="36" height="56" rx="8" fill="#aea2ff" fill-opacity="0.35" stroke="#aea2ff" stroke-width="2.5" stroke-dasharray="5 3"/>'
            '<rect x="108" y="226" width="178" height="28" rx="6" fill="#1d304e"/>'
            '<rect x="112" y="230" width="118" height="20" rx="4" fill="#aea2ff"/>'
            '<text x="197" y="245" fill="#0d1729" font-size="12" font-weight="700" text-anchor="middle" font-family="' + FONT + '">GHOST 1.4s / 2.0s</text>'
        )
    # step 5: Separate duration timer & charge slots
    return (
        '<rect x="52" y="64" width="290" height="72" rx="10" fill="#1d304e"/>'
        '<text x="72" y="92" fill="#9ab0cc" font-size="13.5" font-weight="600" font-family="' + FONT + '">VANISH TIMER</text>'
        '<rect x="72" y="104" width="250" height="16" rx="8" fill="#0d1729"/>'
        '<rect x="72" y="104" width="160" height="16" rx="8" fill="#aea2ff"/>'
        '<rect x="52" y="164" width="290" height="96" rx="10" fill="#1d304e"/>'
        '<text x="72" y="192" fill="#9ab0cc" font-size="13.5" font-weight="600" font-family="' + FONT + '">CHARGES (2 / 3)</text>'
        '<rect x="72" y="210" width="72" height="30" rx="6" fill="#4de1cd"/>'
        '<rect x="160" y="210" width="72" height="30" rx="6" fill="#4de1cd"/>'
        '<rect x="248" y="210" width="72" height="30" rx="6" fill="#0d1729" stroke="#ffcf66" stroke-width="2" stroke-dasharray="4 3"/>'
    )


def _dino_art(step: int) -> str:
    if step == 1:
        # Warehouse corridor + shelves + eggs + exit window
        return (
            '<rect x="44" y="48" width="306" height="228" rx="8" fill="#172742" stroke="#3c5a80" stroke-width="2"/>'
            '<rect x="96" y="96" width="94" height="26" rx="4" fill="#5e728e"/>'
            '<rect x="96" y="192" width="94" height="26" rx="4" fill="#5e728e"/>'
            '<rect x="228" y="128" width="78" height="62" rx="4" fill="#5e728e"/>'
            '<rect x="344" y="130" width="10" height="58" rx="2" fill="#4de1cd"/>'
            '<circle cx="72" cy="158" r="10" fill="#4de1cd"/>'
            '<circle cx="144" cy="76" r="7" fill="#ffcf66"/>'
            '<circle cx="266" cy="96" r="7" fill="#ffcf66"/>'
            '<circle cx="266" cy="236" r="7" fill="#ffcf66"/>'
            '<text x="326" y="122" fill="#4de1cd" font-size="12" font-weight="700" text-anchor="end" font-family="' + FONT + '">EXIT</text>'
        )
    if step == 2:
        # Q key drops sound marker; predator walks to old marker
        return (
            '<rect x="44" y="48" width="306" height="228" rx="8" fill="#172742" stroke="#3c5a80" stroke-width="2"/>'
            '<circle cx="122" cy="162" r="7" fill="#aea2ff"/>'
            '<circle cx="122" cy="162" r="22" fill="none" stroke="#aea2ff" stroke-width="2"/>'
            '<circle cx="122" cy="162" r="38" fill="none" stroke="#aea2ff" stroke-width="1.5" stroke-dasharray="5 4"/>'
            '<circle cx="286" cy="162" r="13" fill="#ff7a7a"/>'
            '<path d="M270 162 H164 M172 155 L163 162 L172 169" fill="none" stroke="#ff7a7a" stroke-width="3" stroke-linecap="round"/>'
            '<circle cx="122" cy="236" r="10" fill="#4de1cd"/>'
            '<path d="M122 184 V220" stroke="#4de1cd" stroke-width="2" stroke-dasharray="4 4"/>'
            '<text x="122" y="114" fill="#aea2ff" font-size="13" font-weight="700" text-anchor="middle" font-family="' + FONT + '">Key Q Marker</text>'
        )
    if step == 3:
        # C key crouch under low shelf blocks predator LOS
        return (
            '<rect x="44" y="48" width="306" height="228" rx="8" fill="#172742" stroke="#3c5a80" stroke-width="2"/>'
            '<rect x="150" y="116" width="96" height="44" rx="6" fill="#5e728e" stroke="#4de1cd" stroke-width="2"/>'
            '<circle cx="198" cy="138" r="9" fill="#4de1cd"/>'
            '<circle cx="88" cy="222" r="13" fill="#ff7a7a"/>'
            '<path d="M98 212 L152 162" stroke="#ff7a7a" stroke-width="3" stroke-dasharray="5 4"/>'
            '<path d="M148 156 L160 168 M160 156 L148 168" stroke="#ffcf66" stroke-width="3"/>'
            '<text x="198" y="102" fill="#4de1cd" font-size="13.5" font-weight="700" text-anchor="middle" font-family="' + FONT + '">Key C: CROUCH HIDDEN</text>'
        )
    if step == 4:
        # Predator state machine: PATROL -> INVESTIGATE -> CHASE
        return (
            '<rect x="46" y="74" width="110" height="46" rx="10" fill="#1d304e" stroke="#4de1cd" stroke-width="2.5"/>'
            '<text x="101" y="102" fill="#4de1cd" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">PATROL</text>'
            '<rect x="234" y="74" width="116" height="46" rx="10" fill="#1d304e" stroke="#aea2ff" stroke-width="2.5"/>'
            '<text x="292" y="102" fill="#aea2ff" font-size="13.5" font-weight="700" text-anchor="middle" font-family="' + FONT + '">INVESTIGATE</text>'
            '<rect x="140" y="206" width="116" height="46" rx="10" fill="#1d304e" stroke="#ff7a7a" stroke-width="2.5"/>'
            '<text x="198" y="234" fill="#ff7a7a" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">CHASE</text>'
            '<path d="M158 97 H230 M222 91 L230 97 L222 103" fill="none" stroke="#aea2ff" stroke-width="2.5"/>'
            '<path d="M276 122 L226 202" fill="none" stroke="#ff7a7a" stroke-width="2.5"/>'
            '<path d="M170 202 L116 122" fill="none" stroke="#4de1cd" stroke-width="2.5" stroke-dasharray="5 4"/>'
            '<text x="194" y="88" fill="#9ab0cc" font-size="11.5" text-anchor="middle" font-family="' + FONT + '">hear Q</text>'
            '<text x="278" y="172" fill="#ff7a7a" font-size="11.5" text-anchor="middle" font-family="' + FONT + '">see player</text>'
            '<text x="116" y="172" fill="#4de1cd" font-size="11.5" text-anchor="middle" font-family="' + FONT + '">lost / timeout</text>'
        )
    # step 5: 5 eggs collected -> lobby window unlocks
    eggs = []
    for i in range(5):
        cx = 74 + i * 44
        eggs.append(f'<ellipse cx="{cx}" cy="116" rx="11" ry="15" fill="#ffcf66" stroke="#0d1729" stroke-width="2"/>')
    return (
        "".join(eggs)
        + '<text x="162" y="82" fill="#ffcf66" font-size="14" font-weight="700" text-anchor="middle" font-family="' + FONT + '">EGGS: 5 / 5</text>'
        + '<path d="M162 146 V186 M155 178 L162 187 L169 178" fill="none" stroke="#4de1cd" stroke-width="3" stroke-linecap="round"/>'
        + '<rect x="86" y="198" width="222" height="56" rx="10" fill="#1d304e" stroke="#4de1cd" stroke-width="3"/>'
        + '<text x="197" y="232" fill="#4de1cd" font-size="15.5" font-weight="700" text-anchor="middle" font-family="' + FONT + '">LOBBY WINDOW UNLOCKED</text>'
    )


SPECS = {
    "brick-nyc": {
        "tag": "BRICK NYC",
        "art": _brick_nyc_art,
        "zh": [
            ("先用长方体搭出三栋楼", [(CYAN, "B1 / B2 / B3 尺寸独立"), (GOLD, "只存长、宽、高参数"), (VIOLET, "先把体块轮廓立起来")]),
            ("按层错缝，拼出积木墙", [(GOLD, "奇数层自动错开半砖"), (CYAN, "通用函数遍历每层外墙"), (VIOLET, "墙角自动裁齐不悬空")]),
            ("用实例化给顶层加凸点", [(CYAN, "InstancedMesh 一次合批"), (GOLD, "所有凸点共用同一几何"), (VIOLET, "千颗积木仍稳跑 60 帧")]),
            ("按 V 从高空切到街头漫游", [(CYAN, "高空俯瞰曼哈顿轮廓"), (GOLD, "按 V 降落人行道视角"), (VIOLET, "WASD 贴近看见积木凸点")]),
            ("改一栋楼高，只重算这一栋", [(GOLD, "单栋加高 4 层自动补砖"), (CYAN, "另两栋网格保持原样"), (VIOLET, "验证通用积木生成函数")]),
        ],
        "en": [
            ("Block out three buildings first", [(CYAN, "Independent B1 / B2 / B3"), (GOLD, "Store width, depth, height"), (VIOLET, "Verify skyline silhouette")]),
            ("Stagger brick rows by half", [(GOLD, "Odd rows offset by 0.5"), (CYAN, "One shared wall builder"), (VIOLET, "Corners stay flush")]),
            ("Add top studs via instancing", [(CYAN, "Single InstancedMesh call"), (GOLD, "Shared stud geometry"), (VIOLET, "Smooth 60 fps at scale")]),
            ("Press V for aerial to street", [(CYAN, "Aerial skyline overview"), (GOLD, "Press V to drop to street"), (VIOLET, "Walk close with WASD")]),
            ("Rebuild one tower parametrically", [(GOLD, "Add 4 rows to tower B2"), (CYAN, "Other towers stay intact"), (VIOLET, "Proves general converter")]),
        ],
    },
    "chomp-kart": {
        "tag": "CHOMP KART",
        "art": _chomp_kart_art,
        "zh": [
            ("先画环形赛道和彩色能量点", [(CYAN, "单圈闭合赛道可循环追逐"), (GOLD, "20 颗能量点随机刷新"), (VIOLET, "先跑通基础转向与加速")]),
            ("吃点增重，半径按平方根放大", [(CYAN, "m=10 初始灵巧小车"), (GOLD, "半径随 sqrt(mass) 增长"), (VIOLET, "避免车体失控撑满屏幕")]),
            ("设定 1.15 倍吞噬门槛", [(CYAN, "大车质量 >= 对手 1.15 倍"), (CORAL, "撞击直接吞并并吸收质量"), (GOLD, "体型相近时只弹开不吞")]),
            ("按空格分裂冲刺，也要防反杀", [(GOLD, "空格把质量一分为二"), (CYAN, "前半身向前冲刺扑击"), (CORAL, "分身后过小反而被吞")]),
            ("加上漂移躲避与合体冷却", [(VIOLET, "按 Shift 急转拉开身位"), (CYAN, "5 秒后分身重新汇合"), (GOLD, "形成风险与收益循环")]),
        ],
        "en": [
            ("Draw a loop track and dots", [(CYAN, "Closed loop for chases"), (GOLD, "20 collectible energy dots"), (VIOLET, "Smooth steering and boost")]),
            ("Scale radius by sqrt of mass", [(CYAN, "Start nimble at mass 10"), (GOLD, "Radius grows with sqrt(m)"), (VIOLET, "Keeps arena readable")]),
            ("Enforce a 1.15x chomp rule", [(CYAN, "Mass >= 1.15x target"), (CORAL, "Engulf and absorb mass"), (GOLD, "Near-equal karts bounce")]),
            ("Split to lunge, risk reversal", [(GOLD, "Space halves your mass"), (CYAN, "Front half lunges ahead"), (CORAL, "Too small? Get chomped")]),
            ("Add drift escape and re-merge", [(VIOLET, "Shift drift dodges giants"), (CYAN, "5s cooldown before merge"), (GOLD, "Completes risk-reward loop")]),
        ],
    },
    "ghost-driver": {
        "tag": "GHOST DRIVER",
        "art": _ghost_driver_art,
        "zh": [
            ("搭三车道海岸公路与封锁线", [(CORAL, "红色跑车 A/D 切换三车道"), (GOLD, "前方定时生成警车路障"), (CYAN, "Shift 触发超速冲刺")]),
            ("让警车记住最后看见的坐标", [(CORAL, "玩家正常行驶被实时锁定"), (GOLD, "黄点标出 lastVisiblePos"), (CYAN, "警车始终朝黄点逼近")]),
            ("按空格隐身两秒，甩掉追踪", [(VIOLET, "隐身期间跨道变线"), (GOLD, "黄点停在旧坐标不动"), (CYAN, "警车扑空旧位置")]),
            ("隐身计时内允许穿过路障", [(VIOLET, "ghostTimer > 0 关闭碰撞"), (CORAL, "直接穿墙越过封锁线"), (GOLD, "计时归零瞬间恢复实体")]),
            ("把持续时间与充能次数分开", [(VIOLET, "持续槽控制单次隐身时长"), (CYAN, "充能格控制可用次数"), (GOLD, "避免无限隐身破坏紧张感")]),
        ],
        "en": [
            ("Build a 3-lane highway chase", [(CORAL, "Red car steers with A / D"), (GOLD, "Roadblocks spawn ahead"), (CYAN, "Shift triggers surge speed")]),
            ("Track last visible position", [(CORAL, "Visible car updates target"), (GOLD, "Yellow dot marks memory"), (CYAN, "Pursuer steers to the dot")]),
            ("Vanish with Space to juke", [(VIOLET, "Change lanes while hidden"), (GOLD, "Memory dot stays behind"), (CYAN, "Pursuer chases old spot")]),
            ("Phase through barriers on timer", [(VIOLET, "Skip collision if timer > 0"), (CORAL, "Slip straight past roadblock"), (GOLD, "Solid collision returns at 0")]),
            ("Split duration from charges", [(VIOLET, "Timer caps one vanish"), (CYAN, "Charge slots cap frequency"), (GOLD, "Preserves escape tension")]),
        ],
    },
    "horror-dino-game": {
        "tag": "DON'T MOVE",
        "art": _dino_art,
        "zh": [
            ("先用俯视图搭库房、货架与蛋", [(CYAN, "玩家出生在走廊起点"), (GOLD, "场景分散放置 5 枚恐龙蛋"), (VIOLET, "右侧大堂破窗为逃生口")]),
            ("按 Q 发声留标记，引开捕食者", [(VIOLET, "按 Q 在原地留下声源点"), (CORAL, "捕食者赶往声源点检查"), (CYAN, "玩家趁机转移到安全处")]),
            ("按 C 蹲下钻进矮架躲避视线", [(CYAN, "蹲下降低碰撞与视线高度"), (CORAL, "货架截断捕食者视线"), (GOLD, "近距离经过也能潜行")]),
            ("三态 AI：巡逻、调查与追击", [(CYAN, "平时沿路点循环巡逻"), (VIOLET, "听见 Q 键切入调查模式"), (CORAL, "看见未躲藏玩家立即追击")]),
            ("集齐 5 枚蛋，解锁破窗逃生", [(GOLD, "实时计数 5 / 5 恐龙蛋"), (CYAN, "未集齐时破窗保持锁定"), (VIOLET, "集齐后抵达出口即通关")]),
        ],
        "en": [
            ("Block out warehouse and eggs", [(CYAN, "Player starts in hallway"), (GOLD, "Place 5 eggs across rooms"), (VIOLET, "Broken lobby window = exit")]),
            ("Press Q to drop a sound lure", [(VIOLET, "Key Q stamps sound spot"), (CORAL, "Predator walks to the spot"), (CYAN, "Slip away while it checks")]),
            ("Press C to hide under shelves", [(CYAN, "Crouch lowers eye height"), (CORAL, "Low shelf blocks sightline"), (GOLD, "Survive close passes")]),
            ("Wire 3-state predator AI", [(CYAN, "PATROL along waypoints"), (VIOLET, "INVESTIGATE Q sound spot"), (CORAL, "CHASE on direct sight")]),
            ("Collect 5 eggs to unlock exit", [(GOLD, "Track 5 / 5 eggs live"), (CYAN, "Exit stays locked before 5"), (VIOLET, "Reach lobby window to win")]),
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
    files = generate_all(root / "docs" / "assets" / "media" / "guides")
    print(f"Generated {len(files)} SVG diagrams.")
