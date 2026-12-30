# AI Game Atlas · AI 代码游戏灵感与学习库

每天自动发现并整理的**浏览器可玩 AI 代码游戏**索引站，面向游戏开发爱好者：既能直接点开试玩，也重点整理 **GitHub 开源源码** 与 **制作思路/提示词拆解**。

- **已收录可玩游戏**：53 款
- **含 GitHub 开源源码**：20 款
- **含制作方法/提示词拆解**：53 款
- **最近更新**：2026-12-30
- **在线浏览（带检索与多维筛选）**：https://ggyiyi888-ship-it.github.io/ai-game-atlas/

## 精选开源与近期收录（Top 30）

| 游戏 | 玩法 & 技术栈 | 制作思路摘要 | 链接 |
| --- | --- | --- | --- |
| **Tailfin · 实景地球浏览器飞行模拟** `开源` | 竞速/物理 · Three.js · WebGPU | 把卫星瓦片流式加载与 WebGPU TSL 大气散射着色器结合，仓库公开了完整的气动模型和相机跟随逻辑。 | [试玩](https://github.com/felixpy/tailfin) · [源码](https://github.com/felixpy/tailfin) · [原帖](https://x.com/gofelixpy/status/2132500262023799267) |
| **Breakwater · 18 分钟写实 FPS** `开源` | 射击 FPS · Three.js · WebGL2 | 核心提示词非常直接：先要求打造超写实 FPS，再让模型自动录制剪辑宣传片；适合对比极简高层提示词在长程编码模型下的发挥空间。 | [试玩](https://github.com/RezAIT00/breakwater) · [源码](https://github.com/rezait00/breakwater) · [原帖](https://x.com/RezAIT00/status/2131490871396663501) |
| **Slay the Singularity · 肉鸽卡牌** `开源` | 策略/模拟 · HTML5 / JS · Canvas 2D | 采用两步法：第一轮搭建核心卡牌效果、回合状态机与爬塔路线；第二轮集中打磨卡面排版、出牌动画和伤害数字反馈。 | [试玩](https://github.com/HLgangban/slay-the-singularity) · [源码](https://github.com/hlgangban/slay-the-singularity) · [原帖](https://x.com/798145343h/status/2131681016695931359) |
| **Komorebi · 日式森林自驾** `开源` | 竞速/物理 · Three.js · 单文件 | 全部场景几何、林间丁达尔光线与驾驶控制封装在单文件 HTML 产物中，适合研究极简氛围渲染与光照参数配置。 | [试玩](https://github.com/Leonxlnx/komorebi) · [源码](https://github.com/leonxlnx/komorebi) · [原帖](https://x.com/LexnLin/status/2135779173344194869) |
| **Blockworld HDR · 19 分钟体素沙盒** `开源` | 沙盒/3D 探索 · Three.js · WebGL2 | 开启高推理档位一次构建区块网格剔除（Chunk Meshing）与 HDR 后处理管线，代码结构清晰易于二次扩展。 | [试玩](https://github.com/RezAIT00/agent-demos/tree/main/prompts/blockworld-hdr) · [源码](https://github.com/rezait00/agent-demos) · [原帖](https://x.com/RezAIT00/status/2131483644208496761) |
| **零依赖单提示词浏览器游戏引擎** `开源` | 动作/平台 · Canvas 2D · 纯代码无素材 | 强制约束『零外部依赖 + 程序化纹理 + Web Audio 合成音效』，直接把 AI 逼出最干净的原语渲染管线，仓库源码非常适合精读学习。 | [试玩](https://github.com/vinilana/browser-game-engine) · [源码](https://github.com/vinilana/browser-game-engine) · [原帖](https://x.com/oviniciuslana/status/2103086714772463953) |
| **Worm Rider · 沙虫骑士** `开源` | 动作/平台 · Three.js · 纯代码无素材 | 在 Claude Code 中用 10 条渐进式提示词迭代完成：先搭基础物理与沙丘网格，再逐步细化沙虫关节动画、粒子沙尘和镜头震动。 | [试玩](https://github.com/amirmushichge/worm-rider) · [源码](https://github.com/amirmushichge/worm-rider) · [原帖](https://x.com/AmirMushich/status/2119937977426338283) |
| **Fly-In Kit · 真实街区咖啡豆飞行** `开源` | 竞速/物理 · Three.js · OSM 地理数据 | 用真实地图建筑轮廓数据自动挤出低模城市，再叠加简单易上手的收集-降落玩法循环，是『真实地理数据 + 轻玩法』的绝佳范本。 | [试玩](https://github.com/amirmushichge/fly-in-kit) · [源码](https://github.com/amirmushichge/fly-in-kit) · [原帖](https://x.com/AmirMushich/status/2122421769462284615) |
| **Monaco Grand Prix · 摩纳哥 F1 竞速** `开源` | 竞速/物理 · Three.js · WebGL2 | 亮点在电影感运镜衔接：先做路径插值镜头俯冲，再无缝切到第一人称座舱视角与 AI 对手车路线追踪。 | [试玩](https://github.com/diegocp01/experiments_and_benchmarks/tree/main/monaco/opus-5.6-max-ultracode) · [源码](https://github.com/diegocp01/experiments_and_benchmarks) · [原帖](https://x.com/diegocabezas01/status/2136085484266766360) |
| **Ashfall · 可破坏竞技场格斗** `开源` | 动作/平台 · Three.js · Godot | 非常稀缺的『同一玩法双引擎对照』仓库：可直接对比 AI 在 Three.js 网页原型和 Godot 正式工程里的架构组织差异。 | [试玩](https://github.com/duolahypercho/ashfall) · [源码](https://github.com/duolahypercho/ashfall) · [原帖](https://x.com/ziwenxu_/status/2135470236703117597) |
| **Swalpa Adjust · 班加罗尔三轮车飙车** `开源` | 竞速/物理 · Three.js · HTML5 / JS | 用强地域题材包裹经典三线躲避/漂移街机核心循环，开源代码展示了轻量障碍物池化复用与节奏提速曲线。 | [试玩](https://github.com/ritikramuka/roadrash-bangalore) · [源码](https://github.com/ritikramuka/roadrash-bangalore) · [原帖](https://x.com/ritik_ramuka16/status/2136065761630446033) |
| **Polandia Rally · WebGPU 拉力赛车** `开源` | 竞速/物理 · WebGPU · Three.js | 演示了如何站在现有开源赛车基准项目之上借助 AI 改赛道、调悬挂手感和适配 WebGPU 渲染。 | [试玩](https://polandia-rally.devqa.space) · [源码](https://github.com/lukaslewandowski/polandia-rally) |
| **ess-lang** `开源` | 其他 · HTML5 / JS | 基于 HTML5 / JS 构建，借助 AI 辅助编程 生成核心玩法与场景代码。 | [试玩](http://webwagon.pages.dev/e-lang) · [源码](https://github.com/andresdev859674/ess-lang) |
| **Passbound Sky · 3D 旷野摩托骑行** `开源` | 竞速/物理 · Three.js · WebGL2 | 开源仓库包含完整车辆物理调参、地形分块加载与触屏虚拟按键适配，适合学习 Web 3D 载具操控手感怎么调。 | [试玩](https://skmainuddin745-spec.github.io/Passbound-Sky) · [源码](https://github.com/skmainuddin745-spec/passbound-sky) |
| **GARÚA · 1:1 秘鲁利马街区探索** `开源` | 沙盒/3D 探索 · Three.js · OSM 地理数据 | 结合真实街区地图数据与轻量化程序化立面着色，适合学习如何在浏览器里流畅渲染大面积真实城市空间。 | [试玩](https://garua-lima.pages.dev) · [源码](https://github.com/adam-rosler/garua) |
| **Spindle City · 开放街区 3D 驾驶** `开源` | 沙盒/3D 探索 · Three.js · WebGL2 | 开源仓库拆解了城市道路网碰撞、小地图导航和车辆转向阻尼，直接可作 3D 开放驾驶脚手架参考。 | [试玩](https://sdefendre.github.io/spindle-city) · [源码](https://github.com/sdefendre/spindle-city) |
| **MOBstacle · 像素多人网页 MMO** `开源` | RPG/冒险 · Canvas 2D · WebSocket | 适合想研究 AI 辅助做多人网页游戏的开发者，源码覆盖房间广播、客户端预测与像素精灵渲染。 | [试玩](https://mobstacle.rickert.cc) · [源码](https://github.com/r1ckst3/mobstacle) |
| **Vana Rush · 纯 JS 无尽跑酷** `开源` | 动作/平台 · Canvas 2D · HTML5 / JS | 经典固定步长游戏循环 + 碰撞盒检测 + 速度递增机制，非常适合新手对照学习 2D 跑酷基础架构。 | [试玩](https://abhas9.github.io/vana-rush) · [源码](https://github.com/abhas9/vana-rush) |
| **SHADOW SIX · 盟军敢死队 Three.js 复刻** `开源` | 策略/模拟 · Three.js · WebGL2 | 完整实现了等距斜视角、敌人视野锥实时检测、巡逻路径与小队潜行指令，开源源码含金量极高。 | [试玩](https://jaher.github.io/shadow-six) · [源码](https://github.com/jaher/shadow-six) |
| **vibe-gp** `开源` | 竞速/物理 · Three.js · WebGPU | 开源项目（详见 GitHub README）：# Vibe GP [](https://occupiedporcupine.github.io/vibe-gp/) Vibe GP | [试玩](https://occupiedporcupine.github.io/vibe-gp) · [源码](https://github.com/occupiedporcupine/vibe-gp) |
| Aftershock · 一键生成物理破坏游戏 | 竞速/物理 · Three.js · 物理破坏 | 先跑通刚体碎片崩塌与镜头震动的核心爽感，再按模块化地图思路追加新场景（邮轮），展示了『核心物理玩法优先』的迭代节奏。 | [试玩](https://www.spawn.co/@mattshumer/aftershock) · [原帖](https://x.com/mattshumer_/status/2131474253505573013) |
| 小王子：星际漫游 | RPG/冒险 · Three.js · WebGL2 | 不是一次抽卡，而是持续 16 天的精细迭代：每个星球独立成章，靠统一的球面重力行走与柔和色调把氛围拉满。 | [试玩](https://littleprince.dev) · [原帖](https://x.com/Saccc_c/status/2109962425512734739) |
| Saltline · 全代码生成第一人称射击 | 射击 FPS · Three.js · 纯代码无素材 | 长程自主 Agent 范例：给足架构约束与自测闭环，让模型用程序化几何体、Canvas 动态纹理和 Web Audio 合成所有资产，完全绕开美术管线瓶颈。 | [试玩](https://claude.ai/artifact/BGY1SztrAYcJQHSsnHHGmp) · [原帖](https://x.com/felixrieseberg/status/2119925633564463609) |
| BLACK RAIN: Requiem · 暴雨丧尸城 | 射击 FPS · Three.js · WebGL2 | 用少量 Pro 额度在 50 分钟内优先攻克氛围三件套（体积雾 + 湿润地面高光 + 粒子雨滴），低成本做出主机级画面观感。 | [试玩](https://blackrain-last-district-7gz.tokengremlin.chatgpt.site) · [原帖](https://x.com/TokenGremlin/status/2131546330287784256) |
| SHUTO / EDENFALL · 赛博都市开放飙车 | 竞速/物理 · Three.js · WebGL2 | 经典『两段式提示法』：第 1 轮把驾驶手感与道路网络立住，第 2 轮专攻美术主题换皮与霓虹光照，避免单次提示词过载。 | [试玩](https://shuto-edenfall.tokengremlin.chatgpt.site) · [原帖](https://x.com/TokenGremlin/status/2132062028676112460) |
| Emberwick · 纯 WebGL2 像素银河恶魔城 | 动作/平台 · WebGL2 · 纯代码无素材 | 抛弃传统 Sprite Sheet，直接用 Fable 5.2 写自定义 WebGL2 着色器做低分辨率像素光影、法线反射与角色骨骼动画。 | [试玩](https://xikhar.github.io/emberwick-demo) · [原帖](https://x.com/xikhar/status/2127443467651747840) |
| Kid Goku: Beyond the Clouds 龙珠同人跑酷 | 其他 · Three.js | 作者公开了制作说明/技术特点：A Dragon Ball fan runner game set on Mount Paozu, a tribute to the first ep | [试玩](https://app.usecrayon.ai/play/3a9001a5-28fa-4ae0-ba5c-3b068d1912a4) · [原帖](https://x.com/aniketjart/status/2113427367477878971) |
| Wildbrush · 画笔开放世界冒险 | RPG/冒险 · Three.js · WebGL2 | 把核心特色机制（画笔交互解谜与战斗）作为全流程主轴，由浅入深串联大世界探索、机关神庙与 Boss 战。 | [试玩](https://wildbrush.vercel.app) · [原帖](https://x.com/DannyLimanseta/status/2104215873120764032) |
| BLACKTIDE · 黑帆海盗船炮战 | 策略/模拟 · Three.js · 纯代码无素材 | 精准聚焦『波浪浮力摇晃 + 侧舷抛物线火炮瞄准 + 船体受损反馈』三个核心循环，20 分钟就能出高完成度原型。 | [试玩](https://blacktide.ododo1981.chatgpt.site) · [原帖](https://x.com/akakuma0219/status/2131561938668945746) |
| Brushwild · 300KB 单文件彩铅开放 RPG | RPG/冒险 · WebGL2 · 单文件 | 极致的『艺术风格定向提示词』示范：明确指定钢笔线稿 + 彩色铅笔纸纹 Shader，把程序化低模瞬间变成高级插画风。 | [试玩](https://kevintngo.github.io/procedural-rpg) · [原帖](https://x.com/kevin_t_ngo/status/2125321244686029289) |

## 免责声明与移除申请

所有作品、代码与原始演示视频的版权均归各自创作者所有。本仓库仅作为学习交流索引，保留 1.5 秒低清预览动图（≤ 80 KB）并完整署名与链接原作者出处，不托管任何第三方游戏本体或完整视频。原作者如希望修改署名或撤下预览/条目，请提交 GitHub Issue，会尽快处理。
