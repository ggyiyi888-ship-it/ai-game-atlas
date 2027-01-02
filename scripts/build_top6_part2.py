"""Part 2 of Top 6 deep guides: aftershock, the-little-prince-across-the-stars, saltline-first-person-shooter.
Running this script validates all 6 guides (0 EN CJK leaks), generates all 60 SVGs, and merges into data/deep_guides.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_top6_part1 import PART1_GUIDES
from scripts.top6_guide_svgs import generate_all as generate_svgs

PART2_GUIDES: dict[str, dict] = {
    "aftershock": {
        "zh": {
            "headline": "一点就炸、一歪就翻船：Aftershock 物理破坏与邮轮倾覆力学拆解",
            "lead": "1.77 万赞的《Aftershock》靠“解压到停不下来的物理破坏”爆火，作者隔天又火速追加了巨型邮轮侧翻地图 Capsize。它为什么不需要庞大 3D 物理引擎也能炸得这么爽？核心全在四条极简力学规则：方块堆叠静止、径向冲击波按距离衰减、超阈值断裂旋转，以及旋转全局重力向量模拟整船倾覆。",
            "quick_start": {
                "difficulty": "中级（适合想理解物理引擎与破坏特效的开发者）",
                "time_estimate": "30–40 分钟（5 步做出超解压物理破坏沙盒）",
                "tools": "现代浏览器 + 任意 AI 编程助手",
                "run_cmd": "单文件 index.html，直接用浏览器打开即可爽炸",
            },
            "sections": [
                [
                    "先让大楼稳稳站住：位置迭代与静摩擦休眠",
                    "做破坏物理最容易翻车的不是爆炸，而是“还没点爆炸，楼自己先抖散了”。给每个方块存位置、速度与旋转角，每帧先算重力、再做地面和上下方块间的碰撞分离，并给极小速度加上休眠阻尼，大楼就能纹丝不动地等你下手。",
                ],
                [
                    "径向冲击波：用 F / (1 + dist) 炸出真实层次感",
                    "鼠标点击爆心后，遍历所有方块计算与爆心的方向向量和距离 dist。冲量按 F / (1 + dist * k) 随距离衰减：爆心附近的砖块高速弹飞，外围砖块微微晃动随后连锁坍塌，比“全屏统一吹飞”真实十倍。",
                ],
                [
                    "旋转全局重力向量：3 行代码复刻巨型邮轮倾覆（Capsize）",
                    "《Aftershock》最绝的 Capsize 邮轮地图看似复杂，其实秘诀极其巧妙：把原本写死的向下重力 (0, +g) 改成可按角度 tilt 旋转的向量 (g*sin(tilt), g*cos(tilt))。拖动滑杆把船身倾斜 25 度，整艘船上的集装箱、家具和隔墙就会真实地集体滑向一侧、互相撞碎！",
                ],
            ],
            "takeaways": [
                "先通过碰撞分离与微小速度阻尼让堆叠方块稳稳静止，再加爆炸逻辑，绝不抖散。",
                "冲击波推力遵循 F / (1 + dist) 衰减并叠加随机角速度，才能炸出爆心飞溅与外围连锁倒塌。",
                "给相邻方块加结构连接阈值，只有受力超限才断开，破坏过程更有“先裂后塌”的层次。",
                "只需把重力向量改成 (g*sin(tilt), g*cos(tilt))，几行代码就能复刻 Capsize 邮轮倾覆灾难体验。",
            ],
            "file_map": [
                ["RigidBlockPool", "刚体方块与堆叠分离", "维护方块位置、速度、角度与地面/方块间稳定碰撞支撑。"],
                ["RadialBlast", "点击径向冲击波", "按鼠标点击点计算 F / (1 + dist) 冲量、角速度与爆心冲击圈。"],
                ["JointBreaker", "结构连接与断裂阈值", "记录相邻承重连接，受力超阈值即断裂引发连锁坍塌。"],
                ["GravityTilter", "邮轮倾覆重力旋转器", "实时旋转全局重力向量与船舱轮廓，复刻 Capsize 侧翻力学。"],
            ],
            "build_steps": [
                {
                    "title": "搭出一座受重力支撑、稳稳站立的 4×5 方块大楼",
                    "goal": "让 20 块刚体砖在重力下稳稳堆叠不抖动，奠定破坏沙盒基础。",
                    "explanation": "先把“站得稳”跑通。如果还没点鼠标大楼就左右乱晃，后面加冲击波根本看不出破坏因果。",
                    "prompt": "用单文件 HTML 和 Canvas 2D 做一个物理破坏练习《余震沙盒》。在底部地面上堆叠一座 4 列 5 层的蓝灰色刚体方块大楼，每块记录 x, y, vx, vy, angle, angularVel。每帧施加重力并做地面与方块间碰撞分离，加入轻微阻尼确保不操作时大楼稳稳静止。",
                    "verify": "打开页面后 4×5 大楼稳稳立在地面上，静置 5 秒没有任何方块下陷或抖散。",
                    "image": "assets/media/guides/aftershock-zh-1.svg",
                    "image_caption": "先让刚体大楼稳稳站住 · 零抖动堆叠基础",
                },
                {
                    "title": "点击任意位置释放径向冲击波，按距离衰减推力",
                    "goal": "用 F / (1 + dist) 炸出爆心飞溅与外围连锁倾斜。",
                    "explanation": "同时在点击处画一个快速扩散消散的橙色冲击圆环，让玩家清楚看到爆炸半径和衰减范围。",
                    "prompt": "继续修改同一个文件。点击画布任意位置触发一次径向冲击波：画出扩散的橙黄色圆环并伴随短暂屏幕微震；对冲击半径内的每个方块沿爆心向外施加冲量 F / (1 + dist * 0.02)，并赋予与偏心距相关的旋转角速度，让方块翻滚飞散。",
                    "verify": "点击大楼左下角承重柱，近处方块猛烈旋转飞出，上方楼层失去支撑随之向左侧倾斜倒塌。",
                    "image": "assets/media/guides/aftershock-zh-2.svg",
                    "image_caption": "径向冲击波按距离衰减 · 炸出连锁坍塌",
                },
                {
                    "title": "加入承重连接与受力断裂阈值，做出“先裂后塌”",
                    "goal": "相邻方块在未超阈值时保持整体连接，超限时咔嚓断开。",
                    "explanation": "画出方块之间淡淡的灰色钢筋连线：小震动只让大楼整体晃动，重击才把连线震断并闪出火花。",
                    "prompt": "继续修改同一个文件。在初始相邻方块之间建立结构连接（画成淡灰色细线），每条连接拥有最大承受力 threshold。小推力下相连方块互相拉扯保持整体；当冲击冲量超过 threshold 时连接断裂、爆出黄色火花粒子，失去拉力的方块立刻自由飞散。",
                    "verify": "在远离大楼处点击时，大楼整体轻微摇晃不断裂；贴近墙面点击时，承重连线瞬间炸断并飞出火花。",
                    "image": "assets/media/guides/aftershock-zh-3.svg",
                    "image_caption": "承重连接断裂阈值 · 做出先裂后塌的层次感",
                },
                {
                    "title": "加“邮轮倾覆模式”滑杆，旋转全局重力向量",
                    "goal": "用 3 行重力旋转公式复刻 Aftershock 爆火的 Capsize 倾覆体验。",
                    "explanation": "把大楼框进一艘横截面邮轮船舱，拖动倾角滑杆旋转重力方向，所有舱内方块立刻滑向低侧互相挤压。",
                    "prompt": "继续修改同一个文件。新增一个“Capsize 邮轮倾覆”模式切换和倾角滑杆（-35° 到 +35°）。开启后在建筑外围画出邮轮船壳边框，并把全局重力改为 gx = g * Math.sin(tilt), gy = g * Math.cos(tilt)。拖动滑杆倾斜船体时，内部方块与集装箱顺着斜坡真实滑移并撞击舱壁。",
                    "verify": "切到邮轮模式并把滑杆拖到 +25°，船内所有方块明显向右侧倾倒滑动，并把右侧隔板撞散。",
                    "image": "assets/media/guides/aftershock-zh-4.svg",
                    "image_caption": "倾斜全局重力向量 · 复刻 Capsize 邮轮侧翻",
                },
                {
                    "title": "补齐破坏率统计、尘土粒子与一键重建按钮",
                    "goal": "用实时破坏百分比和烟尘特效把解压爽感拉满。",
                    "explanation": "记录每块砖相对初始位置的位移，算出 0%–100% 破坏率，再加个秒重置按钮让人忍不住炸了一遍又一遍。",
                    "prompt": "继续修改同一个文件。在方块撞击地面或断裂时生成半透明灰白尘土粒子。顶部 HUD 实时统计“建筑破坏率（位移超过 40px 的方块占比 %）”和已飞散碎片数，右上角提供“一键重建大楼”按钮，重置后所有方块、连接和倾角瞬间复原。",
                    "verify": "连点两次爆炸后破坏率从 0% 飙升至 80% 以上并扬起灰尘，点击一键重建瞬间恢复完整大楼。",
                    "image": "assets/media/guides/aftershock-zh-5.svg",
                    "image_caption": "破坏率统计与尘土粒子 · 完整解压破坏闭环",
                },
            ],
            "pitfalls": [
                ["高层方块不断往下挤压穿透底层", "每帧位置迭代循环执行 4–6 次碰撞分离，从最底层向上逐层推开。"],
                ["方块飞出画布后还在无休止计算", "限制方块在左右墙面弹性反弹，或移除超出屏幕边界 200px 外的碎片。"],
                ["邮轮倾角改回 0° 后方块依然卡在墙里", "边界碰撞必须同时检测船舱左、右、底三面内壁，并把速度法向分量归零。"],
                ["多次爆炸后尘土粒子堆积拖慢帧率", "给粒子设 0.8 秒生命周期并封顶总数 150 颗，过期即移除。"],
            ],
        },
        "en": {
            "headline": "Click to blast, tilt to capsize: inside Aftershock's radial impulse and gravity-tilt physics",
            "lead": "Aftershock racked up 17.7K likes with deeply satisfying one-click structural collapse—and followed it up the next day with Capsize, a sinking ocean liner. You do not need a heavy 3D physics engine to capture that feeling: stable block stacking, distance-attenuated radial blasts, snapping joints, and a rotatable gravity vector do all the heavy lifting.",
            "quick_start": {
                "difficulty": "Intermediate (great intro to 2D rigid-body destruction)",
                "time_estimate": "30-40 min (5 playable steps in one HTML file)",
                "tools": "Modern browser + AI coding assistant",
                "run_cmd": "Single index.html file, open directly in any browser",
            },
            "sections": [
                [
                    "Make the tower stand still before you blow it up",
                    "The hardest part of destruction sandboxes is not the blast—it is preventing blocks from jittering apart before you click. Running four bottom-up separation passes per frame with gentle velocity damping keeps the tower rock-solid until impact.",
                ],
                [
                    "Radial shockwaves with F / (1 + dist) falloff create chain collapses",
                    "Applying uniform velocity to every block looks fake. Scaling outward impulse by F / (1 + dist * k) and adding torque based on off-center impact sends core bricks tumbling while upper floors buckle naturally under gravity.",
                ],
                [
                    "Three lines of math recreate the Capsize sinking-ship tilt",
                    "Instead of rotating every wall polygon manually, swap fixed downward gravity (0, g) for a tilted vector (g * sin(tilt), g * cos(tilt)). Dragging a tilt slider to 25 degrees immediately makes every crate and bulkhead slide violently toward the low side.",
                ],
            ],
            "takeaways": [
                "Run multiple bottom-up separation passes with damping so stacks rest calmly before detonation.",
                "Attenuate blast force by F / (1 + dist) and inject angular spin for believable tumbling debris.",
                "Break neighbor joints only past a stress threshold so structures crack before collapsing.",
                "Rotate the global gravity vector with sin/cos tilt to build a Capsize ship-sinking mode in three lines.",
            ],
            "file_map": [
                ["RigidBlockPool", "Stacked rigid blocks", "Tracks position, velocity, angle, and multi-pass ground/stack separation."],
                ["RadialBlast", "Click shockwave emitter", "Computes F / (1 + dist) impulses, spin torque, and expanding blast rings."],
                ["JointBreaker", "Stress-limit joints", "Links adjacent bricks and snaps bonds with spark bursts past threshold."],
                ["GravityTilter", "Capsize tilt vector", "Rotates global gravity angle inside a ship hull frame."],
            ],
            "build_steps": [
                {
                    "title": "Stack a stable 4x5 rigid-block tower under gravity",
                    "goal": "Keep 20 physics blocks resting calmly on the ground with zero pre-blast jitter.",
                    "explanation": "A rock-solid resting stack makes every subsequent crack and collapse unmistakably caused by your click.",
                    "prompt": "Create a single-file Canvas 2D physics sandbox called Aftershock Lab in index.html. Stack a 4-column by 5-row tower of slate-blue rigid blocks on a floor, each tracking x, y, vx, vy, angle, and angularVel. Apply gravity and run 5 bottom-up collision separation passes with gentle damping so the tower rests completely still.",
                    "verify": "The 4x5 tower stands motionless for 5+ seconds with no sinking or jittering.",
                    "image": "assets/media/guides/aftershock-en-1.svg",
                    "image_caption": "Stack gravity-driven rigid blocks - stable rest before blast",
                },
                {
                    "title": "Click anywhere to fire a radial shockwave",
                    "goal": "Apply F / (1 + dist) outward impulse plus angular spin so blasts look organic.",
                    "explanation": "Drawing an expanding orange shock ring shows the exact blast center and falloff radius.",
                    "prompt": "Update the same index.html. Clicking anywhere fires a radial shockwave with an expanding orange ring and brief camera shake. For every block within blast radius, apply outward impulse F / (1 + dist * 0.02) plus rotational spin so nearby bricks launch while upper rows tip over.",
                    "verify": "Clicking the bottom-left corner blasts out nearby bricks and topples the upper floors leftward.",
                    "image": "assets/media/guides/aftershock-en-2.svg",
                    "image_caption": "Click to fire radial shockwaves - distance falloff impulse",
                },
                {
                    "title": "Add snapping structural joints for crack-then-collapse",
                    "goal": "Keep lightly shaken blocks bonded and snap joints with sparks past a stress limit.",
                    "explanation": "Rendering thin gray rebar lines makes structural weak points visible before they snap.",
                    "prompt": "Update index.html to connect neighboring blocks with structural joints (drawn as faint gray lines) each with a stress threshold. Gentle impulses sway connected chunks together; impulses above threshold snap the joint, spawn yellow sparks, and free the blocks to tumble.",
                    "verify": "Distant clicks sway the tower intact; close clicks snap joints with bright sparks and trigger collapse.",
                    "image": "assets/media/guides/aftershock-en-3.svg",
                    "image_caption": "Add joint snapping & tumble spin - satisfying chain collapse",
                },
                {
                    "title": "Add Capsize mode by tilting the global gravity vector",
                    "goal": "Recreate the viral sinking-ship tilt with a simple gravity angle slider.",
                    "explanation": "Rotating gravity via sin/cos lets every loose brick and bulkhead slide smoothly across the hull.",
                    "prompt": "Update index.html to add a 'Capsize Ship' mode toggle and a Tilt slider (-35 to +35 degrees). In Capsize mode, draw a ship hull border around the blocks and set gravity to gx = g * Math.sin(tilt), gy = g * Math.cos(tilt) so tilting slides all cargo and walls dramatically toward one side.",
                    "verify": "Tilting to +25 degrees in Capsize mode slides the entire stack into the starboard hull and collapses it.",
                    "image": "assets/media/guides/aftershock-en-4.svg",
                    "image_caption": "Tilt gravity for Capsize ship mode - sliding cargo physics",
                },
                {
                    "title": "Track destruction %, dust puffs, and instant rebuild",
                    "goal": "Finish the sandbox with a live collapse meter, dust particles, and one-click reset.",
                    "explanation": "Measuring the percentage of blocks displaced past 40px gives every blast an instant score.",
                    "prompt": "Update index.html to emit translucent dust puffs on heavy impacts. Add a top HUD displaying Destruction % (percentage of blocks moved > 40px from start) and broken joint count, plus a 'Rebuild Tower' button that cleanly restores all blocks, joints, and tilt.",
                    "verify": "Two blasts push Destruction % above 80% with dust clouds; clicking Rebuild restores the intact tower instantly.",
                    "image": "assets/media/guides/aftershock-en-5.svg",
                    "image_caption": "Track destruction % & debris FX - one-click replay loop",
                },
            ],
            "pitfalls": [
                ["Upper bricks sink through the bottom row", "Run 4-6 separation iterations from bottom to top each frame."],
                ["Off-screen debris drags down performance", "Bounce blocks off side walls or cull debris more than 200px outside the viewport."],
                ["Blocks stick inside hull walls when returning tilt to 0", "Clamp against left, right, and bottom hull boundaries and zero out inward normal velocity."],
                ["Dust particles accumulate endlessly", "Cap particle count at 150 and expire each puff after 0.8 seconds."],
            ],
        },
    },
    "the-little-prince-across-the-stars": {
        "zh": {
            "headline": "站在迷你星球上 360° 绕球漫步：《小王子：星际漫游》球面引力拆解",
            "lead": "1.72 万赞的《小王子：星际漫游》把童话书里的每一颗小小星球都做成了可自由绕行的世界。想做出这种“走一圈刚好回到玫瑰花旁”的童话物理，只需要打破一个思维定式：把永远朝下的平面重力，改成永远指向星球圆心的径向引力。",
            "quick_start": {
                "difficulty": "入门到中级（单文件 Canvas 2D 即可做出超治愈星球漫步）",
                "time_estimate": "25–35 分钟（5 步做出可跳星球的童话原型）",
                "tools": "现代浏览器 + 任意 AI 编程助手",
                "run_cmd": "单文件 index.html，浏览器直接打开即可漫步",
            },
            "sections": [
                [
                    "打破向下重力：用指向球心的向量让角色稳站 360° 球面",
                    "在普通横版游戏里重力永远是 (0, +g)，但迷你星球没有“绝对下方”。把引力方向设为从玩家指向星球圆心的单位向量 dir = normalize(planet - player)，无论小王子走到星球底部还是侧面，脚底都会牢牢吸在星表上。",
                ],
                [
                    "极角行走与法线对齐：玫瑰、路灯和角色统统垂直立在球面",
                    "给星球上的每个物件只存一个极角 theta（0 到 2π），它的世界坐标就是 (cx + R*cos(theta), cy + R*sin(theta))，旋转角度正好等于 theta + π/2。角色按 A/D 增减极角就能丝滑绕球走一整圈，头顶始终朝向璀璨星空。",
                ],
                [
                    "双星跳岛：空中实时切换最近星球引力中心",
                    "当画面里放两颗迷你星球时，按空格沿当前星球的“外法线”用力跃起；飞行过程中每帧计算玩家到各颗星球的表面距离，一旦更靠近另一颗星球就瞬间切换引力中心——就像《超级马里奥银河》一样优雅地降落到新星球上！",
                ],
            ],
            "takeaways": [
                "将重力从固定向下改为指向球心的径向向量，是所有迷你星球玩法的底层钥匙。",
                "用极角 theta 摆放玫瑰、路灯、火山和角色，物体自动垂直贴合球面、绝不歪斜。",
                "跳跃时沿外法线起跳，空中动态吸附距离最近的星球表面，即可实现无缝星际跳岛。",
                "靠近星球物件按 E 弹出温暖童话对白，极简交互就能做出令人心软的叙事体验。",
            ],
            "file_map": [
                ["RadialGravity", "球心引力计算器", "计算玩家到当前星球圆心的引力方向与表面着陆半径。"],
                ["PolarWalker", "360° 极角行走控制器", "按 A/D 绕星球表面旋转行走，保持角色头顶与表面法线对齐。"],
                ["SurfaceProps", "法线对齐星球物件", "按极角在星表种下玫瑰、小火山、街灯与互动触发半径。"],
                ["PlanetHopper", "双星引力切换与对白", "处理空格外法线跳跃、空中切换最近星球以及按 E 对话任务。"],
            ],
            "build_steps": [
                {
                    "title": "画一颗星空中的迷你星球，并启用指向球心的引力",
                    "goal": "让角色无论从哪个方位落下，都会被精准吸向星球表面。",
                    "explanation": "先把“引力指向圆心”做对并画出一条淡淡的引力虚线，亲眼确认角色在星球正下方也不会掉出屏幕。",
                    "prompt": "用单文件 HTML 和 Canvas 2D 做一个治愈系练习《小王子星球》。在深蓝点缀星光的画布中央画一颗半径 110px 的青蓝星球。放一个戴黄色围巾的小人初始位于星球上方，施加指向星球圆心的径向重力，接触球面半径 R 时停稳；点击画布任意位置可把小人放到新坐标测试径向落回星表。",
                    "verify": "点击星球左侧、下方或右侧任意空地，小人都会沿指向圆心的路径稳稳落回并站立在球面上。",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-zh-1.svg",
                    "image_caption": "指向球心的径向引力 · 任何方位都能稳落星表",
                },
                {
                    "title": "按 A/D 绕星球 360° 漫步，身体自动对齐球面法线",
                    "goal": "实现极角绕球行走，小王子头顶始终朝向球外星空。",
                    "explanation": "让小人的朝向角度等于极角 + 90°，走到底部时自然头朝下脚踩星球，绕一圈丝滑回到起点。",
                    "prompt": "继续修改同一个文件。支持按 A/D（或左右方向键）让小人沿星球表面顺时针或逆时针 360° 行走，身体始终垂直于星球表面（头朝球外），围巾随移动方向轻轻飘动。顶部显示当前所在极角（0°–360°）。",
                    "verify": "一直按住 D 键，小人丝滑绕着星球走完一整圈（0° → 360°），头顶全程垂直指向外侧星空。",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-zh-2.svg",
                    "image_caption": "360° 极角绕球漫步 · 头顶始终对齐外法线",
                },
                {
                    "title": "在星球表面按法线种下玫瑰、小火山和路灯",
                    "goal": "用极角坐标把童话物件垂直种在星球不同方位。",
                    "explanation": "因为所有物件都共用同一个极角摆放函数，加一朵玻璃罩玫瑰或一盏点灯人的路灯只要传一个角度值。",
                    "prompt": "继续修改同一个文件。写一个通用函数 drawOnPlanet(planet, theta, drawFn)，在星球 0° 放一朵带玻璃罩的红玫瑰、120° 放一座冒微烟的小火山、240° 放一盏发暖黄光的复古路灯，全部垂直立在星球表面。",
                    "verify": "三件童话道具分别严丝合缝地垂直立在星球三个方向，小人绕球走过时能依次经过它们。",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-zh-3.svg",
                    "image_caption": "按法线摆放星球物件 · 玫瑰、火山与暖黄路灯",
                },
                {
                    "title": "加入第二颗星球，按空格跃起在空中切换引力中心",
                    "goal": "实现跨星球跳跃，复刻双星引力无缝衔接的奇妙手感。",
                    "explanation": "按空格沿当前星球的“外法线”起跳；空中每帧比较到两颗星球表面的距离，一过中线立刻被新星球温柔接住。",
                    "prompt": "继续修改同一个文件。在右上方加入第二颗紫色小星球（半径 85px，上面放一只小狐狸剪影）。按空格让小人沿当前星表外法线方向跃起，飞行中每帧计算到两颗星球表面的距离，自动把引力中心切换为更近的那颗星球，并在脚下画出淡虚线提示当前吸附的星球。",
                    "verify": "走到朝向紫色星球的一侧按空格起跳，小人划出弧线越过中线后自动转身，稳稳降落在紫色星球上，也能再跳回来。",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-zh-4.svg",
                    "image_caption": "空中切换最近星球引力 · 丝滑实现双星跳岛",
                },
                {
                    "title": "靠近物件按 E 触发温暖对白与“照料星球”目标",
                    "goal": "用轻量互动对白与 3 项小任务完成治愈系叙事闭环。",
                    "explanation": "靠近玫瑰浇水、清理火山、问候小狐狸，每完成一件就在星空中点亮一颗金色大星。",
                    "prompt": "继续修改同一个文件。当小人靠近玫瑰、火山或小狐狸时头顶浮现“按 E 互动”气泡。按 E 弹出底部半透明童话对白框并标记该任务完成（顶部显示 0/3 → 3/3）。三件事全完成后夜空绽放温柔流星雨并显示“星球被点亮了”与重玩按钮。",
                    "verify": "依次在两颗星球上按 E 完成玫瑰、火山和小狐狸互动，进度达到 3/3 后夜空划过流星雨。",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-zh-5.svg",
                    "image_caption": "按 E 互动与照料玫瑰 · 治愈系童话叙事闭环",
                },
            ],
            "pitfalls": [
                ["小人在两颗星球正中间来回抽搐卡住", "给引力切换加轻微滞回（例如比当前星球近 15px 以上才切换），避免边界震荡。"],
                ["换到新星球后角色瞬间 180° 闪现翻转", "用最短角差插值（lerpAngle）在 0.2 秒内平滑旋转角色朝向新星球外法线。"],
                ["落地时角色一半陷进星球圆内", "检测到 dist <= planet.r + playerHalfH 时立刻把坐标推出到精确半径处。"],
                ["按 E 互动时小人还在继续跑开", "打开对白框时暂停移动输入，再按 E 或空格关闭对白框。"],
            ],
        },
        "en": {
            "headline": "Walking 360 degrees around miniature worlds: radial gravity in The Little Prince",
            "lead": "With 17.2K likes, The Little Prince: Across the Stars turns every tiny planet from the book into a walkable 3D diorama. To build that storybook loop where walking straight ahead brings you right back to your rose, you only need to flip one assumption: replace downward gravity with a pull toward the planet's center.",
            "quick_start": {
                "difficulty": "Beginner to Intermediate (cozy single-file Canvas 2D build)",
                "time_estimate": "25-35 min (5 charming checkpoints)",
                "tools": "Modern browser + AI coding assistant",
                "run_cmd": "Single index.html file, open directly in any browser",
            },
            "sections": [
                [
                    "Replace downward gravity with a radial vector toward the core",
                    "Miniature planets have no universal 'down.' Computing gravity as normalize(planetCenter - playerPos) keeps the Little Prince grounded at every point around the circumference—even upside-down at the bottom of the orb.",
                ],
                [
                    "Polar angle walking keeps characters and props aligned to normals",
                    "Representing surface objects with one polar angle theta maps directly to (cx + R*cos(theta), cy + R*sin(theta)) with rotation theta + PI/2. Roses, volcanoes, and street lamps stand perpendicular automatically while A/D walks cleanly around the globe.",
                ],
                [
                    "Mid-air planet hopping via nearest-surface switching",
                    "Jumping launches the player along the outward surface normal. In mid-air, checking the distance to each planet's surface switches the active gravity hub the moment you cross the midpoint—delivering effortless Super Mario Galaxy-style planet hops.",
                ],
            ],
            "takeaways": [
                "Aim gravity along normalize(planetCenter - playerPos) so players can stand anywhere on a sphere.",
                "Place props and characters by polar angle theta so everything aligns cleanly to the surface normal.",
                "Jump along the outward normal and dynamically bind to the nearest planet surface mid-flight.",
                "Proximity E-key prompts and gentle dialogue cards turn a physics toy into a cozy storybook.",
            ],
            "file_map": [
                ["RadialGravity", "Center-seeking gravity", "Pulls the player toward the active planet core and clamps landing radius."],
                ["PolarWalker", "360-degree surface walk", "Advances polar angle with A/D while keeping head aligned to outward normal."],
                ["SurfaceProps", "Normal-aligned diorama", "Places the rose, volcano, and street lamp perpendicular to the surface."],
                ["PlanetHopper", "Orb switching & story", "Handles outward-normal jumps, nearest-orb capture, and E-key dialogues."],
            ],
            "build_steps": [
                {
                    "title": "Draw a miniature planet with center-seeking gravity",
                    "goal": "Pull the character smoothly onto the planet surface from any direction.",
                    "explanation": "Letting clicks drop the character anywhere around the orb immediately proves radial gravity works 360 degrees.",
                    "prompt": "Create a single-file Canvas 2D exercise called Little Prince Orb in index.html. Draw a starry midnight sky with a teal planet (radius 110px) at the center. Place a tiny character with a yellow scarf above it, apply radial gravity toward the planet center, and land cleanly at radius R. Clicking anywhere teleports the character there to test radial pull from every side.",
                    "verify": "Clicking below, left, or right of the planet pulls the character smoothly straight onto the surface.",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-en-1.svg",
                    "image_caption": "Point gravity toward planet core - land from any angle",
                },
                {
                    "title": "Walk 360 degrees around the globe aligned to normals",
                    "goal": "Move smoothly with A/D while keeping the character upright relative to the surface.",
                    "explanation": "Orienting the sprite to theta + 90 degrees lets the player circle the entire planet seamlessly.",
                    "prompt": "Update the same index.html. Let A/D (or Left/Right arrows) walk the character smoothly 360 degrees around the planet surface with their head always pointing along the outward normal and a fluttering scarf trailing behind. Display current polar angle (0-360 deg) at the top.",
                    "verify": "Holding D circles the entire planet smoothly from 0 to 360 degrees while staying upright on the crust.",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-en-2.svg",
                    "image_caption": "Walk 360 degrees by polar angle - upright normal alignment",
                },
                {
                    "title": "Plant a rose, volcano, and street lamp on surface normals",
                    "goal": "Use one reusable polar placement helper to populate the planet.",
                    "explanation": "A single helper function guarantees every prop stands flush on the curved crust.",
                    "prompt": "Update index.html with a reusable helper drawOnPlanet(planet, theta, drawFn). Place a glass-domed red rose at 0 deg, a tiny smoking volcano at 120 deg, and a warm glowing street lamp at 240 deg—all standing perpendicular to the planet surface.",
                    "verify": "All three props sit flush on the planet curve as the character walks past each one.",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-en-3.svg",
                    "image_caption": "Plant roses & lamps on normals - instant storybook charm",
                },
                {
                    "title": "Add a second planet and switch gravity mid-jump",
                    "goal": "Hop across empty space and land cleanly on a neighboring orb.",
                    "explanation": "Launching along the outward normal and binding to whichever planet surface is closest makes hopping intuitive.",
                    "prompt": "Update index.html to add a second purple planet (radius 85px) in the upper right with a little fox silhouette on it. Pressing Space leaps along the current outward normal; while airborne, switch active gravity to whichever planet surface is closer and draw a faint dashed tether line to the active core.",
                    "verify": "Jumping from the side facing the purple planet arcs across space, flips smoothly, and lands on the fox's planet.",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-en-4.svg",
                    "image_caption": "Jump between planets mid-air - dynamic nearest-orb gravity",
                },
                {
                    "title": "Add E-key interactions and a 3-task storybook ending",
                    "goal": "Complete the cozy loop with warm dialogue cards and a meteor shower finale.",
                    "explanation": "Tending the rose, sweeping the volcano, and greeting the fox give exploration a gentle heart.",
                    "prompt": "Update index.html so approaching the rose, volcano, or fox shows a floating 'Press E' prompt. Pressing E opens a warm translucent dialogue card and checks off that task (0/3 to 3/3 in the HUD). Completing all three triggers a gentle meteor shower and a Play Again button.",
                    "verify": "Interacting with all three props across both planets reaches 3/3 and triggers the starry finale.",
                    "image": "assets/media/guides/the-little-prince-across-the-stars-en-5.svg",
                    "image_caption": "Add warm dialogues & rose care - cozy narrative adventure",
                },
            ],
            "pitfalls": [
                ["Character oscillates rapidly between two planets", "Add 15px hysteresis before switching active planet gravity."],
                ["Character snaps upside-down abruptly on orb switch", "Smoothly interpolate rotation via shortest-angle lerp over 0.2 seconds."],
                ["Landing embeds feet inside the circle", "Clamp radial distance strictly to planet.r + playerHalfHeight on touchdown."],
                ["Character keeps running while dialogue is open", "Pause movement input while a dialogue card is active and close it on E or Space."],
            ],
        },
    },
    "saltline-first-person-shooter": {
        "zh": {
            "headline": "0 张贴图、0 个音频文件，全代码跑出第一人称射击：Saltline 极客原理拆解",
            "lead": "1.5 万赞的《Saltline》是 Anthropic 工程师用零人工干预连续迭代 8 小时跑出来的全代码 FPS——里面没有下载一张外部贴图，也没有一个 MP3 枪声。它怎么在纯代码里做出扎实射击手感？靠四招极客绝活：光线投射 3D 走廊、准星即时射线命中、Canvas 程序化贴图和 Web Audio 合成枪声。",
            "quick_start": {
                "difficulty": "中级（适合想从零搞懂 FPS 渲染与音效合成的开发者）",
                "time_estimate": "35–45 分钟（5 步做出零外部素材的纯代码 FPS）",
                "tools": "现代浏览器 + 任意 AI 编程助手",
                "run_cmd": "单文件 index.html，直接用浏览器打开即可开火",
            },
            "sections": [
                [
                    "光线投射（Raycasting）：用 2D 格子数组秒出 3D 第一人称走廊",
                    "不需要庞大 3D 模型加载器，只要一张 12×12 的二维数字地图（1 代表墙，0 代表空地）。每帧从玩家眼睛向左到右发射 160 条射线，记录每条射线撞墙的距离 dist，再在屏幕上按 1/dist 画出对应高度的竖条——《德军总部 3D》式的流畅第一人称走廊就诞生了。",
                ],
                [
                    "准星即时命中（Hitscan）与打击反馈三件套",
                    "FPS 射击爽不爽，80% 取决于开火瞬间的反馈：准星发射一条中心射线检测目标碰撞，命中瞬间同时触发三件事——准星弹出 0.12 秒红色 X 形击中标、敌人闪白、枪口亮起火光并微微上抬后坐力。",
                ],
                [
                    "零外部素材：Canvas 代码画砖墙 + Web Audio 代码合成枪声",
                    "《Saltline》最硬核的地方在于全流程零外部资源。墙面材质在离屏 64×64 Canvas 里用循环画出铆钉钢板与水泥纹理；枪声则在浏览器 Web Audio API 里把 0.12 秒白噪声穿过低通滤波器，叠加一个从 180Hz 速降到 40Hz 的低频振荡器——一开枪拳拳到肉！",
                ],
            ],
            "takeaways": [
                "用 2D 网格 + 射线投射（Raycasting）即可零依赖跑出 60 帧第一人称 3D 走廊。",
                "开火瞬间的 X 形击中标、敌人闪白与枪口后坐力三件套，是射击打击感的核心来源。",
                "用离屏 Canvas 生成 64×64 程序化贴图，彻底摆脱外部 PNG 加载与跨域烦恼。",
                "用 Web Audio API 混合滤波白噪声与速降正弦波，0 KB 外部音频即可合成清脆枪声。",
            ],
            "file_map": [
                ["RaycastRenderer", "光线投射 3D 渲染器", "从 2D 网格地图发射视锥射线，按距离透视绘制墙面与阴影衰减。"],
                ["HitscanWeapon", "准星射线与打击反馈", "检测中心准星命中、触发 X 击中标、枪口火光与后坐力动画。"],
                ["ProceduralTex", "离屏程序化贴图生成器", "用纯 Canvas 代码绘制金属板与砖墙纹理并按墙面 UV 采样。"],
                ["WebAudioGun", "纯代码枪声合成器", "实时合成白噪声冲击波与低频击发声，零外部音频依赖。"],
            ],
            "build_steps": [
                {
                    "title": "用 2D 网格光线投射搭出第一人称 3D 走廊",
                    "goal": "实现 WASD 移动、左右转身和带距离暗角的 3D 墙面渲染。",
                    "explanation": "右上角同时画一张 2D 小地图和扇形视野射线，让你一眼看懂“2D 射线怎么变成 3D 墙面”。",
                    "prompt": "用单文件 HTML 和 Canvas 2D 做一个零依赖 FPS 练习《Saltline 原型》。定义一张 10×10 网格地图（外圈与若干掩体为 1），用光线投射（Raycasting）渲染 3D 第一人称走廊（包含天花板、地面与随距离变暗的墙面，记得做 cos 鱼眼校正）。支持 WASD 移动与左右方向键/鼠标转身，右上角附带 2D 小地图与视野射线。",
                    "verify": "可以在 3D 走廊中流畅行走和转身，墙面笔直无鱼眼弯曲，右上角小地图实时同步位置与朝向。",
                    "image": "assets/media/guides/saltline-first-person-shooter-zh-1.svg",
                    "image_caption": "光线投射 3D 走廊 · 2D 网格实时变第一人称",
                },
                {
                    "title": "加上中心准星、枪口火光与即时命中反馈",
                    "goal": "点击鼠标开火发射中心射线，命中标靶瞬间弹出 X 形击中标。",
                    "explanation": "先在走廊里放 3 个醒目的红色立体标靶，开火命中立刻给准星加 X 闪红反馈，手感瞬间立起来。",
                    "prompt": "继续修改同一个文件。在屏幕中央画青色十字准星，下方画一把极简科幻手枪。在地图空地放置 3 个按深度排序渲染的红色标靶精灵。左键或空格开火时枪口闪出火光并轻微后坐力上抬，沿准星方向做命中检测：若击中未遮挡的标靶，准星弹出 0.15 秒红色 X 击中标且命中数加 1。",
                    "verify": "瞄准红色标靶开火时枪口闪光、准星弹出红色 X 击中标且计数加 1；隔着墙开火不会误判穿墙命中。",
                    "image": "assets/media/guides/saltline-first-person-shooter-zh-2.svg",
                    "image_caption": "准星射线与击中反馈 · 杜绝穿墙误判",
                },
                {
                    "title": "用离屏 Canvas 代码生成墙面程序化贴图",
                    "goal": "零外部 PNG 图片，把单色墙升级为带铆钉接缝的工业钢板墙。",
                    "explanation": "在内存里画一张 64×64 的金属板图案，射线撞墙时按命中偏移量采样对应像素列，质感直接翻倍。",
                    "prompt": "继续修改同一个文件。不加载任何外部图片，在初始化时用离屏 64×64 Canvas 绘制一张带接缝、铆钉和轻微噪点的工业金属墙贴图。修改光线投射渲染器，按每条射线撞墙的水平小数位采样对应贴图列，再叠加距离阴影。",
                    "verify": "走廊墙面从纯色块变成清晰的工业金属面板，走近能看到接缝和铆钉，且帧率依然流畅 60 帧。",
                    "image": "assets/media/guides/saltline-first-person-shooter-zh-3.svg",
                    "image_caption": "纯代码程序化贴图 · 零外部 PNG 做出金属质感",
                },
                {
                    "title": "用 Web Audio API 纯代码合成枪声与命中提示音",
                    "goal": "0 KB 外部音频文件，开火有干脆枪声、命中带清脆“叮”声。",
                    "explanation": "声音是射击手感的半条命。用滤波白噪声做枪口爆裂感，高频短正弦波做命中反馈，完全零资源依赖。",
                    "prompt": "继续修改同一个文件。用原生 Web Audio API 编写两个纯代码音效函数：playGunshot()（0.12 秒带通白噪声叠加 180Hz 速降至 45Hz 的短促低频）和 playHitTick()（0.06 秒 1400Hz 清脆命中提示音）。开火和命中标靶时分别触发，并在左上角加一个静音开关。",
                    "verify": "点击开火能听到干脆有力的合成枪声，打中标靶额外响起清脆高音提示，静音开关可随时关闭声音。",
                    "image": "assets/media/guides/saltline-first-person-shooter-zh-4.svg",
                    "image_caption": "Web Audio 合成枪声 · 0 KB 音频文件即开即响",
                },
                {
                    "title": "加入标靶血条、巡逻移动与波次通关闭环",
                    "goal": "把静态靶场升级为有血量、会移动、分波次的完整 FPS 小游戏。",
                    "explanation": "每个目标 3 枪击破，清空当前波次自动刷新更快的下一波，整套零素材 FPS 闭环就齐活了。",
                    "prompt": "继续修改同一个文件。给每个红色标靶加上 3 点血量（头顶画迷你血条）、缓慢左右巡逻移动和受击闪白效果；血量归零时爆开碎片消失。顶部 HUD 显示当前波次、剩余目标数、弹药/装弹（按 R 装弹），清空当前波次后自动进入下一波并略微加快目标移速。",
                    "verify": "标靶在走廊里移动，打中 1 枪血条减一并闪白，打满 3 枪击毁；清光 3 个目标后顺利提示进入第 2 波。",
                    "image": "assets/media/guides/saltline-first-person-shooter-zh-5.svg",
                    "image_caption": "血条、巡逻与波次升级 · 完整零素材 FPS 闭环",
                },
            ],
            "pitfalls": [
                ["正对墙面看过去墙变成圆弧鱼眼畸变", "计算墙高时必须用垂直距离 perpDist = rawDist * Math.cos(rayAngle - playerAngle)。"],
                ["躲在墙后的标靶还是画在了墙前面", "射线渲染时把每一列的墙距存入 zBuffer[]，画标靶每一竖条前先比对 spriteDist < zBuffer[x]。"],
                ["浏览器初次打开没有声音", "Web Audio Context 必须在用户第一次点击鼠标或按键事件里调用 resume() 解锁。"],
                ["走近墙角时穿墙卡进地图网格里", "移动碰撞检测保留 0.25 格安全半径，并分别对 X 和 Y 轴独立检测以便沿墙滑动。"],
            ],
        },
        "en": {
            "headline": "Zero PNGs, zero MP3s, 100% code: inside Saltline's procedural first-person shooter",
            "lead": "Built autonomously over 8 hours of zero-intervention iteration by an Anthropic engineer, Saltline proved an entire FPS can live in pure code—no downloaded textures, no sound packs. Its punchy feel rests on four classic engineering tricks: 2D-grid raycasting, hitscan feedback, off-screen procedural textures, and Web Audio synthesized gunshots.",
            "quick_start": {
                "difficulty": "Intermediate (great deep dive into zero-asset FPS basics)",
                "time_estimate": "35-45 min (5 progressive checkpoints in one file)",
                "tools": "Modern browser + AI coding assistant",
                "run_cmd": "Single index.html file, open directly in any browser",
            },
            "sections": [
                [
                    "2D-grid raycasting projects a 3D corridor with zero 3D libraries",
                    "Store the arena as a tiny 10x10 matrix of walls and floor tiles. Casting 160 rays across your field of view each frame and drawing vertical strips scaled by 1 / perpDist recreates crisp Wolfenstein-style 3D corridors at 60 fps.",
                ],
                [
                    "Hitscan accuracy plus the three-part impact triad",
                    "Great gun feel is 80% feedback. Firing a center-screen ray that checks depth against the wall z-buffer prevents shooting through walls, while flashing an X hitmarker, whitening the target, and kicking the gun upward makes every shot feel snappy.",
                ],
                [
                    "Procedural Canvas textures and Web Audio gunshots replace external assets",
                    "Drawing a 64x64 riveted steel panel onto an off-screen Canvas gives walls industrial grit with zero PNG fetches. Meanwhile, mixing 120ms of filtered white noise with a fast 180Hz-to-45Hz oscillator drop synthesizes crisp gunshots straight in the browser.",
                ],
            ],
            "takeaways": [
                "Use cos-corrected raycasting over a 2D grid to render fast, zero-dependency 3D corridors.",
                "Always keep a per-column z-buffer so sprites and hitscan shots never clip through walls.",
                "Generate 64x64 procedural textures in an off-screen Canvas to eliminate external image assets.",
                "Synthesize gunshots and hit ticks with Web Audio API so audio works instantaneously at 0 KB cost.",
            ],
            "file_map": [
                ["RaycastRenderer", "Raycasting 3D view", "Casts FOV rays over a 2D map, corrects fisheye, and fills a column z-buffer."],
                ["HitscanWeapon", "Crosshair & impact FX", "Tests center-ray hits against the z-buffer and triggers X hitmarkers + recoil."],
                ["ProceduralTex", "Code-drawn wall panels", "Paints 64x64 riveted steel textures onto an off-screen Canvas for UV slicing."],
                ["WebAudioGun", "Procedural sound synth", "Generates bandpass-noise gunshots and high-pitch hit ticks in Web Audio."],
            ],
            "build_steps": [
                {
                    "title": "Build a raycast 3D corridor from a 10x10 grid",
                    "goal": "Render smooth, fisheye-free first-person walls with WASD movement and a 2D minimap.",
                    "explanation": "Showing the 2D minimap and ray fan in the corner makes raycasting math crystal clear while you walk.",
                    "prompt": "Create a single-file Canvas 2D zero-dependency FPS exercise called Saltline Proto in index.html. Define a 10x10 grid map (outer border and cover blocks = 1) and render a 3D first-person corridor via raycasting with cosine fisheye correction and distance shading. Support WASD movement and arrow/mouse turning, with a top-right 2D minimap showing the ray fan.",
                    "verify": "Walking and turning feel smooth, straight walls show zero fisheye bending, and the minimap tracks position live.",
                    "image": "assets/media/guides/saltline-first-person-shooter-en-1.svg",
                    "image_caption": "Build a raycast first-person arena - 2D grid to 3D view",
                },
                {
                    "title": "Add crosshair, muzzle flash, and z-buffered hitscan",
                    "goal": "Fire instant center rays at targets with crisp X hitmarkers and proper wall occlusion.",
                    "explanation": "Comparing target distance against the wall z-buffer stops shots from hitting enemies behind cover.",
                    "prompt": "Update the same index.html. Draw a cyan center crosshair and a minimal sci-fi blaster at the bottom. Place 3 red target sprites in open tiles sorted by depth and occluded via the column z-buffer. Clicking or pressing Space flashes the muzzle, kicks the gun upward, and if an unobstructed target is hit, flashes a 0.15s red X hitmarker and increments Hits.",
                    "verify": "Shooting visible targets flashes the red X hitmarker and increments Hits; shooting at a wall-blocked target does not register.",
                    "image": "assets/media/guides/saltline-first-person-shooter-en-2.svg",
                    "image_caption": "Add crosshair & hitscan feedback - proper wall occlusion",
                },
                {
                    "title": "Paint procedural 64x64 metal wall textures in code",
                    "goal": "Upgrade flat walls to riveted steel panels without loading a single PNG.",
                    "explanation": "Sampling column slices from an off-screen Canvas texture transforms flat blocks into an atmospheric corridor.",
                    "prompt": "Update index.html to generate a 64x64 industrial steel panel texture (seams, rivets, subtle grain) on an off-screen Canvas at startup—zero external images. Sample the matching texture column for each ray hit and multiply by distance shading.",
                    "verify": "Walls display crisp riveted steel panels up close while maintaining a smooth 60 fps.",
                    "image": "assets/media/guides/saltline-first-person-shooter-en-3.svg",
                    "image_caption": "Generate procedural wall textures - zero PNG assets",
                },
                {
                    "title": "Synthesize gunshots and hit ticks via Web Audio API",
                    "goal": "Add punchy procedural sound effects at 0 KB asset cost.",
                    "explanation": "Unlocking AudioContext on the first click lets filtered noise bursts and high-pitched hit ticks fire instantaneously.",
                    "prompt": "Update index.html with two pure Web Audio API functions: playGunshot() (120ms bandpass white noise plus a 180Hz-to-45Hz pitch drop) and playHitTick() (60ms crisp 1400Hz confirmation ping). Trigger them on fire and hit, and add a top-left Mute toggle.",
                    "verify": "Firing plays a punchy synthesized shot, landing a hit adds a crisp high tick, and Mute silences audio cleanly.",
                    "image": "assets/media/guides/saltline-first-person-shooter-en-4.svg",
                    "image_caption": "Synthesize gunshots via Web Audio - 0 KB audio assets",
                },
                {
                    "title": "Add target HP bars, patrol movement, and waves",
                    "goal": "Complete the playable FPS loop with moving targets, R reload, and escalating waves.",
                    "explanation": "Three shots per target and automatic wave progression make the arena genuinely replayable.",
                    "prompt": "Update index.html to give each target 3 HP (with a floating mini HP bar), slow patrol movement, and a white hit flash; defeating a target bursts debris particles. Add a HUD for Wave, Targets Left, and Ammo (press R to reload). Clearing all targets spawns the next faster wave.",
                    "verify": "Targets patrol the hallway, flash white and lose HP per shot, shatter after 3 hits, and advance cleanly to Wave 2.",
                    "image": "assets/media/guides/saltline-first-person-shooter-en-5.svg",
                    "image_caption": "Add target HP, patrol & waves - complete all-code FPS",
                },
            ],
            "pitfalls": [
                ["Flat walls bulge outward near screen edges", "Multiply raw ray distance by Math.cos(rayAngle - playerAngle) before computing wall height."],
                ["Targets behind walls render on top of walls", "Store perpendicular wall distance per screen column in zBuffer[] and test each sprite strip against it."],
                ["No audio plays on first click", "Call audioCtx.resume() inside the first user click or keydown handler."],
                ["Player clips through wall corners", "Keep a 0.25-tile collision margin and resolve X and Y movement axes separately for smooth wall sliding."],
            ],
        },
    },
}


def has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff\uf900-\ufaff]", text))


def main() -> None:
    all_six = {**PART1_GUIDES, **PART2_GUIDES}
    for gid, item in all_six.items():
        for lang in ("zh", "en"):
            block = item[lang]
            assert len(block["sections"]) >= 3, f"{gid}.{lang} needs >=3 sections"
            assert len(block["takeaways"]) >= 3, f"{gid}.{lang} needs >=3 takeaways"
            assert len(block["build_steps"]) == 5, f"{gid}.{lang} needs 5 build_steps"
            if lang == "en":
                assert not has_cjk(json.dumps(block, ensure_ascii=False)), f"{gid}.en has CJK!"

    svgs = generate_svgs(ROOT / "docs" / "assets" / "media" / "guides")
    deep_path = ROOT / "data" / "deep_guides.json"
    existing = json.loads(deep_path.read_text(encoding="utf-8-sig"))
    for gid, payload in all_six.items():
        existing[gid] = payload
    deep_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Merged {len(all_six)} Top-6 deep guides into {deep_path} (total={len(existing)}) and generated {len(svgs)} SVGs.")


if __name__ == "__main__":
    main()
