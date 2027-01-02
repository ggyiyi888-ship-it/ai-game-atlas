"""Author and merge 4 bilingual 5-step deep guides for flagship Grok 5 projects into data/deep_guides.json."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.grok5_guide_svgs import generate_all as generate_svgs


def has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff\uf900-\ufaff]", text))

GUIDES: dict[str, dict] = {
    "brick-nyc": {
        "zh": {
            "headline": "如何用通用积木算法，把整座曼哈顿拼成可走近看凸点的 3D 乐高世界？",
            "lead": "在 Brandon Barker 用 Grok 5 与 100 个智能体打造的《积木纽约》里，高空俯瞰是一整片曼哈顿天际线，按 V 落到街头后，连人行道上的微小积木凸点都清晰可见。它真正的难点不是堆几千个方块，而是写出一个通用转换函数：给定任意建筑长宽高，自动生成错缝砖层、顶部凸点与高空/街头双视角。",
            "quick_start": {
                "difficulty": "中级（适合学过基础 HTML/JS 的开发者）",
                "time_estimate": "30–45 分钟（5 步递进完成单文件原型）",
                "tools": "现代浏览器 + 任意 AI 编程助手 + Three.js CDN",
                "run_cmd": "单文件 index.html，双击或用 python -m http.server 打开即可",
            },
            "sections": [
                [
                    "先抽象建筑体块，再写通用转积木函数",
                    "不要一开始就试图硬编码每块积木的坐标。先把每栋楼抽象成最干净的参数对象：位置 (x, z)、宽 w、深 d、高 h 和主色。只要建筑数据与积木网格彻底解耦，后面改高一栋楼、增删建筑或导入真实街区轮廓时，转换函数就能无痛复用，不会牵一发而动全身。",
                ],
                [
                    "奇数层错开半砖：让立体块瞬间像真实积木",
                    "真实乐高墙面之所以有咬合感，秘诀在于“错缝”。偶数层从 0 开始按标准砖长平铺，奇数层整体偏移半块砖，并在墙角自动截断为半砖。只加这几行奇偶分支，远看轮廓依然规整，近看立刻出现手工拼砌的真实质感。",
                ],
                [
                    "用 InstancedMesh 把上千颗凸点压成 1 次绘制调用",
                    "如果给每颗积木凸点都单独 new 一个 Three.js Mesh，几栋楼就能把浏览器帧率拖垮。正确做法是只创建 1 份圆柱几何体和 1 份材质，再用 THREE.InstancedMesh 一次性写入所有凸点的变换矩阵，GPU 单次 Draw Call 就能渲染成千上万颗凸点。",
                ],
                [
                    "双相机尺度感：高空看轮廓，街头看凸点",
                    "《积木纽约》最惊艳的瞬间是按 V 从帝国大厦上空降落到人行道。高空使用轨道相机（OrbitControls）俯瞰天际线，街头则切换为第一人称高度并启用 WASD 漫游。同一个场景在两种尺度下都成立，说明几何比例和细节密度都经得起检验。",
                ],
            ],
            "takeaways": [
                "先用参数化长方体定义建筑数据，再通过纯函数转成积木网格，改动单栋楼高绝不影响其他建筑。",
                "砖层奇偶错缝（+0.5 砖宽）加墙角裁齐，是 3D 体素从“像素块”升级成“乐高积木”的分水岭。",
                "大量重复小零件（积木凸点、窗户）必须使用 THREE.InstancedMesh 合批，避免 Draw Call 爆炸。",
                "用 V 键切换高空俯瞰与街头 WASD 漫游，一套场景即可验证宏观轮廓与微观细节。",
            ],
            "file_map": [
                ["buildings[] 数据表", "建筑参数定义", "存储每栋楼的 id、坐标、长宽高与配色，与渲染解耦。"],
                ["buildBrickTower(spec)", "核心错缝转换函数", "按层高遍历外墙，偶数层齐平、奇数层错开半砖并裁齐转角。"],
                ["StudInstancer", "顶部凸点合批器", "用单个 InstancedMesh 收集所有顶面凸点矩阵并一次提交 GPU。"],
                ["CameraRig (AIR / WASD)", "双视角控制器", "按 V 平滑切换高空轨道视角与街头第一人称行走视角。"],
            ],
            "build_steps": [
                {
                    "title": "先用参数化长方体搭出三栋楼",
                    "goal": "把建筑尺寸抽成独立数据，搭好基础 Three.js 场景与光照。",
                    "explanation": "先把“数据”和“积木化渲染”拆开。只要三栋楼各自拥有独立的长宽高参数，后续替换成积木墙时就不需要重写场景布局。",
                    "prompt": "做一个单文件 Three.js 网页练习《积木街区》，所有代码写在 index.html（通过 CDN 引入 Three.js 和 OrbitControls）。在深色地面上用数组定义三栋楼 B1(4x4x6)、B2(6x5x12)、B3(4x4x8)，先用半透明长方体线框渲染它们的包围盒，配上平行光、环境光和鼠标拖动/缩放控制，右上角显示每栋楼的当前高度参数。",
                    "verify": "打开页面能看到三栋不同高度的半透明线框楼房，鼠标可以自由旋转和缩放，右上角清楚列出 B1/B2/B3 的长宽高数值。",
                    "image": "assets/media/guides/brick-nyc-zh-1.svg",
                    "image_caption": "先用长方体搭出三栋楼 · B1 / B2 / B3 尺寸独立",
                },
                {
                    "title": "写出通用函数，把楼房拼成错缝砖层",
                    "goal": "按层高生成外墙积木，奇数层自动错开半砖且墙角不悬空。",
                    "explanation": "只给每栋楼的四面外墙铺砖，内部留空省性能。偶数层从起点整砖排布，奇数层先放半砖再铺整砖，墙面立刻出现真实的积木咬合感。",
                    "prompt": "继续修改同一个 index.html。写一个通用函数 buildBrickBuilding(spec)，接收任意建筑的宽高深参数，把原来的线框替换成一层层实体积木外墙。标准砖宽 1、高 0.6、深 0.5；偶数层齐平排列，奇数层横向错开 0.5 砖宽并在墙角自动补半砖，砖块之间保留极细缝隙以便看清边界。",
                    "verify": "三栋楼都变成实体积木墙，拉近镜头能清楚看到奇数层与偶数层错缝咬合，所有转角对齐且没有砖块伸出墙外。",
                    "image": "assets/media/guides/brick-nyc-zh-2.svg",
                    "image_caption": "按层错缝拼出积木墙 · 奇数层自动错开半砖",
                },
                {
                    "title": "用 InstancedMesh 给所有顶层铺上积木凸点",
                    "goal": "一次 Draw Call 渲染全部顶部凸点，保证拉近看细节也流畅。",
                    "explanation": "凸点是乐高辨识度的灵魂，但数量动辄上千。用 InstancedMesh 把全部圆柱凸点合并成一次绘制，性能和细节兼得。",
                    "prompt": "继续修改 index.html。给每栋楼最顶层的所有积木顶面添加圆柱形积木凸点，全部凸点必须共用一个 CylinderGeometry 和一个 THREE.InstancedMesh（不要为单个凸点创建独立 Mesh）。在左上角叠加一个小 HUD，实时显示总砖块数、凸点总数和当前 Draw Call 次数。",
                    "verify": "缩放靠近楼顶时每个砖块上都有整齐的圆形凸点，左上角 HUD 显示凸点数超过 100 但整体 Draw Call 始终保持在个位数。",
                    "image": "assets/media/guides/brick-nyc-zh-3.svg",
                    "image_caption": "InstancedMesh 合批凸点 · 千颗细节仅 1 次绘制",
                },
                {
                    "title": "按 V 从高空俯瞰切到街头 WASD 漫游",
                    "goal": "同时验证天际线轮廓和人行道近景两种尺度。",
                    "explanation": "高空视角用来检查城市天际线，街头视角把相机降到人眼高度，让你像在《积木纽约》里一样贴着积木墙穿行。",
                    "prompt": "继续修改 index.html。增加双相机模式：默认 AIR 轨道俯瞰模式；按 V 键平滑过渡到 STREET 街头模式，相机落到地面高度 y=1.2，支持 WASD 前后左右行走和鼠标拖拽环视，按 Shift 加快移动速度。再次按 V 切回高空俯瞰，并在 HUD 显示当前模式。",
                    "verify": "按 V 后镜头顺滑落到街道高度，用 WASD 可以走到任意楼下抬头看错缝砖墙，再按 V 能顺利回到高空全景。",
                    "image": "assets/media/guides/brick-nyc-zh-4.svg",
                    "image_caption": "按 V 切换双视角 · 高空天际线到街头漫游",
                },
                {
                    "title": "加高度滑杆，验证改一栋楼只重算这一栋",
                    "goal": "通过运行时改参数，证明转换函数完全通用且各建筑互不干扰。",
                    "explanation": "最好的验收方法不是肉眼看，而是动态修改 B2 的层数：只有 B2 的砖层和顶面凸点自动增减，B1 和 B3 纹丝不动。",
                    "prompt": "继续修改 index.html。在右上角给 B2 加上一个“高度层数”滑杆（范围 4 到 20 层）和“+4 层 / -4 层”按钮。调整时先正确 dispose 旧网格，只调用 buildBrickBuilding 重新生成 B2 的砖墙和顶面凸点，不得重建 B1 和 B3，并在 HUD 记录 B1/B2/B3 各自的重建次数。",
                    "verify": "点击 B2 的 +4 层按钮，B2 立刻向上多出 4 层错缝积木且凸点同步上移，HUD 显示 B2 重建次数加 1，而 B1 和 B3 重建次数保持为 1。",
                    "image": "assets/media/guides/brick-nyc-zh-5.svg",
                    "image_caption": "单栋参数化重建 · 改 B2 高度不影响另两栋",
                },
            ],
            "pitfalls": [
                ["转角处砖块重叠或悬空一截", "奇数层起始偏移 0.5 砖宽时，首尾必须单独裁成半砖，确保墙体总长度严格等于建筑宽或深。"],
                ["凸点太多导致页面掉帧卡顿", "检查循环里是否不小心 new THREE.Mesh；所有凸点必须写入同一个 InstancedMesh 并标记 instanceMatrix.needsUpdate = true。"],
                ["切到街头模式后键盘 WASD 失灵", "确保监听 window 的 keydown/keyup，并在街头模式禁用 OrbitControls 的键盘拦截。"],
                ["调高度滑杆后旧楼残留重影", "重建单栋楼前必须先把旧的 Group 从 scene.remove，并调用几何体与实例网格的 dispose()。"],
            ],
        },
        "en": {
            "headline": "How to build a general 3D brick converter that scales from skyline to sidewalk studs",
            "lead": "In Brandon Barker's Brick New York built with Grok 5 and 100 agents, Manhattan reads as a sweeping skyline from above and dissolves into crisp sidewalk studs the moment you press V. The engineering secret is not placing thousands of blocks by hand, but writing one parametric converter that turns any building box into staggered brick courses, instanced studs, and a dual-scale camera.",
            "quick_start": {
                "difficulty": "Intermediate (basic HTML/JS & Three.js)",
                "time_estimate": "30-45 min (5 progressive steps in one file)",
                "tools": "Modern browser + AI coding assistant + Three.js CDN",
                "run_cmd": "Single index.html file, open via python -m http.server",
            },
            "sections": [
                [
                    "Decouple building dimensions from brick geometry",
                    "Never hard-code individual brick coordinates. Represent each tower as a clean specification object holding position (x, z), width, depth, height, and palette. Once data is separated from mesh generation, editing a tower height or adding an entire city block reuses the exact same converter without touching scene layout code.",
                ],
                [
                    "Offset odd rows by half a brick for true interlocking walls",
                    "What separates a real LEGO wall from a plain voxel cube is staggered masonry. Even courses start flush at zero, while odd courses shift by half a brick and trim both ends into half-bricks so corners remain crisp. Those few lines of parity math turn flat boxes into tactile architecture.",
                ],
                [
                    "Batch thousands of top studs into one InstancedMesh draw call",
                    "Spawning an individual Three.js Mesh for every stud quickly stalls the browser. Instead, share a single CylinderGeometry and material inside one THREE.InstancedMesh, writing each stud's matrix in a loop. The GPU draws thousands of studs in a single draw call at a steady 60 fps.",
                ],
                [
                    "Verify both macro skyline and micro detail with a V-key camera rig",
                    "Brick New York's signature moment is dropping from above the Empire State Building onto the sidewalk. Pairing an aerial OrbitControls overview with a street-level WASD walk mode lets you test silhouette readability from afar and stud density up close inside the same scene.",
                ],
            ],
            "takeaways": [
                "Store buildings as parametric box specs so a single converter function generates every wall and roof.",
                "Stagger odd courses by 0.5 brick width and trim corners to achieve authentic interlocking seams.",
                "Use THREE.InstancedMesh for repeating studs so detail scales to thousands of pieces in one draw call.",
                "Toggle between aerial orbit and street WASD with V to verify both skyline composition and close-up craft.",
            ],
            "file_map": [
                ["buildings[] spec list", "Parametric tower data", "Holds id, coordinates, dimensions, and colors cleanly decoupled from rendering."],
                ["buildBrickBuilding(spec)", "Staggered wall converter", "Iterates perimeter rows, shifting odd courses by half a brick and trimming corners."],
                ["StudInstancer", "InstancedMesh batcher", "Packs every top-row stud transform into one GPU instanced draw call."],
                ["CameraRig (AIR / STREET)", "Dual-scale camera", "Smoothly switches between aerial orbit and ground-level WASD exploration via V."],
            ],
            "build_steps": [
                {
                    "title": "Block out three parametric towers",
                    "goal": "Separate tower dimensions from rendering and set up lighting plus orbit controls.",
                    "explanation": "Start with plain wireframe boxes driven by a spec array. Keeping width, depth, and height as clean numbers ensures the brick converter drops in cleanly next.",
                    "prompt": "Create a single-file Three.js exercise called Brick Block in index.html (loading Three.js and OrbitControls from CDN). Define three buildings in an array: B1(4x4x6), B2(6x5x12), and B3(4x4x8). Render them first as translucent wireframe boxes on a dark ground plane with directional and ambient light, orbit/zoom controls, and a top-right HUD listing each tower's dimensions.",
                    "verify": "Three wireframe boxes of different heights appear on screen, orbit and zoom work smoothly, and the HUD lists exact dimensions for B1, B2, and B3.",
                    "image": "assets/media/guides/brick-nyc-en-1.svg",
                    "image_caption": "Block out three buildings first - independent B1 / B2 / B3 specs",
                },
                {
                    "title": "Write one converter for staggered brick rows",
                    "goal": "Replace wireframes with hollow perimeter brick walls where odd courses shift by half a brick.",
                    "explanation": "Only build exterior walls to save geometry. Starting odd rows with a half-brick creates classic running-bond masonry while keeping every corner flush.",
                    "prompt": "Update the same index.html. Write one reusable function buildBrickBuilding(spec) that converts any tower's width, depth, and height into layered perimeter bricks (unit width 1, height 0.6, depth 0.5). Keep even rows aligned and offset odd rows by 0.5 width, trimming corner bricks so nothing overhangs, with a subtle seam gap between bricks.",
                    "verify": "All three towers render as solid brick walls; zooming in clearly reveals staggered even/odd rows and flush corners with zero overhanging bricks.",
                    "image": "assets/media/guides/brick-nyc-en-2.svg",
                    "image_caption": "Stagger brick rows by half - flush corners with one shared builder",
                },
                {
                    "title": "Add top-row studs with a single InstancedMesh",
                    "goal": "Render hundreds of cylindrical studs in one draw call for crisp close-ups.",
                    "explanation": "Studs instantly sell the brick illusion. Batching them into one InstancedMesh keeps frame times flat even when you scale up to dozens of towers.",
                    "prompt": "Update index.html. Place cylindrical studs across the top face of the top course on every building using one shared CylinderGeometry and a single THREE.InstancedMesh (never create a separate Mesh per stud). Add a top-left HUD displaying total bricks, total studs, and renderer.info.render.calls.",
                    "verify": "Zooming to any roof shows crisp rows of studs, and the HUD reports over 100 studs while draw calls stay in single digits.",
                    "image": "assets/media/guides/brick-nyc-en-3.svg",
                    "image_caption": "Add top studs via instancing - single draw call at 60 fps",
                },
                {
                    "title": "Toggle aerial overview and street WASD with V",
                    "goal": "Verify skyline proportions from the air and brick seams from the sidewalk.",
                    "explanation": "A single key press transitions the camera from bird's-eye orbit to eye-level walking so you can inspect the street like Brick New York.",
                    "prompt": "Update index.html to support two camera modes. Default to AIR orbit view; pressing V smoothly transitions to STREET mode at eye height y=1.2 with WASD walking, Shift sprint, and mouse-drag look. Pressing V again returns to AIR mode, and the HUD displays the active mode.",
                    "verify": "Pressing V drops the camera smoothly to street level, WASD walks right up to the staggered walls, and pressing V again restores the aerial skyline.",
                    "image": "assets/media/guides/brick-nyc-en-4.svg",
                    "image_caption": "Press V for aerial to street - test both skyline and sidewalk",
                },
                {
                    "title": "Rebuild one tower parametrically without touching others",
                    "goal": "Prove the converter is isolated and dynamic by resizing only B2 at runtime.",
                    "explanation": "Changing B2's height live tests both memory cleanup and modular design: B2 gains or loses rows and moves its roof studs while B1 and B3 stay untouched.",
                    "prompt": "Update index.html to add a height slider (4 to 20 rows) and +4 / -4 buttons for B2 only. When adjusted, properly remove and dispose B2's previous group, rebuild only B2 via buildBrickBuilding, update its top studs, leave B1 and B3 untouched, and show per-building rebuild counters in the HUD.",
                    "verify": "Clicking +4 on B2 immediately adds four staggered courses and lifts its studs; B2's rebuild counter increments while B1 and B3 remain at 1.",
                    "image": "assets/media/guides/brick-nyc-en-5.svg",
                    "image_caption": "Rebuild one tower parametrically - B2 updates while B1 and B3 stay intact",
                },
            ],
            "pitfalls": [
                ["Overhanging bricks at corners on odd rows", "Start and end odd perimeter runs with half-bricks so the total course length matches the exact wall dimension."],
                ["Frame rate drops as stud count grows", "Verify you are writing transforms into one InstancedMesh and setting instanceMatrix.needsUpdate = true instead of creating individual Meshes."],
                ["WASD stops responding in street mode", "Attach key listeners to window and disable OrbitControls while STREET mode is active."],
                ["Ghost meshes remain after resizing B2", "Remove the old tower group from the scene and call dispose() on its geometries before adding the rebuilt mesh."],
            ],
        },
    },
    "chomp-kart": {
        "zh": {
            "headline": "把“大鱼吃小鱼”搬上环形赛道：Chomp Kart 吞噬与分裂博弈拆解",
            "lead": "xQc 在直播中玩疯的 Grok 5 游戏《Chomp Kart》把卡丁车竞速和 Agar.io 吞噬融为一体：吃掉路上的彩色能量点变大，按空格分裂扑向逃跑的小车，却也可能因为分身过小反被对手一口吞掉。下面用 5 个递进步骤，从零写出这套“质量缩放 + 吞噬门槛 + 分裂反杀”的核心机制。",
            "quick_start": {
                "difficulty": "入门到中级（单文件 Canvas 2D 即可验证核心玩法）",
                "time_estimate": "25–40 分钟（5 步完整可玩）",
                "tools": "现代浏览器 + 任意 AI 编程助手",
                "run_cmd": "单文件 index.html，浏览器直接打开即可运行",
            },
            "sections": [
                [
                    "为什么车体半径必须按质量的平方根增长？",
                    "新手最容易犯的错是让 radius = mass，结果吃 10 颗豆子车就大得塞满整条赛道。物理面积与半径的平方成正比，所以必须用 radius = base * Math.sqrt(mass) 缩放：前期成长肉眼可见，后期变大依然保持视野可读，同时还能顺理成章让大车转向更沉、小车更灵活。",
                ],
                [
                    "1.15 倍吞噬门槛：消灭“差不多大谁吃谁”的扯皮",
                    "如果两辆质量分别为 30 和 31 的车一擦肩就秒杀，玩家会觉得判定极不公平。设定明确门槛：只有当大车质量 >= 小车质量的 1.15 倍且中心距小于两车半径差时才触发吞噬；体型接近时只做弹性弹开。这个微小阈值瞬间把追逐变成清晰的资源计算。",
                ],
                [
                    "分裂扑击的双刃剑：瞬间爆发与反杀风险",
                    "按空格分裂是整个游戏最上头的博弈点：把当前质量一分为二，前半身获得向前冲刺的速度去追残血小车。但如果你的总质量是 60、对手是 35，分裂后两辆车各只剩 30——扑空瞬间，猎人就会变成对手的猎物。",
                ],
                [
                    "漂移脱险与合体冷却：闭环整场节奏",
                    "被巨无霸车堵在弯道时，按 Shift 漂移可以牺牲一点直线速度换取急转弯切内线；而分裂出去的两辆车需要在 5 秒合体冷却结束后才能重新融合。攻（分裂）与守（漂移）加上冷却窗口，构成完整的竞技循环。",
                ],
            ],
            "takeaways": [
                "车体半径采用 k * sqrt(mass) 缩放，保证前中期成长明显、后期不遮挡赛道。",
                "吞噬判定必须设 1.15 倍质量门槛，避免质量几乎相等时产生莫名其妙的互相秒杀。",
                "空格分裂把质量平分并给前半身冲刺速度，刻意制造“扑空反被吞”的高张力博弈。",
                "Shift 漂移与 5 秒合体冷却共同控制节奏，让小车有操作空间、大车有决策成本。",
            ],
            "file_map": [
                ["TrackLoop", "环形闭合赛道与能量点", "绘制椭圆/环形公路、边界约束以及定时刷新的 20 颗能量点。"],
                ["KartEntity", "质量与平方根半径模型", "维护 mass、radius = k * sqrt(mass)、速度与转向惯性。"],
                ["resolveChomp()", "吞噬与弹开裁判", "检测 1.15 倍质量门槛，触发吸收质量或等体碰撞弹开。"],
                ["splitAndMerge()", "分裂扑击与合体冷却", "处理空格质量平分、冲刺冲量以及 5 秒冷却后的自动融合。"],
            ],
            "build_steps": [
                {
                    "title": "画一条环形赛道和 20 颗彩色能量点",
                    "goal": "搭出流畅的俯视卡丁车驾驶循环与随机刷新的能量点。",
                    "explanation": "先把“开车”手感做顺，环形赛道让两辆车天然会反复相遇，不需要复杂的关卡设计就能自然产生追逐。",
                    "prompt": "用单文件 HTML 和 Canvas 2D 做一个俯视练习《吞噬卡丁车》。画一条宽阔的深色闭合环形赛道和中心虚线，放一辆青色玩家卡丁车（WASD 或方向键加速转向，带柔和惯性）和 20 颗均匀分布在赛道上的彩色小圆点。玩家压过圆点后圆点消失并在赛道随机位置重生，顶部显示已吃点数。",
                    "verify": "玩家卡丁车能沿环形赛道顺滑行驶且不会飞出外墙，吃掉彩色圆点后计数实时加 1，赛道上始终保持 20 颗点。",
                    "image": "assets/media/guides/chomp-kart-zh-1.svg",
                    "image_caption": "先画环形赛道和彩色能量点 · 跑通驾驶与吃点循环",
                },
                {
                    "title": "引入质量系统，让半径按平方根放大",
                    "goal": "实现 radius = k * Math.sqrt(mass)，同时让车越重极速略降。",
                    "explanation": "把“质量”和“显示半径”分开存。用平方根公式控制体型增长，再在车身上直接标出当前质量数字，方便肉眼验证大小关系。",
                    "prompt": "继续修改同一个文件。给卡丁车增加 mass 属性（初始 10），每吃一颗点 mass 加 2。车体半径严格按 radius = 5.5 * Math.sqrt(mass) 计算，并在车中心醒目显示当前 mass 数值。随着 mass 增大，最大转向速度略微变慢，但保持好操控。同时在赛道加入一辆沿轨道巡航并会吃点的红色 AI 对手车（初始 mass 18）。",
                    "verify": "吃掉 10 颗点后玩家 mass 升到 30，车体明显变大但仍宽裕地停在车道内；车身实时显示质量数字，红车也会边跑边变大。",
                    "image": "assets/media/guides/chomp-kart-zh-2.svg",
                    "image_caption": "半径按 sqrt(mass) 增长 · 成长清晰不撑爆赛道",
                },
                {
                    "title": "加入 1.15 倍质量门槛的吞噬判定",
                    "goal": "大车明显超过小车时才吞并，体型接近时只弹开。",
                    "explanation": "用清晰的数学门槛替代模糊碰撞。同时把两车的质量比值显示在顶部 HUD，方便测试刚好低于 1.15 倍和超过 1.15 倍时的不同结果。",
                    "prompt": "继续修改同一个文件。编写碰撞判定 resolveChomp(a, b)：当两车重叠且较大者质量 >= 较小者质量的 1.15 倍时，大车吞并小车并吸收其 80% 质量，被吞车 2 秒后以初始 mass 10 在对面直道重生；若质量比小于 1.15 倍，两车仅弹性弹开并显示“体型接近”提示。顶部 HUD 显示当前双方质量比。",
                    "verify": "玩家 mass 20 撞红车 mass 18 时两车弹开；玩家吃到 mass 22 后（22/18 >= 1.15）再撞红车，红车被瞬间吞并且玩家质量暴涨。",
                    "image": "assets/media/guides/chomp-kart-zh-3.svg",
                    "image_caption": "1.15 倍吞噬门槛 · 明显占优才吞并，接近只弹开",
                },
                {
                    "title": "按空格分裂扑击，验证优势瞬间反转",
                    "goal": "实现质量平分与向前冲刺，测试分裂过小反被吞的博弈场景。",
                    "explanation": "分裂让追击有了爆发手段，但也把自己的单车质量腰斩。加一个预设按钮专门测试“60 分裂打 35 反被吃”的经典局面。",
                    "prompt": "继续修改同一个文件。玩家支持维护多个分身车（上限 2 辆）。当单车 mass >= 24 时按空格触发分裂：原车质量平分给两辆车，新分身沿车头方向获得一段向前冲刺速度。增加一个“反杀测试”按钮：一键把玩家设为 mass 60、红车设为 mass 35 并摆在前方不远处。测试分裂后两辆 30 的车反而低于红车 35，撞上会被红车反吞。",
                    "verify": "点击“反杀测试”后，不分裂直接撞可轻松吞掉 35 的红车；若按空格分裂成两辆 30 扑过去，扑空或正面撞上反而会被 35 的红车吃掉。",
                    "image": "assets/media/guides/chomp-kart-zh-4.svg",
                    "image_caption": "空格分裂扑击 · 60 变 30+30，面对 35 反而变猎物",
                },
                {
                    "title": "加上 Shift 漂移甩尾与 5 秒合体冷却",
                    "goal": "完善逃生操作与分身重新融合，形成完整对战闭环。",
                    "explanation": "给小车一条活路（Shift 急转漂移），给分裂后的玩家一个回归强势期的倒计时（5 秒合体），整场对局的节奏立刻立体起来。",
                    "prompt": "继续修改同一个文件。按住 Shift 启用漂移：转向角速度提升 1.8 倍，车尾留下短暂胎痕火花，帮助小车贴内弯甩开大车。同时给分裂出的两辆车加上 5.0 秒合体冷却倒计时（显示在 HUD）；倒计时归零后两辆车互相靠拢并合并回一辆，质量相加。补齐暂停与重置按钮。",
                    "verify": "按住 Shift 过弯明显更紧且有胎痕；分裂后 HUD 从 5.0s 倒数，冷却内两车不会立刻重合，归零后自动吸回一辆大车。",
                    "image": "assets/media/guides/chomp-kart-zh-5.svg",
                    "image_caption": "Shift 漂移与 5 秒合体冷却 · 完整攻防节奏闭环",
                },
            ],
            "pitfalls": [
                ["吃几颗点车就大得看不见路", "不要把半径与质量线性挂钩，必须用 Math.sqrt(mass) 乘以较小系数。"],
                ["分裂瞬间两个分身立刻互相吞噬或立刻合体", "分裂判定要跳过同阵营吞噬，并给新分身设置 mergeCooldown = 5.0 秒。"],
                ["高速冲刺时卡丁车直接穿出赛道外墙", "在每帧位置更新后用赛道内外椭圆半径做位置钳制，并把法向速度清零。"],
                ["两车质量刚接近时不停抖动卡死", "弹开时除了反转法向速度，还要立刻把两车沿连线推开到半径之和以外。"],
            ],
        },
        "en": {
            "headline": "Putting Agar.io onto a race track: inside Chomp Kart's mass-scaling and split-lunge loop",
            "lead": "The viral Grok 5 hit Chomp Kart fuses kart racing with mass-absorption combat: scoop up dots to grow, hit Space to split and lunge at fleeing rivals, and risk turning yourself into prey if your halves end up smaller than the target. These five progressive steps build the full loop from scratch in one HTML file.",
            "quick_start": {
                "difficulty": "Beginner to Intermediate (single-file Canvas 2D)",
                "time_estimate": "25-40 min (5 playable checkpoints)",
                "tools": "Modern browser + AI coding assistant",
                "run_cmd": "Single index.html file, open directly in any browser",
            },
            "sections": [
                [
                    "Why kart radius must scale with the square root of mass",
                    "Mapping radius linearly to mass makes a kart swallow the entire track after ten pickups. Because 2D area scales with radius squared, setting radius = k * Math.sqrt(mass) gives punchy early growth while keeping late-game arenas readable and naturally making heavier karts feel weightier in corners.",
                ],
                [
                    "The 1.15x chomp threshold eliminates unfair coin-flip kills",
                    "When a mass-31 kart instantly deletes a mass-30 rival on a grazing touch, chases feel arbitrary. Requiring the larger kart to exceed 1.15x the smaller kart's mass turns every encounter into legible risk math: near-equal karts bounce off each other until one collects enough dots to cross the line.",
                ],
                [
                    "Split-lunge as a double-edged sword",
                    "Pressing Space halves your mass and launches the front half forward to catch a fleeing target. Yet splitting a mass-60 kart into two 30s against a mass-35 rival instantly flips who is hunter and who is prey. That single rule drives all of Chomp Kart's highlight moments.",
                ],
                [
                    "Closing the tactical loop with Shift drift and merge cooldowns",
                    "Giving smaller karts a tight Shift drift lets skilled drivers hug the apex and escape giants. Pairing splits with a five-second merge cooldown ensures a missed lunge leaves you genuinely vulnerable before your halves reunite into a heavyweight again.",
                ],
            ],
            "takeaways": [
                "Scale kart radius by k * sqrt(mass) so growth feels rewarding without choking the track.",
                "Enforce a 1.15x mass advantage before allowing a chomp; bounce near-equal karts apart.",
                "Split-lunging halves mass to burst forward, creating instant hunter-to-prey reversals.",
                "Shift drifting and a 5-second merge timer balance offense, defense, and recovery.",
            ],
            "file_map": [
                ["TrackLoop", "Closed loop & pickups", "Draws the oval circuit, clamps karts to the track, and respawns 20 colored dots."],
                ["KartEntity", "Mass & sqrt radius model", "Tracks mass, radius = k * sqrt(mass), velocity, and weight-scaled turning."],
                ["resolveChomp()", "1.15x chomp referee", "Applies engulfment when mass ratio >= 1.15 or elastic separation otherwise."],
                ["splitAndMerge()", "Split lunge & merge timer", "Handles Space mass halving, forward impulse, and the 5-second re-merge cooldown."],
            ],
            "build_steps": [
                {
                    "title": "Draw a closed loop track and 20 dots",
                    "goal": "Establish responsive kart steering and a steady stream of pickups.",
                    "explanation": "A closed loop guarantees repeated encounters without needing complex level streaming. Focus first on smooth steering and clean dot respawning.",
                    "prompt": "Build a single-file Canvas 2D top-down exercise called Chomp Kart in index.html. Draw a wide dark oval loop track with a dashed centerline, one cyan player kart controlled with WASD or arrow keys with gentle momentum, and 20 colored dots scattered along the road. Eating a dot increments a top counter and respawns the dot at a random point on the track.",
                    "verify": "The kart drives smoothly around the loop without leaving the road, eating dots increments the score, and 20 dots remain active on track.",
                    "image": "assets/media/guides/chomp-kart-en-1.svg",
                    "image_caption": "Draw a loop track and dots - verify smooth driving and respawns",
                },
                {
                    "title": "Scale radius by the square root of mass",
                    "goal": "Drive kart size from radius = k * Math.sqrt(mass) and add a roaming AI rival.",
                    "explanation": "Keep mass and visual radius separate, and render each kart's numeric mass right on its body so every size comparison is effortless to verify.",
                    "prompt": "Update the same index.html. Add a mass property (starting at 10; +2 per dot) and compute radius = 5.5 * Math.sqrt(mass). Draw the live mass number inside each kart. Slightly reduce turn rate as mass grows while keeping handling snappy. Add one red AI rival (starting at mass 18) that follows the loop and collects dots.",
                    "verify": "Eating 10 dots raises player mass to 30 with clear visual growth that still fits comfortably on the road, while the red AI kart also grows.",
                    "image": "assets/media/guides/chomp-kart-en-2.svg",
                    "image_caption": "Scale radius by sqrt of mass - readable growth at every size",
                },
                {
                    "title": "Enforce the 1.15x chomp threshold",
                    "goal": "Allow engulfment only when one kart clearly outweighs the other.",
                    "explanation": "Displaying the live mass ratio in the HUD lets you verify both sides of the 1.15x boundary by hand.",
                    "prompt": "Update index.html with resolveChomp(a, b). When two karts overlap and the heavier kart has mass >= 1.15 * lighter.mass, the heavier kart engulfs the lighter one, gains 80% of its mass, and the eaten kart respawns after 2 seconds at mass 10 across the track. Below 1.15x, bounce both karts apart and show a 'Too close' badge. Display the current mass ratio in the HUD.",
                    "verify": "A mass-20 player colliding with a mass-18 rival bounces off; growing to mass 22 (22/18 >= 1.15) lets the player chomp the rival cleanly.",
                    "image": "assets/media/guides/chomp-kart-en-3.svg",
                    "image_caption": "Enforce a 1.15x chomp rule - clear advantage engulfs, near-equal bounces",
                },
                {
                    "title": "Add Space split-lunge and test reversal",
                    "goal": "Halve mass to lunge ahead and prove a mistimed split reverses the advantage.",
                    "explanation": "Adding a dedicated preset button lets you immediately test the classic mass-60 splitting into two 30s against a mass-35 rival.",
                    "prompt": "Update index.html so the player can control up to 2 split karts. When mass >= 24, pressing Space halves mass into two karts and launches the front half forward with a burst of speed. Add a 'Reversal Test' button that sets player mass to 60 and rival mass to 35 nearby. Verify that splitting into two 30s lets the 35 rival chomp a half.",
                    "verify": "In Reversal Test, ramming without splitting chomps the 35 rival, whereas pressing Space splits you into 30+30 and lets the rival turn the tables.",
                    "image": "assets/media/guides/chomp-kart-en-4.svg",
                    "image_caption": "Split to lunge, risk reversal - 60 becomes 30+30 against a 35 rival",
                },
                {
                    "title": "Add Shift drift escape and 5-second merge",
                    "goal": "Give smaller karts a tight drift turn and reunite split halves after cooldown.",
                    "explanation": "Drifting rewards sharp cornering when outsized, while the five-second merge timer defines the exact vulnerability window after every lunge.",
                    "prompt": "Update index.html. Holding Shift activates drift mode: increase turn rate by 1.8x and leave brief skid marks so smaller karts can cut inside giants. Give split halves a 5.0-second merge cooldown shown in the HUD; once it hits zero, pull the halves together and merge their mass back into one kart. Add Pause and Reset buttons.",
                    "verify": "Holding Shift tightens turns with visible skid trails; after splitting, the HUD counts down from 5.0s and automatically merges both halves at zero.",
                    "image": "assets/media/guides/chomp-kart-en-5.svg",
                    "image_caption": "Add drift escape and re-merge - completes the 5s risk-reward loop",
                },
            ],
            "pitfalls": [
                ["Karts grow too large after a few dots", "Use Math.sqrt(mass) scaled by a modest constant instead of linear mass-to-radius mapping."],
                ["Split halves immediately eat each other or merge on frame one", "Skip friendly chomp checks and enforce a 5.0-second mergeCooldown before re-merging."],
                ["Lunge impulse launches karts off the track", "Clamp each kart's position against inner and outer track bounds every frame after integrating velocity."],
                ["Near-equal karts jitter and lock together", "Push overlapping karts outside the sum of their radii along the collision normal when bouncing."],
            ],
        },
    },
    "ghost-driver": {
        "zh": {
            "headline": "警车为什么会被隐身跑车甩掉？拆解 Ghost Driver 的记忆坐标与穿墙状态机",
            "lead": "Geoffrey Huntley 把一句推特创意直接喂给 Grok 5，做出了在太平洋海岸公路上飙车甩警的《Ghost Driver》。它最有意思的不是画红跑车，而是两个极简却严谨的状态设计：警车只追“最后看见的坐标”，以及“隐身持续时间”与“可用次数充能”必须拆开记账。",
            "quick_start": {
                "difficulty": "入门到中级（单文件 Canvas 即可完整复现逻辑）",
                "time_estimate": "25–35 分钟（5 步逐项验收）",
                "tools": "现代浏览器 + 任意 AI 编程助手",
                "run_cmd": "单文件 index.html，浏览器直接打开即可运行",
            },
            "sections": [
                [
                    "给追兵装上“记忆坐标”，而不是直接读玩家坐标",
                    "如果警车每帧直接读取 player.x，那不管你隐身多久，警车都像开了透视挂一样紧贴变道。正确做法是维护独立的 lastVisiblePos：玩家可见时每帧同步更新，一旦按空格隐身就冻结该坐标，并把它画成一颗黄色圆点——你一眼就能验证警车是不是老老实实扑向旧位置。",
                ],
                [
                    "隐身穿路障：用一个计时器干净地开关碰撞",
                    "面对横跨车道的封锁线，按空格不仅能让警车丢失视野，还能让车体进入短暂的“幽灵相位”。只要 ghostTimer > 0，就跳过路障碰撞检测并把车身渲染为半透明虚线轮廓；计时归零瞬间立刻恢复实体碰撞，容错与爽感都精确可控。",
                ],
                [
                    "把“持续时长”和“充能次数”彻底拆开",
                    "在开源版本 sim.js 里，隐身时长和可用次数是两条独立变量。持续时长决定你单次能穿过几道封锁线（例如 2 秒），充能次数（例如上限 3 格、每 6 秒回 1 格）则防止玩家无限连按空格。两条槽分开显示在 HUD 上，节奏张力立竿见影。",
                ],
            ],
            "takeaways": [
                "追兵只能追踪独立的 lastVisiblePos，隐身时冻结旧坐标，才能做出真实的“声东击西”甩尾。",
                "把 lastVisiblePos 可视化成屏幕上的小黄点，能一秒揪出隐身时坐标被偷偷覆盖的 Bug。",
                "用单一 ghostTimer > 0 统一驱动半透明视觉、视野丢失与路障穿墙，避免状态不同步。",
                "将单次隐身时长（timer）与使用次数（charges）分开记账，避免无限隐身破坏追逐紧张感。",
            ],
            "file_map": [
                ["HighwayScroller", "三车道公路与封锁线", "控制三车道变线、Shift 超速滚动与定时刷新的警车路障。"],
                ["PursuerMemory", "最后可见位置记忆", "维护 lastVisiblePos 黄点，仅在玩家非隐身时刷新目标坐标。"],
                ["GhostPhase", "隐身相位与穿墙判定", "管理 ghostTimer 倒计时、半透明虚线外观及路障碰撞豁免。"],
                ["ChargeSystem", "充能槽与冷却恢复", "独立管理 3 格隐身次数与自动充能进度条，防止无脑连按。"],
            ],
            "build_steps": [
                {
                    "title": "搭出三车道海岸公路、红色跑车与路障",
                    "goal": "先跑通 A/D 三车道变线、Shift 加速和路障碰撞判定。",
                    "explanation": "先把最基础的公路纵卷轴和车道切换做利落，确保撞到路障会明确提示碰撞，后面加隐身穿墙才看得出对比。",
                    "prompt": "用单文件 HTML 和 Canvas 2D 做一个俯视三车道公路练习《幽灵车手》。画三条清晰分道线和高速向后滚动的路面，一辆红色跑车位于下方，按 A/D 或左右键丝滑切换三车道，按住 Shift 提速并拉出尾焰。每隔 2 秒在上方随机 1 到 2 条车道生成红色封锁线向下移动，撞上时屏幕闪红并使碰撞计数加 1。",
                    "verify": "红车可在三条车道间顺滑切换，按住 Shift 路面明显提速，主动撞上封锁线时碰撞计数准确加 1。",
                    "image": "assets/media/guides/ghost-driver-zh-1.svg",
                    "image_caption": "三车道公路与封锁线 · 先跑通变线、加速与碰撞",
                },
                {
                    "title": "加入追击警车，并用黄点画出它的记忆坐标",
                    "goal": "让警车只追踪独立的 lastVisiblePos，而不是直接读玩家坐标。",
                    "explanation": "先把警车的“大脑”画在屏幕上。当玩家正常行驶时，黄点紧跟红车，警车持续向黄点所在车道靠拢。",
                    "prompt": "继续修改同一个文件。在红车后方加入一辆青色警车，维护一个独立对象 lastVisiblePos = { x, y }。只要玩家处于可见状态，每帧把玩家坐标复制给 lastVisiblePos，并在画布上把 lastVisiblePos 画成一个醒目的黄色圆点，用虚线连接警车和黄点。警车每帧只朝 lastVisiblePos.x 靠拢。",
                    "verify": "红车左右变道时，黄点紧跟着红车移动，后方警车立刻沿虚线跟进同一条车道。",
                    "image": "assets/media/guides/ghost-driver-zh-2.svg",
                    "image_caption": "警车追踪记忆坐标 · 黄点实时标出 lastVisiblePos",
                },
                {
                    "title": "按空格隐身 2 秒，验证变道时黄点留在原地",
                    "goal": "隐身期间冻结记忆坐标，让警车扑向你刚刚离开的旧车道。",
                    "explanation": "这是甩掉警车的核心一招：按空格隐身后迅速换道，你会亲眼看到黄点死死钉在旧车道上，警车傻傻开向空车道。",
                    "prompt": "继续修改同一个文件。按空格触发 2.0 秒隐身（ghostTimer = 2.0）。当 ghostTimer > 0 时，红车变成半透明紫色虚线轮廓，并且停止更新 lastVisiblePos。顶部显示当前隐身剩余秒数；隐身结束后立即恢复可见并重新刷新黄点。",
                    "verify": "按空格隐身后立刻从中间车道切到最右车道，黄点仍停在中间车道不动，警车继续驶向中间车道；2 秒后现身，黄点才跳到最右车道。",
                    "image": "assets/media/guides/ghost-driver-zh-3.svg",
                    "image_caption": "空格隐身甩尾 · 换道后黄点停在旧车道不动",
                },
                {
                    "title": "让隐身计时内可以直接穿过封锁线",
                    "goal": "用 ghostTimer > 0 豁免路障碰撞，并在倒计时结束瞬间恢复实体。",
                    "explanation": "把视野丢失和物理穿墙统一绑在同一个 ghostTimer 上，眼看要撞上三车道全封路障时按空格穿过去，瞬间做出爽快的超自然逃生感。",
                    "prompt": "继续修改同一个文件。修改路障碰撞检测：当 ghostTimer > 0 时跳过路障伤害，并在穿过路障瞬间触发“幽灵穿墙 +1”绿色浮动提示；一旦 ghostTimer <= 0 立刻恢复正常碰撞。偶尔生成横跨全部三条车道的“全封锁路障”，逼玩家必须靠隐身穿过。",
                    "verify": "面对全封锁路障时按空格穿过，碰撞计数不变且弹出穿墙提示；不按空格硬撞则碰撞计数照常加 1。",
                    "image": "assets/media/guides/ghost-driver-zh-4.svg",
                    "image_caption": "隐身穿墙豁免 · ghostTimer > 0 安全穿过全封锁线",
                },
                {
                    "title": "拆开“持续时长”与“3 格充能次数”并加上 HUD",
                    "goal": "防止无限隐身，构建有节奏的资源管理。",
                    "explanation": "单次持续时间决定你能穿多长，充能格数决定你能连用几次。两条槽分开渲染后，玩家必须权衡是留着穿封锁线还是用来甩警车。",
                    "prompt": "继续修改同一个文件。在左下角绘制双层仪表盘：上层是紫色“隐身持续槽”（单次 2.0 秒），下层是 3 格青色“充能次数”（初始 3/3）。每次按空格消耗 1 格且要求当前未在隐身中；当次数小于 3 时，每 6.0 秒自动回复 1 格并用虚线进度条提示下一格充能进度。次数为 0 时按空格闪烁提示“充能中”。",
                    "verify": "连用 3 次隐身后次数归零，此时按空格无法隐身并提示充能中；等待 6 秒自动恢复 1 格后可再次触发隐身。",
                    "image": "assets/media/guides/ghost-driver-zh-5.svg",
                    "image_caption": "持续时长与充能分离 · 3 格次数自动恢复保持紧张感",
                },
            ],
            "pitfalls": [
                ["隐身换道后黄点还是跟着红车走", "检查是不是把 player 对象直接赋给了 lastVisiblePos 引用；必须按值复制 { x: player.x, y: player.y }。"],
                ["还在隐身中连按空格把 3 格次数瞬间烧光", "触发条件必须同时检查 charges > 0 && ghostTimer <= 0。"],
                ["隐身最后一瞬间刚好卡在路障里被判撞死", "穿过路障时可以给该路障标记 passedByGhost = true，避免在车身刚出路障边缘的 1 帧误判。"],
                ["重置游戏后旧的充能计时器还在跑", "用主循环的 deltaTime 累加 rechargeTimer，不要用游离的 setInterval。"],
            ],
        },
        "en": {
            "headline": "Why police lose a vanishing sports car: inside Ghost Driver's memory dot and phase timer",
            "lead": "Geoffrey Huntley fed a single tweet about a supernatural red sports car straight into Grok 5 and got Ghost Driver. Beneath the coastal highway visuals sit two crisp engineering ideas: pursuers only chase a last-visible memory coordinate, and vanish duration is tracked separately from recharge slots.",
            "quick_start": {
                "difficulty": "Beginner to Intermediate (single-file Canvas 2D)",
                "time_estimate": "25-35 min (5 verifiable checkpoints)",
                "tools": "Modern browser + AI coding assistant",
                "run_cmd": "Single index.html file, open directly in any browser",
            },
            "sections": [
                [
                    "Give pursuers a memory dot instead of reading player coordinates",
                    "If police cars read player.x directly every frame, vanishing does nothing—they shadow every lane change like psychic robots. Storing a separate lastVisiblePos that freezes whenever ghostTimer > 0, and drawing it on screen as a yellow dot, lets you visually verify that pursuers truly steer toward your old lane.",
                ],
                [
                    "One timer drives both stealth and barrier phasing",
                    "Pressing Space just before a full-width roadblock feels electric because one state variable—ghostTimer > 0—simultaneously turns the car translucent, freezes police vision, and bypasses barrier collision. The moment the timer hits zero, solid physics snap back.",
                ],
                [
                    "Separate vanish duration from charge slots",
                    "In the open-source sim.js, how long a vanish lasts and how many charges you hold are independent variables. A 2-second timer caps how far you can phase in one burst, while 3 slowly recharging slots stop players from spamming Space and keep every highway stretch tense.",
                ],
            ],
            "takeaways": [
                "Pursuers must copy lastVisiblePos by value when visible and freeze it while the player vanishes.",
                "Drawing lastVisiblePos as a visible yellow dot catches accidental reference-aliasing bugs instantly.",
                "Tie translucent visuals, vision freeze, and barrier phasing to one ghostTimer > 0 condition.",
                "Track vanish duration and charge count separately so players manage cooldowns under pressure.",
            ],
            "file_map": [
                ["HighwayScroller", "3-lane road & roadblocks", "Handles A/D lane changes, Shift surge scrolling, and incoming barriers."],
                ["PursuerMemory", "Last-visible target", "Copies player coordinates into lastVisiblePos only while visible and renders the yellow dot."],
                ["GhostPhase", "Vanish & barrier phase", "Runs ghostTimer, translucent dashed rendering, and roadblock collision bypass."],
                ["ChargeSystem", "Separate charge slots", "Manages 3 vanish charges and delta-time recharging without stray timers."],
            ],
            "build_steps": [
                {
                    "title": "Build a 3-lane highway with roadblocks",
                    "goal": "Get crisp A/D lane switching, Shift surge speed, and barrier hit detection working first.",
                    "explanation": "A solid collision baseline makes the upcoming ghost-phasing step immediately obvious when you test it.",
                    "prompt": "Build a single-file Canvas 2D exercise called Ghost Driver in index.html. Draw a scrolling 3-lane coastal highway with a red sports car at the bottom that smoothly changes lanes with A/D (or left/right arrows) and surges faster while holding Shift. Every 2 seconds spawn red roadblock barriers across 1 or 2 lanes moving downward; colliding flashes the screen red and increments a Hits counter.",
                    "verify": "The red car changes lanes cleanly, Shift visibly speeds up scrolling, and hitting a barrier increments Hits by 1.",
                    "image": "assets/media/guides/ghost-driver-en-1.svg",
                    "image_caption": "Build a 3-lane highway chase - lane shifts, surge speed, and hits",
                },
                {
                    "title": "Add a pursuer that chases a visible memory dot",
                    "goal": "Make the police car steer toward lastVisiblePos rather than live player coordinates.",
                    "explanation": "Rendering the pursuer's memory on screen turns invisible AI state into an instant debugging instrument.",
                    "prompt": "Update the same index.html. Add a cyan police car trailing behind the player and a separate object lastVisiblePos = { x, y }. While the player is visible, copy the player's x and y into lastVisiblePos each frame, draw it as a bright yellow dot with a dashed line to the police car, and steer the police car strictly toward lastVisiblePos.x.",
                    "verify": "As the red car weaves across lanes, the yellow dot tracks it and the police car smoothly steers into the same lane.",
                    "image": "assets/media/guides/ghost-driver-en-2.svg",
                    "image_caption": "Track last visible position - yellow dot exposes pursuer memory",
                },
                {
                    "title": "Press Space to vanish and leave the dot behind",
                    "goal": "Freeze lastVisiblePos for 2 seconds so lane changes genuinely fool the pursuer.",
                    "explanation": "Vanishing and switching lanes proves the pursuer is obeying memory instead of cheating with live coordinates.",
                    "prompt": "Update index.html. Pressing Space triggers a 2.0-second vanish (ghostTimer = 2.0). While ghostTimer > 0, render the red car with a translucent purple dashed outline and stop updating lastVisiblePos. Show the live vanish countdown in the HUD; once ghostTimer reaches 0, resume updating the yellow dot.",
                    "verify": "Press Space and switch from the center lane to the right lane: the yellow dot stays pinned in the center lane and the police car steers into the empty lane until the 2s timer ends.",
                    "image": "assets/media/guides/ghost-driver-en-3.svg",
                    "image_caption": "Vanish with Space to juke - memory dot stays in the old lane",
                },
                {
                    "title": "Phase through roadblocks while the vanish timer runs",
                    "goal": "Use ghostTimer > 0 to bypass barrier collisions and snap solid physics back at zero.",
                    "explanation": "Adding occasional 3-lane full roadblocks turns ghost phasing from a neat trick into an essential survival tool.",
                    "prompt": "Update index.html. Skip roadblock collision whenever ghostTimer > 0 and pop up a green 'Phased +1' toast when passing cleanly through a barrier. Immediately restore solid collision at ghostTimer <= 0. Occasionally spawn a full 3-lane roadblock that can only be cleared by vanishing.",
                    "verify": "Pressing Space lets the car glide through a full 3-lane roadblock with zero Hits and a Phased toast; hitting it while visible increments Hits.",
                    "image": "assets/media/guides/ghost-driver-en-4.svg",
                    "image_caption": "Phase through barriers on timer - solid physics return at zero",
                },
                {
                    "title": "Split vanish duration from 3 recharging slots",
                    "goal": "Prevent infinite vanishing by tracking charges independently from duration.",
                    "explanation": "Showing the duration bar above the three charge blocks gives players immediate clarity on both remaining stealth time and available charges.",
                    "prompt": "Update index.html to render a two-part HUD in the bottom-left: a purple vanish timer bar (2.0s max) and 3 cyan charge blocks (starting at 3/3). Pressing Space consumes 1 charge only when charges > 0 and ghostTimer <= 0. Whenever charges < 3, recharge 1 slot every 6.0 seconds using deltaTime with a dashed progress outline. Flash 'Recharging' if Space is pressed at 0 charges.",
                    "verify": "Using vanish 3 times empties all charges and blocks a 4th press with a Recharging notice; waiting 6 seconds restores 1 slot and re-enables Space.",
                    "image": "assets/media/guides/ghost-driver-en-5.svg",
                    "image_caption": "Split duration from charges - 3 slots preserve escape tension",
                },
            ],
            "pitfalls": [
                ["Yellow dot still follows the car while vanished", "Copy x and y by value instead of assigning lastVisiblePos = player."],
                ["Mashing Space drains all 3 charges during one vanish", "Guard activation with charges > 0 && ghostTimer <= 0."],
                ["Ghost timer expires mid-barrier and triggers a cheap hit", "Flag barriers already phased through so a 1-frame overlap on exit does not penalize the player."],
                ["Recharge ticks keep firing after Reset", "Accumulate recharge progress with deltaTime in the main loop instead of setInterval."],
            ],
        },
    },
    "horror-dino-game": {
        "zh": {
            "headline": "按 Q 引开捕食者、按 C 钻进矮架：单文件《别动 · 恐龙生存》声源潜行拆解",
            "lead": "@bebuu_ai 用 Grok 5 把整款 3D 恐龙潜行逃生游戏塞进了一个单 HTML 文件里。它的核心魅力不是吓人的贴图，而是一套极其清晰的听觉与视觉潜行系统：按 Q 主动发出叫声留下一枚“声源诱饵”，再按 C 蹲下钻进矮货架阻断视线，趁恐龙去检查旧位置时集齐 5 枚蛋破窗逃生。",
            "quick_start": {
                "difficulty": "入门到中级（俯视 2D 原型 30 分钟跑通全部 AI 与潜行规则）",
                "time_estimate": "30–40 分钟（5 步完整闭环）",
                "tools": "现代浏览器 + 任意 AI 编程助手",
                "run_cmd": "单文件 index.html，双击即可在浏览器运行",
            },
            "sections": [
                [
                    "声源诱饵（Key Q）：把“发出声音”变成可控战术",
                    "在大多数潜行游戏里，发出声音只是惩罚；但在《别动》里，按 Q 叫一声是主动战术。程序只在按 Q 瞬间把玩家当时的坐标复制成一个独立声源标记（soundMarker），捕食者听到后会直奔那个旧坐标检查——只要你叫完马上静音转移，就能把怪物调离蛋所在的走廊。",
                ],
                [
                    "蹲下与矮货架（Key C）：把视线遮挡做成清晰几何规则",
                    "按 C 蹲下后，玩家速度略降，但允许钻进“矮货架”下方区域。当玩家处于矮架内且保持蹲姿时，矮架会直接截断捕食者的视线射线（除非捕食者已经亲眼看着你钻进去）。把视线画成半透明红色扇形或射线，玩家就能直觉理解“躲在这里到底安不安全”。",
                ],
                [
                    "三态捕食者 AI：巡逻 → 调查 → 追击",
                    "一套让人屏住呼吸的恐龙 AI 只需要三个清晰状态：PATROL（沿路点巡逻）、INVESTIGATE（收到 Q 声源后赶往标记点停留 2 秒张望）、CHASE（直视未躲藏的玩家时加速追击，丢失视线超时后退回巡逻）。状态边界清晰，就不会出现怪物发呆或穿墙锁人的问题。",
                ],
                [
                    "5 枚恐龙蛋与大堂破窗：用最简洁的目标驱动全场动线",
                    "把 5 枚蛋分散放在库房不同货架区，右侧大堂破窗在未集齐前保持锁定。玩家自然会被迫反复使用“声东击西 + 蹲架潜行”穿过巡逻线，凑齐 5/5 后破窗亮起青光，冲出去就完成整局逃生闭环。",
                ],
            ],
            "takeaways": [
                "按 Q 生成独立的 soundMarker 坐标，捕食者只去查旧声源，绝不追踪玩家后续移动。",
                "按 C 蹲下允许进入矮货架并截断捕食者视线，让潜行规则直观且可验证。",
                "用 PATROL / INVESTIGATE / CHASE 三状态机驱动捕食者，逻辑清晰、极易调参。",
                "“集齐 5 枚蛋解锁大堂破窗”用极低复杂度串起探索、潜行与冲刺逃生全流程。",
            ],
            "file_map": [
                ["WarehouseMap", "库房墙体、矮架与破窗", "定义实体墙、可蹲入的矮货架区域、5 枚蛋与右侧大堂破窗出口。"],
                ["SoundLure (Key Q)", "声源诱饵标记", "按 Q 在脚下留下扩散声波环与独立坐标，触发捕食者调查。"],
                ["CrouchStealth (Key C)", "蹲伏与视线遮挡", "控制蹲下状态、矮架隐蔽判定及捕食者视线射线截断。"],
                ["PredatorFSM", "三态捕食者状态机", "在 PATROL、INVESTIGATE、CHASE 之间按听觉与视觉规则切换。"],
            ],
            "build_steps": [
                {
                    "title": "用俯视图搭出库房、矮货架、5 枚蛋与出口",
                    "goal": "先建立清晰的场景空间，区分实墙和可钻入的矮货架。",
                    "explanation": "俯视图能把墙体、货架、声源和怪物视野同时展示出来，最适合先验证所有潜行逻辑，再按需升级成 3D。",
                    "prompt": "用单文件 HTML 和 Canvas 2D 做一个俯视潜行练习《别动·恐龙生存》。画一间带走廊的深色库房，内含 3 组灰色矮货架、5 枚金色恐龙蛋和右侧大堂的青色破窗出口。玩家用 WASD 移动，碰撞库房外墙，暂时不能穿过矮货架；顶部显示已拾取蛋数（0/5）。",
                    "verify": "玩家可以在库房走廊自由走动，无法穿出外墙，走到金色恐龙蛋上时蛋被拾取且顶部计数实时更新。",
                    "image": "assets/media/guides/horror-dino-game-zh-1.svg",
                    "image_caption": "俯视库房与恐龙蛋 · 先立起走廊、矮架与出口布局",
                },
                {
                    "title": "按 Q 发声留标记，让捕食者去查旧位置",
                    "goal": "验证玩家发声离开后，捕食者仍然前往旧声源点检查。",
                    "explanation": "一定要把声源坐标画成扩散的紫色圆环，让你亲眼确认声源和玩家已经解绑。",
                    "prompt": "继续修改同一个文件。加入一只红色捕食者，默认在库房右侧来回巡逻。玩家按 Q 发出叫声，在玩家当前位置留下一个独立坐标 soundMarker 并画出扩散紫色声波环（持续显示直到被检查）。捕食者收到声源后立刻转向 soundMarker 移动，到达后停留 1.5 秒再清除标记。玩家按 Q 后立即走开，soundMarker 必须停在原地。",
                    "verify": "在走廊左侧按 Q 后立刻跑到角落，紫色声波环留在原处，捕食者径直走到旧声源点停下张望，不会直接拐向玩家藏身处。",
                    "image": "assets/media/guides/horror-dino-game-zh-2.svg",
                    "image_caption": "按 Q 留声源诱饵 · 捕食者只检查你离开前的旧位置",
                },
                {
                    "title": "按 C 蹲下钻进矮货架，截断捕食者视线",
                    "goal": "实现蹲伏进矮架与视线遮挡，让近距离潜行成立。",
                    "explanation": "给捕食者画出一条实时检测玩家的视线射线：没躲时变红报警，蹲进矮架后射线被货架边沿截断，安全感一眼可见。",
                    "prompt": "继续修改同一个文件。按 C 切换蹲下状态（玩家图标缩小、移速降至 60%、可自由钻进灰色矮货架下方）。给捕食者加上朝向视野（射程 220px、张角 70 度）并画成半透明扇形。当玩家在扇形内且未躲在矮货架下时显示“被发现！”；当玩家蹲在矮货架下时，视线被货架截断，判定为“隐蔽安全”。",
                    "verify": "站立走进捕食者视野立刻提示“被发现”；按 C 蹲下钻进矮货架后，即使捕食者从货架旁走过，状态仍保持“隐蔽安全”。",
                    "image": "assets/media/guides/horror-dino-game-zh-3.svg",
                    "image_caption": "按 C 蹲入矮货架 · 货架截断视线实现近距离潜行",
                },
                {
                    "title": "接通 PATROL / INVESTIGATE / CHASE 三态 AI",
                    "goal": "把巡逻、听声调查与直视追击串成完整且可脱战的状态机。",
                    "explanation": "在捕食者头顶直接标出当前状态文字（巡逻 / 调查 / 追击），每一步状态切换都清晰可查，彻底告别黑盒 AI。",
                    "prompt": "继续修改同一个文件。把捕食者改造成严格的三态状态机并在其头顶显示当前状态：PATROL 沿 4 个路点巡逻；听到 Q 声源且未看见玩家时切入 INVESTIGATE 前往 soundMarker；一旦直视未隐蔽的玩家立刻切入 CHASE（移速提升 1.45 倍）追击；若玩家甩开视线超过 3 秒（或躲进视野外矮架）则退回 PATROL。追上玩家时弹出“被捕食者发现”并可一键重试。",
                    "verify": "用 Q 把巡逻中的捕食者引成 INVESTIGATE；故意露面触发 CHASE 后绕过货架躲藏 3 秒，捕食者自动退回 PATROL。",
                    "image": "assets/media/guides/horror-dino-game-zh-4.svg",
                    "image_caption": "三态捕食者 AI · 巡逻、听声调查与直视追击清晰切换",
                },
                {
                    "title": "集齐 5 枚恐龙蛋，解锁大堂破窗逃生",
                    "goal": "完成“收集 5 蛋 → 破窗解锁 → 逃出库房”的完整胜负闭环。",
                    "explanation": "加上出口锁定/解锁反馈和通关耗时统计，你的单文件恐龙潜行游戏就已经具备完整可玩性。",
                    "prompt": "继续修改同一个文件。未集齐 5 枚蛋时，右侧大堂破窗显示灰色锁定状态，靠近提示“还差 X 枚蛋”；集齐 5/5 枚蛋瞬间破窗亮起青色光芒并触发提示“破窗已解锁，快逃！”，同时捕食者进入警觉加快巡逻。玩家抵达已解锁破窗即弹出通关界面，显示用时、使用 Q 诱饵次数和再来一局按钮。",
                    "verify": "只拿 3 枚蛋去碰破窗不会通关并提示还差 2 枚；集齐全部 5 枚后破窗变亮，抵达出口顺利弹出通关结算。",
                    "image": "assets/media/guides/horror-dino-game-zh-5.svg",
                    "image_caption": "5 枚恐龙蛋解锁破窗 · 完成潜行逃生闭环",
                },
            ],
            "pitfalls": [
                ["玩家按 Q 后逃跑，捕食者却跟着玩家转弯", "确认 soundMarker 复制的是按 Q 那一帧的 { x, y } 数值，不能直接引用 player 对象。"],
                ["蹲在矮架下起立时卡在货架里动不了", "按 C 尝试站立时先检测当前是否仍在矮架区域内；若在矮架下则保持蹲姿并提示“头顶有遮挡”。"],
                ["捕食者追击时在货架转角卡死", "把碰撞体做成圆形并在撞墙时沿切线滑动，或给巡逻/调查路点留出至少 2 倍半径的通道宽。"],
                ["重新开始后旧的声源圈和蛋没复原", "重置函数要统一清空 soundMarker、把 5 枚蛋恢复 collected = false 并重置捕食者为 PATROL。"],
            ],
        },
        "en": {
            "headline": "Lure with Q, hide with C: inside the single-file stealth AI of DON'T MOVE",
            "lead": "Built in a single HTML file with Grok 5 by @bebuu_ai, DON'T MOVE turns a dark warehouse into a tense stealth puzzle. Its suspense comes from clean rules rather than heavy assets: press Q to stamp a sound lure at your old spot, crouch with C under low shelves to cut line of sight, and collect all five eggs to escape through the broken lobby window.",
            "quick_start": {
                "difficulty": "Beginner to Intermediate (2D top-down prototype verifies every rule)",
                "time_estimate": "30-40 min (5 playable checkpoints)",
                "tools": "Modern browser + AI coding assistant",
                "run_cmd": "Single index.html file, open directly in any browser",
            },
            "sections": [
                [
                    "Turning noise into a tactical tool with the Q sound lure",
                    "Most stealth games treat noise only as a mistake. In DON'T MOVE, pressing Q is an intentional distraction: it stamps an independent soundMarker coordinate at your current tile so the predator walks to where you used to be, opening a safe corridor to grab an egg.",
                ],
                [
                    "Crouching under low shelves makes line of sight legible",
                    "Toggling crouch with C slows your movement but lets you slip beneath low shelves. While crouched inside a shelf footprint, the shelf blocks the predator's vision cone. Drawing that cone as a translucent wedge lets players read stealth geometry at a glance.",
                ],
                [
                    "A crisp three-state predator FSM: PATROL, INVESTIGATE, CHASE",
                    "Believable horror AI only needs three well-defined states: PATROL loops across waypoints, INVESTIGATE walks to the latest Q soundMarker and pauses to scan, and CHASE sprints after an exposed player before dropping back to PATROL after losing sight for three seconds.",
                ],
                [
                    "Five eggs and one locked window drive the entire floor plan",
                    "Scattering five eggs across shelf aisles while keeping the lobby exit locked forces players to chain lures and hides repeatedly. The moment egg five is picked up, the exit lights up and the final dash begins.",
                ],
            ],
            "takeaways": [
                "Stamp Q lures as immutable { x, y } snapshots so the predator investigates your old spot, not your live position.",
                "Let C-crouching enter low shelves and block predator sightlines for clear, fair stealth.",
                "Structure predator behavior as a 3-state FSM (PATROL, INVESTIGATE, CHASE) with visible state labels.",
                "Lock the lobby window until all 5 eggs are collected to create a complete tension-and-release loop.",
            ],
            "file_map": [
                ["WarehouseMap", "Walls, low shelves & exit", "Defines solid walls, crouch-only shelf zones, 5 eggs, and the lobby window exit."],
                ["SoundLure (Key Q)", "Sound marker snapshot", "Drops an expanding purple ripple and immutable coordinate when Q is pressed."],
                ["CrouchStealth (Key C)", "Crouch & sight occlusion", "Toggles crouch speed, shelf entry, and predator line-of-sight blocking."],
                ["PredatorFSM", "3-state predator AI", "Transitions cleanly across PATROL, INVESTIGATE, and CHASE."],
            ],
            "build_steps": [
                {
                    "title": "Block out the warehouse, shelves, 5 eggs, and exit",
                    "goal": "Set up a readable top-down layout with solid walls, low shelves, pickups, and an exit.",
                    "explanation": "A top-down view exposes walls, shelves, lures, and vision cones all at once, making every stealth rule easy to test before going 3D.",
                    "prompt": "Create a single-file Canvas 2D top-down stealth exercise called DON'T MOVE in index.html. Draw a dark warehouse room with corridors, 3 gray low shelves, 5 gold eggs placed in separate aisles, and a cyan broken lobby window on the right wall. Move the player with WASD, collide with outer walls and shelves (for now), and show an Eggs 0/5 counter at the top.",
                    "verify": "The player moves smoothly inside the warehouse, stays within outer walls, and walking over gold eggs increments the counter up to 5/5.",
                    "image": "assets/media/guides/horror-dino-game-en-1.svg",
                    "image_caption": "Block out warehouse and eggs - corridors, low shelves, and exit",
                },
                {
                    "title": "Press Q to drop a sound lure at your old spot",
                    "goal": "Verify the predator investigates the stamped lure coordinate even after you move away.",
                    "explanation": "Drawing an expanding purple ring at the lure location proves immediately that the sound coordinate is decoupled from the player.",
                    "prompt": "Update the same index.html. Add a red patrolling predator on the right side. Pressing Q stamps an independent soundMarker = { x, y } at the player's current spot and renders an expanding purple ripple. The predator immediately walks to soundMarker, pauses 1.5 seconds upon arrival, then clears the marker. Moving away after pressing Q must not drag soundMarker with you.",
                    "verify": "Press Q on the left aisle and run to a corner: the purple ring stays put and the predator walks straight to the old spot rather than your new location.",
                    "image": "assets/media/guides/horror-dino-game-en-2.svg",
                    "image_caption": "Press Q to drop a sound lure - predator checks your old spot",
                },
                {
                    "title": "Press C to crouch under low shelves and break sight",
                    "goal": "Allow crouched players to enter shelf zones and block the predator's vision cone.",
                    "explanation": "Rendering the predator's 70-degree vision wedge makes stealth feedback unmistakable.",
                    "prompt": "Update index.html. Pressing C toggles crouch (smaller player icon, 60% speed, able to move underneath gray low shelves). Give the predator a forward vision cone (220px range, 70-degree arc) drawn as a translucent red wedge. If the player stands inside the cone unobstructed, show 'SPOTTED!'; if crouched inside a low shelf footprint, clip the sightline and show 'HIDDEN'.",
                    "verify": "Standing inside the cone triggers SPOTTED!, while crouching with C under a low shelf keeps status HIDDEN even as the predator passes beside it.",
                    "image": "assets/media/guides/horror-dino-game-en-3.svg",
                    "image_caption": "Press C to hide under shelves - low shelves block sightlines",
                },
                {
                    "title": "Wire the 3-state PATROL / INVESTIGATE / CHASE AI",
                    "goal": "Connect patrolling, lure investigation, and chase recovery into one clean state machine.",
                    "explanation": "Displaying the live state label above the predator makes every transition transparent while tuning speed and timeouts.",
                    "prompt": "Update index.html to refactor the predator into a strict 3-state FSM with a floating state label: PATROL follows 4 waypoints; hearing a Q lure switches to INVESTIGATE toward soundMarker; spotting an unhidden player switches to CHASE at 1.45x speed; losing sight for 3 seconds returns to PATROL. Catching the player shows a 'Caught' overlay with a Retry button.",
                    "verify": "Pressing Q shifts PATROL into INVESTIGATE; stepping into view triggers CHASE, and breaking sight for 3 seconds returns the predator to PATROL.",
                    "image": "assets/media/guides/horror-dino-game-en-4.svg",
                    "image_caption": "Wire 3-state predator AI - PATROL, INVESTIGATE, and CHASE",
                },
                {
                    "title": "Collect 5 eggs to unlock the lobby window exit",
                    "goal": "Complete the escape loop with a locked exit that opens at 5/5 eggs.",
                    "explanation": "Locking the exit until the final egg is collected gives every Q lure and C crouch a concrete objective.",
                    "prompt": "Update index.html. Keep the right-wall lobby window locked (gray) while eggs < 5, showing 'Need X more eggs' on approach. Reaching 5/5 lights the window bright cyan with a 'Window unlocked - escape!' banner and speeds up predator patrol slightly. Touching the unlocked window opens a Victory summary showing elapsed time, Q lures used, and Play Again.",
                    "verify": "Approaching the window with 3 eggs displays 'Need 2 more eggs'; collecting all 5 lights the exit and reaching it triggers the Victory screen.",
                    "image": "assets/media/guides/horror-dino-game-en-5.svg",
                    "image_caption": "Collect 5 eggs to unlock exit - complete stealth escape loop",
                },
            ],
            "pitfalls": [
                ["Predator curves toward the player after Q", "Make sure soundMarker copies { x: player.x, y: player.y } by value when Q is pressed."],
                ["Standing up under a shelf traps the player", "Check shelf overlap before leaving crouch mode; stay crouched and show 'Ceiling too low' if still underneath."],
                ["Predator snags on shelf corners during CHASE", "Use circular collision with tangent sliding and keep corridors at least twice the predator's diameter."],
                ["Reset leaves old sound rings or missing eggs", "Clear soundMarker, restore all 5 eggs to uncollected, and reset the predator to PATROL inside Reset."],
            ],
        },
    },
}


def validate_guides() -> None:
    for gid, item in GUIDES.items():
        for lang in ("zh", "en"):
            block = item[lang]
            assert len(block["sections"]) >= 3, f"{gid}.{lang} needs >=3 sections"
            assert len(block["takeaways"]) >= 3, f"{gid}.{lang} needs >=3 takeaways"
            assert len(block["build_steps"]) == 5, f"{gid}.{lang} needs 5 build_steps"
            if lang == "en":
                blob = json.dumps(block, ensure_ascii=False)
                assert not has_cjk(blob), f"{gid}.en contains CJK characters!"


def main() -> None:
    validate_guides()
    svgs = generate_svgs(ROOT / "docs" / "assets" / "media" / "guides")
    deep_path = ROOT / "data" / "deep_guides.json"
    existing = json.loads(deep_path.read_text(encoding="utf-8-sig"))
    for gid, payload in GUIDES.items():
        existing[gid] = payload
    deep_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Merged {len(GUIDES)} Grok 5 deep guides into {deep_path} and generated {len(svgs)} SVGs.")


if __name__ == "__main__":
    main()
