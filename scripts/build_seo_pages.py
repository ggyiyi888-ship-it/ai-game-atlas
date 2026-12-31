"""Generate AdSense-ready bilingual (zh-CN + en) compliance pages, SEO open-source guides, robots.txt, and sitemap.xml."""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from scripts.common import load_json
from scripts.i18n_en import (
    FLAGSHIP_ARTICLES_EN,
    derive_english_fields,
    has_cjk,
    translate_genre_en,
    translate_tag_en,
)

CUSTOM_DOMAIN = "xiayxi.com"
BASE_URL = f"https://{CUSTOM_DOMAIN}"
GSC_VERIFY_FILE = "googleb99b62ce83ffcda8.html"
GSC_META_CONTENT = "CFL3ahf1MtnJh3rjKu5_LpT8X9cNA8o67KQfEgE13gI"
ADSENSE_CLIENT = "ca-pub-1175815813540648"
ADSENSE_PUB_ID = "pub-1175815813540648"
_ACTIVE_CSS_VER = ""

# Hand-crafted flagship deep-dive engineering articles (zh-CN)
FLAGSHIP_ARTICLES: dict[str, dict[str, Any]] = {
    "worm-rider": {
        "headline": "《Worm Rider》源码深度拆解：仅 16 个原生 JS、0 模型 0 贴图如何做出《沙丘》电影质感",
        "lead": "很多人用 AI 写 3D 游戏时一上来就堆整个大世界，结果画面越改越糊。翻开 amirmushichge/worm-rider 的 16 个源码文件，能学到一套极度克制又高效的浏览器 3D 工程打法。",
        "sections": [
            (
                "一、为什么单次会话没写崩？先搭「资产实验室」再拼游戏",
                "作者在 README 中公开了完整开发顺序：没有一上来生成整套开放世界，而是先做了一张静态基准帧 look-frame-01.html 定死沙漠阳光、雾效与光比；随后建立独立的资产实验室 lab.html（支持 ?a=truck|rock|worm 参数），把卡车、岩石和巨型沙虫分别放进真实光照下逐个调到电影级质感，达标后才拼进 world.js 与 game.js，甚至顺手写了 src/capture.js 来做锁 60fps 录屏与离线音频渲染。",
            ),
            (
                "二、核心源码（src/wormrig.js）：直模型 + GPU 顶点着色器实时折弯",
                "全文件仅 111 行。沙虫网格在 worm.js 里其实是笔直建出来的；运动时程序并不在 CPU 里改写数万个顶点，而是每帧把一条轨迹脊柱上的位置 P、切线 T、法线 N 写入一张 N × 3 大小的浮点 DataTexture（tSpine）传给显卡。随后通过 mat.onBeforeCompile 注入不到 10 行 GLSL 的 spineFrame(position.z)，在顶点着色器里用 texelFetch 插值局部标架、外积求出副法线，并叠加正弦呼吸脉冲 1 + uPulse * sin(position.z * 0.21 + uWTime * 2.4)。最老道的细节在于连阴影深度材质 customDepthMaterial 也套了同一份 bendable() 折弯逻辑——否则沙虫钻沙弯了，地上的影子仍是直的一眼穿帮。",
            ),
            (
                "三、68 行纯代码沙丘声场（src/audio.js）与务实工程减法",
                "在没有任何外部录音文件的降级模式下，src/audio.js 靠 Web Audio 的 DynamicsCompressor 接三路噪声滤波（85Hz 低通地底轰鸣 rumble、2600Hz 带通沙砾摩擦 hiss、140Hz 低通潜沙闷响 under）以及 37Hz 正弦超低频和 4 路微失谐锯齿波铺底，由 (speed, surface, depth) 三个物理量实时驱动。同时作者果断做减法：不搞昂贵的地形网格实时形变，改用拖痕丝带（furrow ribbon）和扬尘粒子模拟破沙；动态阴影只覆盖玩家周围 150 米，远处直接预烘焙。",
            ),
        ],
        "takeaways": [
            "做 AI 3D 游戏前先建静态基准帧和独立资产预览页（lab.html），隔离调光调材质。",
            "长条形柔性生物优先用浮点纹理 + GPU 顶点着色器变形，记得同步处理 customDepthMaterial 阴影。",
            "用视觉欺骗（拖痕丝带、150 米近景动态阴影、动态降分辨率）换取浏览器端稳定 60fps。",
        ],
    },
    "a-one-shot-browser-game-with-no-libraries": {
        "headline": "《Aether Engine》源码深度拆解：浏览器里的 11 级延迟 HDR 渲染管线与双游戏引擎架构",
        "lead": "vinilana/browser-game-engine 表面看像一个体素演示，翻开 87 个模块文件才发现它是一套完整的自研 WebGL2 延迟渲染引擎，同一套底座上直接运行着超写实体素游戏 VoxelCraft 和帝国时代风 RTS 游戏 Reinos。",
        "sections": [
            (
                "一、536 行 RenderPipeline.js：在浏览器里搭建 3A 级 11 步渲染图",
                "项目仅借用 Three.js 封装 WebGL2 缓冲与着色器，自己手写了完整的延迟 HDR 渲染管线：ShadowCascades 级联阴影 → 大气散射天空 → 3 路多目标输出 G-Buffer（3 MRT）→ 屏幕空间环境光遮蔽 SSAO → 延迟主光照 → 前向透明通道（专门处理水体折射、玻璃与特效）→ 体积光散射 → 时间性抗锯齿 TAA → 多级泛光 Bloom → 自动曝光 → 色调映射 Tonemap。",
            ),
            (
                "二、图形学老手细节：16 采样 Halton 序列与 overlayScene 防武器残影",
                "在 RenderPipeline.js 顶部可以看到标准的 16 采样 Halton(2, 3) 低差异抖动序列，用于逐帧亚像素微移投影矩阵来消除体素边缘锯齿。更关键的是作者单独声明了 overlayScene 与 overlayCamera 用来渲染第一人称手部和火把/工具，并明确安排在 TAA 之后、Tonemap 之前合成——因为第一人称手持道具如果进入 TAA 时域历史混合，快速转动视角时会拉出非常明显的残影。",
            ),
            (
                "三、零贴图程序化 PBR（TextureSynth.js）与 Web Worker 异步云层",
                "214 行的 TextureSynth.js 按确定性字符串种子（seedFromString）和无缝平铺噪声（TileNoise）在 Float32Array 中生成每个方块的色彩与高度场，自动求导出切线空间法线与缝隙遮蔽（Cavity AO），最终打包成 Albedo、Normal+Height、Roughness/Metalness/AO/Emission 三张标准 RGBA8 PBR 贴图。重计算量的三维云层噪声则剥离到 cloudNoise.worker.js 后台线程运行，保证主渲染帧率稳定。",
            ),
        ],
        "takeaways": [
            "与其让 AI 零散堆叠单局玩法，不如先搭好清晰的渲染管线与通用资产底座，再复用出多款游戏。",
            "第一人称武器/手部模型务必在 TAA 后单独叠加（overlayScene），彻底避免挥动拖影。",
            "用代码高度场自动推导法线与 AO，零外部贴图也能做出逼近 3A 的 PBR 立体质感。",
        ],
    },
    "tailfin-an-open-source-flight-sim-for-the-browse": {
        "headline": "《Tailfin》架构深度拆解：WebGPU 实景地球体积云防机翼鬼影与 7 行神级 AGENTS.md",
        "lead": "felixpy/tailfin 是浏览器端少见的生产级开源 WebGPU 飞行模拟器，带完整的架构文档、自动化单测和卫星地球流式地形加载，非常值得研究它如何攻克大尺度 3D 模拟的经典难题。",
        "sections": [
            (
                "一、Floating Origin 浮动原点：彻底消灭大地图坐标抖动",
                "在大尺度地球飞行模拟中，飞机飞出几十公里后 32 位浮点精度会迅速劣化，导致机身和仪表盘高频颤动。Tailfin 的 atlas-streamer.ts 会随着飞机移动不断把局部坐标系原点重置回飞机脚下，同时同步重投影空域内的 AI 航班与已投放空投物资，让飞机永远处于高精度原点附近。",
            ),
            (
                "二、体积云防机翼鬼影与超过 100 万像素自动隔列采样",
                "飞机高速穿过体积云时最难解决的是机翼在时域历史缓冲里留下的「鬼影（Ghosting）」。Tailfin 的 cloud-raymarch-shader.ts 先只积分飞机后方的云墙，防止移动的机翼把下一帧的历史缓冲挖出黑洞；合成阶段（cloud-composite-shader.ts）用一个跟当前机型等大的球体边界识别机身表面来计算前景雾气，而球外的空投物体仍走普通场景深度遮挡。为了稳帧，cloud-volume.ts 用两张随模拟时钟形变的移动 3D 网格缓存广域光照；当画面超过 100 万像素时，cloud-sampling.ts 自动切换为隔列交替光线步进，一遇到切镜头、急转弯、闪电或近雾立即满血切回全采样。",
            ),
            (
                "三、根目录里仅有 7 行却最值钱的 AGENTS.md",
                "仓库根目录的 AGENTS.md 只有两段话，却精准封死了 AI 写 3D 游戏最容易偷懒的地方：明确要求 AI 在审查代码时对照真实世界参考检查尺度、物理关系与运动，揪出误导玩家的简化，并紧盯实时 WebGPU 切换时的卡顿（judder）、重影（ghosting）与比例失真（lost scale）。把什么叫「翻车」写成可执行的验收红线，AI 迭代出的工程质量才会质变。",
            ),
        ],
        "takeaways": [
            "大世界 3D 项目尽早引入 Floating Origin（浮动原点），避免后期全盘重构坐标系。",
            "体积云与动态前景物体叠合时，通过球体/前景深度隔离防时域鬼影，并按画幅与镜头状态动态降采样。",
            "给项目配一份简短具体的 AGENTS.md 质量底线清单，比写千字泛泛提示词有效得多。",
        ],
    },
}


def _page_shell(
    title: str,
    description: str,
    body_html: str,
    css_href: str = "./styles.css",
    home_href: str = "./index.html",
    guides_href: str = "./guides/index.html",
    collections_href: str | None = None,
    about_href: str = "./about.html",
    privacy_href: str = "./privacy.html",
    disclaimer_href: str = "./disclaimer.html",
    canonical_path: str = "/",
    alt_zh_path: str = "/",
    alt_en_path: str = "/en/",
    switch_href: str = "./en/index.html",
    lang: str = "zh-CN",
    repo_url: str = "https://github.com/ggyiyi888-ship-it/ai-game-atlas",
    css_ver: str = "",
) -> str:
    is_en = lang.lower().startswith("en")
    eff_css_ver = css_ver or _ACTIVE_CSS_VER
    css_href_v = f"{css_href}?v={eff_css_ver}" if (eff_css_ver and "?" not in css_href) else css_href
    col_href = collections_href or ("../collections/index.html" if home_href.startswith("..") else "./collections/index.html")
    canonical = f"{BASE_URL}{canonical_path}"
    alt_zh_url = f"{BASE_URL}{alt_zh_path}"
    alt_en_url = f"{BASE_URL}{alt_en_path}"

    brand_sub = "Playable AI-Coded Games & Open-Source Lab" if is_en else "AI 代码游戏灵感与学习库"
    nav_all = "All Games" if is_en else "全部游戏"
    nav_prompts = "📝 Prompts" if is_en else "📝 提示词库"
    nav_collections = "📺 Video Picks" if is_en else "📺 视频合集"
    nav_guides = "Source Guides" if is_en else "源码拆解专栏"
    switch_label = "🌐 中文" if is_en else "🌐 EN"
    switch_hreflang = "zh-CN" if is_en else "en"
    footer_note = (
        "© AI Game Atlas · Open-source index & technical breakdowns for AI game creators"
        if is_en
        else "© AI Game Atlas · 面向 AI 游戏开发爱好者的开源索引与技术拆解学习站"
    )
    f_home = "Home" if is_en else "首页"
    f_guides = "Source Guides" if is_en else "源码拆解专栏"
    f_about = "About" if is_en else "关于我们"
    f_privacy = "Privacy Policy" if is_en else "隐私政策"
    f_disclaimer = "Disclaimer" if is_en else "免责声明"

    return f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="google-adsense-account" content="{ADSENSE_CLIENT}">
  <link rel="canonical" href="{html.escape(canonical)}">
  <link rel="alternate" hreflang="zh-CN" href="{html.escape(alt_zh_url)}">
  <link rel="alternate" hreflang="en" href="{html.escape(alt_en_url)}">
  <link rel="alternate" hreflang="x-default" href="{html.escape(alt_zh_url)}">
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>
  <link rel="stylesheet" href="{css_href_v}">
  <style>
    .doc-article {{ max-width: 880px; margin: 34px auto 64px; background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 34px 36px; }}
    .doc-article h1 {{ margin: 0 0 14px; font-size: clamp(24px, 3vw, 32px); line-height: 1.3; }}
    .doc-article h2 {{ margin: 28px 0 10px; font-size: 20px; color: var(--accent); }}
    .doc-article p, .doc-article li {{ color: #d5dfef; font-size: 15.5px; line-height: 1.8; }}
    .doc-article ul {{ padding-left: 20px; }}
    .doc-lead {{ font-size: 16.5px; color: #eef3fb; padding: 16px 18px; border-left: 3px solid var(--mint); background: rgba(46,230,166,0.06); border-radius: 0 10px 10px 0; margin: 16px 0 24px; }}
    .doc-meta {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; font-size: 13px; color: var(--muted); }}
    .doc-media {{ margin: 20px 0; border-radius: 14px; overflow: hidden; border: 1px solid var(--border-hi); background: #0d111a; }}
    .doc-media video, .doc-media img {{ width: 100%; max-height: 460px; object-fit: cover; display: block; }}
    .doc-actions {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 20px 0 24px; }}
    .guide-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; margin-top: 22px; }}
    .guide-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 18px 20px; display: flex; flex-direction: column; gap: 10px; transition: 0.15s; }}
    .guide-card:hover {{ border-color: var(--accent); transform: translateY(-2px); }}
    .guide-card h3 {{ margin: 0; font-size: 17px; line-height: 1.4; }}
    .guide-card p {{ margin: 0; font-size: 13.5px; color: var(--muted); }}
    .bread {{ font-size: 13px; color: var(--muted); margin-bottom: 14px; }}
    .bread a {{ color: var(--accent); }}
    @media (max-width: 680px) {{ .doc-article {{ padding: 22px 18px; }} }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="wrap topbar-inner">
      <a class="brand" href="{home_href}">
        <span class="brand-dot"></span>
        <span>AI Game Atlas</span>
        <span class="brand-sub">{html.escape(brand_sub)}</span>
      </a>
      <nav class="nav-links">
        <a class="nav-btn" href="{home_href}">{html.escape(nav_all)}</a>
        <a class="nav-btn nav-prompt" href="{home_href}#prompts">{html.escape(nav_prompts)}</a>
        <a class="nav-btn" href="{col_href}">{html.escape(nav_collections)}</a>
        <a class="nav-btn" href="{guides_href}">{html.escape(nav_guides)}</a>
        <a class="nav-btn" href="{html.escape(repo_url)}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
        {f'<div class="lang-group" aria-label="Language"><a class="lang-opt lang-switch" href="{switch_href}" hreflang="zh-CN">中文</a><span class="lang-opt active" aria-current="page">EN</span></div>' if is_en else f'<div class="lang-group" aria-label="语言"><span class="lang-opt active" aria-current="page">中文</span><a class="lang-opt lang-switch" href="{switch_href}" hreflang="en">EN</a></div>'}
      </nav>
    </div>
  </header>
  <main class="wrap">
    {body_html}
  </main>
  <footer>
    <div class="wrap footer-inner">
      <div>{html.escape(footer_note)}</div>
      <div style="display:flex;gap:14px;flex-wrap:wrap;">
        <a href="{home_href}">{html.escape(f_home)}</a>
        <a href="{col_href}">{html.escape(nav_collections)}</a>
        <a href="{guides_href}">{html.escape(f_guides)}</a>
        <a href="{about_href}">{html.escape(f_about)}</a>
        <a href="{privacy_href}">{html.escape(f_privacy)}</a>
        <a href="{disclaimer_href}">{html.escape(f_disclaimer)}</a>
      </div>
    </div>
  </footer>
</body>
</html>
"""


def load_deep_guides(deep_guides_path: Path | None = None) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Merge built-in flagship deep-dive articles with dynamic data/deep_guides.json entries."""
    zh_map: dict[str, dict[str, Any]] = {k: dict(v) for k, v in FLAGSHIP_ARTICLES.items()}
    en_map: dict[str, dict[str, Any]] = {k: dict(v) for k, v in FLAGSHIP_ARTICLES_EN.items()}
    if deep_guides_path and deep_guides_path.exists():
        raw = load_json(deep_guides_path, {})
        if isinstance(raw, dict):
            for gid, item in raw.items():
                if not isinstance(item, dict):
                    continue
                reviewed = list(item.get("source_files_reviewed") or [])
                created_at = str(item.get("created_at") or "")
                if isinstance(item.get("zh"), dict) and item["zh"].get("headline"):
                    z = dict(item["zh"])
                    z["source_files_reviewed"] = reviewed
                    z["created_at"] = created_at
                    zh_map[str(gid)] = z
                if isinstance(item.get("en"), dict) and item["en"].get("headline"):
                    e = dict(item["en"])
                    e["source_files_reviewed"] = reviewed
                    e["created_at"] = created_at
                    en_map[str(gid)] = e
    return zh_map, en_map


def _render_guide_article(
    g: dict[str, Any],
    updated_date: str,
    repo_url: str,
    lang: str = "zh-CN",
    deep_zh: dict[str, dict[str, Any]] | None = None,
    deep_en: dict[str, dict[str, Any]] | None = None,
) -> str:
    is_en = lang.lower().startswith("en")
    gid = str(g.get("id") or "")
    orig_title = str(g.get("title") or g.get("title_zh") or gid)
    if is_en and has_cjk(orig_title):
        orig_title = gid.replace("-", " ").title()
    title_display = orig_title if is_en else str(g.get("title_zh") or g.get("title") or gid)

    zh_store = deep_zh if deep_zh is not None else FLAGSHIP_ARTICLES
    en_store = deep_en if deep_en is not None else FLAGSHIP_ARTICLES_EN
    flagship = (en_store if is_en else zh_store).get(gid)
    raw_models = list(g.get("models") or ["AI 辅助编程"])
    raw_techs = list(g.get("tech_stack") or ["HTML5 / JS"])
    models = ", ".join(dict.fromkeys(translate_tag_en(m) for m in raw_models)) if is_en else ", ".join(raw_models)
    techs = list(dict.fromkeys(translate_tag_en(t) for t in raw_techs)) if is_en else raw_techs
    genre = translate_genre_en(g.get("genre")) if is_en else str(g.get("genre") or "其他")
    raw_author = str(g.get("author") or "").strip()
    author = (raw_author if raw_author and not has_cjk(raw_author) else "Community Creator") if is_en else (raw_author or "社区作者")

    play_url = str(g.get("play_url") or "")
    code_url = str(g.get("repo_url") or "")
    post_url = str(g.get("post_url") or "")

    media_prefix = "../../" if is_en else "../"
    media_html = ""
    if g.get("preview_video"):
        poster_attr = (
            f' poster="{media_prefix}{html.escape(str(g.get("preview_poster") or ""))}"'
            if g.get("preview_poster")
            else ""
        )
        media_html = f'<div class="doc-media"><video src="{media_prefix}{html.escape(str(g["preview_video"]))}"{poster_attr} autoplay loop muted playsinline controls></video></div>'
    elif g.get("preview_poster"):
        media_html = f'<div class="doc-media"><img src="{media_prefix}{html.escape(str(g["preview_poster"]))}" alt="{html.escape(title_display)}"></div>'

    actions = []
    if play_url:
        lbl = "▶ Play Live in Browser" if is_en else "▶ 直接在线试玩"
        actions.append(f'<a class="btn btn-primary" href="{html.escape(play_url)}" target="_blank" rel="noopener noreferrer">{lbl}</a>')
    if code_url:
        lbl = "&lt;/&gt; View GitHub Source" if is_en else "&lt;/&gt; 查看 GitHub 开源源码"
        actions.append(f'<a class="btn btn-os" href="{html.escape(code_url)}" target="_blank" rel="noopener noreferrer">{lbl}</a>')
    if post_url and post_url != play_url:
        lbl = "Original Creator Post ↗" if is_en else "查看原作者发布页 ↗"
        actions.append(f'<a class="btn" href="{html.escape(post_url)}" target="_blank" rel="noopener noreferrer">{lbl}</a>')

    if flagship:
        h1 = flagship["headline"]
        lead = flagship["lead"]
        sec_blocks = [f"<h2>{html.escape(sh)}</h2><p>{html.escape(sp)}</p>" for sh, sp in flagship["sections"]]
        take_lis = "".join(f"<li>{html.escape(t)}</li>" for t in flagship["takeaways"])
        take_heading = "Key Takeaways for AI Game Builders" if is_en else "可复用的开发启发"
        sections_html = "".join(sec_blocks) + f"<h2>{take_heading}</h2><ul>{take_lis}</ul>"
    elif is_en:
        summary_en, how_en = derive_english_fields(g)
        h1 = f"{orig_title}: Open-Source AI Game Breakdown & Tech Stack"
        lead = summary_en
        tech_desc = ", ".join(techs)
        sections_html = (
            f"<h2>1. Overview &amp; Core Gameplay</h2>"
            f"<p><strong>{html.escape(orig_title)}</strong> is an open-source <strong>{html.escape(genre)}</strong> web game by <strong>{html.escape(author)}</strong>, built with <strong>{html.escape(models)}</strong> for instant browser play. {html.escape(summary_en)}</p>"
            f"<h2>2. Tech Stack &amp; Implementation Notes</h2>"
            f"<p>Core stack: <strong>{html.escape(tech_desc)}</strong>. {html.escape(how_en)}</p>"
            f"<h2>3. How to Study This Open-Source Repo</h2>"
            f"<ul>"
            f"<li>Launch the playable build above first to observe camera feel, input latency, and rendering framerate before opening the code.</li>"
            f"<li>Clone the GitHub repository and trace the entry HTML and main game loop to see how state updates, input handling, and rendering are decoupled.</li>"
            f"<li>When prototyping a similar game with AI, lock down a minimal playable loop and single scene first before layering post-processing shaders and audio.</li>"
            f"</ul>"
        )
    else:
        h1 = f"{title_display}：开源 AI 游戏实现思路与技术栈拆解"
        summary = str(g.get("summary_zh") or f"由 {author} 打造的浏览器可玩 AI 代码游戏。")
        how = str(g.get("how_it_was_made") or "该项目完全基于 Web 前端技术栈运行，推荐直接克隆其 GitHub 仓库学习主循环与渲染实现。")
        lead = summary
        tech_desc = "、".join(techs)
        sections_html = (
            f"<h2>一、项目定位与核心玩法</h2>"
            f"<p><strong>{html.escape(orig_title)}</strong> 属于 <strong>{html.escape(genre)}</strong> 品类，由 <strong>{html.escape(author)}</strong> 借助 <strong>{html.escape(models)}</strong> 开发并在浏览器端直接运行。{html.escape(summary)}</p>"
            f"<h2>二、技术栈与实现方法拆解</h2>"
            f"<p>核心技术栈采用 <strong>{html.escape(tech_desc)}</strong>。{html.escape(how)}</p>"
            f"<h2>三、开源学习建议</h2>"
            f"<ul>"
            f"<li>先点击上方试玩链接体验核心交互手感、镜头反馈与帧率表现，再带着问题去读源码。</li>"
            f"<li>克隆仓库后优先阅读入口 HTML 与主循环文件，重点观察状态更新、输入响应与渲染解耦方式。</li>"
            f"<li>如需用 AI 复刻同类原型，建议先让 AI 搭建最小可运行主循环与单个核心场景，再迭代视觉特效与音效。</li>"
            f"</ul>"
        )

    tag_badges = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in techs)
    if is_en:
        bread = f'<div class="bread"><a href="../index.html">Home</a> / <a href="./index.html">Source Guides</a> / {html.escape(title_display)}</div>'
        meta = (
            f'<span>Creator: {html.escape(author)}</span><span>·</span>'
            f'<span>Genre: {html.escape(genre)}</span><span>·</span>'
            f'<span>Model: {html.escape(models)}</span><span>·</span>'
            f'<span>Updated: {html.escape(updated_date)}</span>'
        )
    else:
        bread = f'<div class="bread"><a href="../index.html">首页</a> / <a href="./index.html">开源源码拆解专栏</a> / {html.escape(title_display)}</div>'
        meta = (
            f'<span>作者：{html.escape(author)}</span><span>·</span>'
            f'<span>品类：{html.escape(genre)}</span><span>·</span>'
            f'<span>模型：{html.escape(models)}</span><span>·</span>'
            f'<span>更新：{html.escape(updated_date)}</span>'
        )

    reviewed_html = ""
    if flagship and flagship.get("source_files_reviewed"):
        files_chips = "".join(f'<span class="tag">{html.escape(str(fp))}</span>' for fp in flagship["source_files_reviewed"])
        lbl = "Source files reviewed:" if is_en else "精读源码文件："
        reviewed_html = f'<div class="tags" style="margin:0 0 16px;align-items:center;"><span style="font-size:12.5px;color:var(--muted);">{lbl}</span>{files_chips}</div>'

    prompt_html = ""
    raw_prompt = str(g.get("prompt_excerpt") or "").strip()
    if raw_prompt and (not is_en or not has_cjk(raw_prompt)):
        p_head = "Original Author Prompt" if is_en else "原作者原始提示词"
        prompt_html = (
            f'<h2>{p_head}</h2>'
            f'<pre class="prompt-pre">{html.escape(raw_prompt)}</pre>'
        )

    body = f"""
    <article class="doc-article">
      {bread}
      <h1>{html.escape(h1)}</h1>
      <div class="doc-meta">{meta}</div>
      <div class="tags" style="margin-bottom:14px;">{tag_badges}</div>
      <div class="doc-lead">{html.escape(lead)}</div>
      {reviewed_html}
      {media_html}
      <div class="doc-actions">{''.join(actions)}</div>
      {prompt_html}
      {sections_html}
    </article>"""

    zh_path = f"/guides/{gid}.html"
    en_path = f"/en/guides/{gid}.html"
    return _page_shell(
        title=f"{h1} - AI Game Atlas",
        description=lead[:155],
        body_html=body,
        css_href="../../styles.css" if is_en else "../styles.css",
        home_href="../index.html",
        guides_href="./index.html",
        about_href="../about.html",
        privacy_href="../privacy.html",
        disclaimer_href="../disclaimer.html",
        canonical_path=en_path if is_en else zh_path,
        alt_zh_path=zh_path,
        alt_en_path=en_path,
        switch_href=f"../../guides/{gid}.html" if is_en else f"../en/guides/{gid}.html",
        lang="en" if is_en else "zh-CN",
        repo_url=repo_url,
    )


def load_collections(collections_path: Path | None = None) -> list[dict[str, Any]]:
    """Load curated YouTube episode collections from data/collections.json."""
    if not collections_path or not collections_path.exists():
        return []
    raw = load_json(collections_path, [])
    if not isinstance(raw, list):
        return []
    return [c for c in raw if isinstance(c, dict) and str(c.get("slug") or "").strip()]


def _extract_youtube_embed_id(url: str) -> str:
    raw = str(url or "").strip()
    if not raw:
        return ""
    for pat in (r"[?&]v=([A-Za-z0-9_-]{11})", r"youtu\.be/([A-Za-z0-9_-]{11})", r"/embed/([A-Za-z0-9_-]{11})"):
        import re as _re

        m = _re.search(pat, raw)
        if m:
            return m.group(1)
    return ""


def _render_collection_page(
    col: dict[str, Any],
    games_by_id: dict[str, dict[str, Any]],
    all_games: list[dict[str, Any]],
    updated_date: str,
    repo_url: str,
    lang: str = "zh-CN",
) -> str:
    is_en = lang.lower().startswith("en")
    slug = str(col["slug"]).strip()
    title = str((col.get("title_en") if is_en else col.get("title_zh")) or col.get("title_en") or col.get("title_zh") or slug)
    lead = str((col.get("lead_en") if is_en else col.get("lead_zh")) or col.get("lead_en") or col.get("lead_zh") or "")
    pub_date = str(col.get("published_at") or updated_date)[:10]
    media_prefix = "../../" if is_en else "../"

    cards_html: list[str] = []
    included_ids: set[str] = set()
    open_source_cnt = 0

    for idx, entry in enumerate(col.get("items") or [], start=1):
        if not isinstance(entry, dict):
            continue
        num = int(entry.get("num") or idx)
        ts = str(entry.get("timestamp") or "").strip()
        gid = str(entry.get("game_id") or "").strip()
        base_g = games_by_id.get(gid) if gid else None
        if gid and not base_g and not entry.get("play_url"):
            # Gracefully skip removed/offline game references with no inline fallback
            continue

        merged = dict(base_g) if base_g else {}
        for k in ("title", "title_zh", "author", "play_url", "repo_url", "post_url", "models", "tech_stack", "genre", "kind", "preview_video", "preview_poster", "is_open_source"):
            if entry.get(k) not in (None, ""):
                merged[k] = entry[k]

        if gid:
            included_ids.add(gid)
        if merged.get("is_open_source"):
            open_source_cnt += 1

        raw_en_title = str(merged.get("title") or gid or f"Pick #{num}")
        if is_en and has_cjk(raw_en_title):
            raw_en_title = (gid or f"pick-{num}").replace("-", " ").title()
        item_title = raw_en_title if is_en else str(merged.get("title_zh") or merged.get("title") or gid or f"作品 #{num}")
        kind = str(merged.get("kind") or "game")
        raw_models = list(merged.get("models") or ["AI 辅助编程"])
        models_disp = [translate_tag_en(m) for m in raw_models[:2]] if is_en else raw_models[:2]
        raw_author = str(merged.get("author") or "").strip()
        author_disp = (raw_author if raw_author and not has_cjk(raw_author) else "Indie Creator") if is_en else (raw_author or "独立开发者")

        highlight = str((entry.get("highlight_en") if is_en else entry.get("highlight_zh")) or "").strip()
        if not highlight or (is_en and has_cjk(highlight)):
            if is_en:
                s_en, _ = derive_english_fields(merged)
                highlight = s_en
            else:
                highlight = str(merged.get("summary_zh") or "")

        media_el = ""
        if merged.get("preview_video"):
            poster_attr = (
                f' poster="{media_prefix}{html.escape(str(merged.get("preview_poster") or ""))}"'
                if merged.get("preview_poster")
                else ""
            )
            media_el = f'<video src="{media_prefix}{html.escape(str(merged["preview_video"]))}"{poster_attr} autoplay loop muted playsinline preload="metadata"></video>'
        elif merged.get("preview_poster"):
            media_el = f'<img src="{media_prefix}{html.escape(str(merged["preview_poster"]))}" alt="{html.escape(item_title)}" loading="lazy">'
        else:
            media_el = f'<img src="{media_prefix}assets/no-preview.svg" alt="{html.escape(item_title)}" loading="lazy">'

        num_badge = f"#{num:02d}" + (f" · {ts}" if ts else "")
        badges = [f'<span class="badge" style="background:rgba(10,13,20,0.88);color:var(--accent);border:1px solid rgba(76,194,255,0.45);">{html.escape(num_badge)}</span>']
        if merged.get("is_open_source"):
            badges.append(f'<span class="badge badge-os">{"Open Source" if is_en else "开源源码"}</span>')

        tags_html = "".join(f'<span class="tag model">{html.escape(m)}</span>' for m in models_disp if m)
        play_url = str(merged.get("play_url") or "")
        repo_u = str(merged.get("repo_url") or "")
        post_u = str(merged.get("post_url") or "")

        acts = []
        if play_url:
            if kind == "demo":
                p_lbl = "↗ Watch Demo" if is_en else "↗ 查看作品"
            else:
                p_lbl = "▶ Play Now" if is_en else "▶ 立即试玩"
            acts.append(f'<a class="btn btn-primary" href="{html.escape(play_url)}" target="_blank" rel="noopener noreferrer">{p_lbl}</a>')
        if repo_u:
            acts.append(f'<a class="btn btn-os" href="{html.escape(repo_u)}" target="_blank" rel="noopener noreferrer">&lt;/&gt; {"Source" if is_en else "源码"}</a>')
        if post_u and post_u != play_url:
            acts.append(f'<a class="btn" href="{html.escape(post_u)}" target="_blank" rel="noopener noreferrer">{"Post ↗" if is_en else "原帖 ↗"}</a>')

        cards_html.append(
            f'<article class="card">'
            f'<div class="thumb-wrap">{media_el}<div class="badges-overlay">{"".join(badges)}</div></div>'
            f'<div class="card-body">'
            f'<h3 class="card-title">{html.escape(item_title)}</h3>'
            f'<div class="tags">{tags_html}</div>'
            f'<p class="summary">{html.escape(highlight)}</p>'
            f'<div class="card-meta"><span>{html.escape(author_disp)}</span><span>{html.escape(num_badge)}</span></div>'
            f'<div class="card-actions">{"".join(acts)}</div>'
            f'</div></article>'
        )

    yt_id = _extract_youtube_embed_id(str(col.get("youtube_url") or ""))
    embed_html = ""
    if yt_id:
        embed_html = (
            f'<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden;border-radius:14px;'
            f'border:1px solid var(--border-hi);margin:18px 0 28px;background:#000;">'
            f'<iframe src="https://www.youtube.com/embed/{html.escape(yt_id)}" title="{html.escape(title)}" '
            f'style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;" allowfullscreen loading="lazy"></iframe></div>'
        )

    # Bottom discovery grid: 6 high-engagement playable games not in this episode
    more_games = [
        g for g in all_games
        if str(g.get("id") or "") not in included_ids and str(g.get("kind") or "game") == "game" and g.get("play_url")
    ][:6]
    more_cards: list[str] = []
    for mg in more_games:
        mg_title = str(mg.get("title") or mg.get("id")) if is_en else str(mg.get("title_zh") or mg.get("title") or mg.get("id"))
        if is_en and has_cjk(mg_title):
            mg_title = str(mg.get("id") or "game").replace("-", " ").title()
        mg_sum = (derive_english_fields(mg)[0] if is_en else str(mg.get("summary_zh") or ""))[:100]
        more_cards.append(
            f'<a class="guide-card" href="{html.escape(str(mg["play_url"]))}" target="_blank" rel="noopener noreferrer">'
            f'<span class="tag" style="align-self:flex-start;">{html.escape(translate_genre_en(mg.get("genre")) if is_en else str(mg.get("genre") or "游戏"))}</span>'
            f'<h3>{html.escape(mg_title)}</h3>'
            f'<p>{html.escape(mg_sum)}</p>'
            f'<div style="font-size:12px;color:var(--accent);margin-top:auto;">{"▶ Play in Browser →" if is_en else "▶ 直接在线试玩 →"}</div></a>'
        )

    more_section = ""
    if more_cards:
        more_h2 = "More Playable AI Games You'll Love" if is_en else "更多热门可玩 AI 游戏推荐"
        browse_all = f"Browse All {len(all_games)}+ Games →" if is_en else f"探索全部 {len(all_games)}+ 款游戏 →"
        more_section = (
            f'<section style="margin:44px 0 56px;">'
            f'<div class="cat-section-head"><h2 class="cat-section-title">{more_h2}</h2>'
            f'<a class="cat-more-btn" href="../index.html">{browse_all}</a></div>'
            f'<div class="guide-grid">{"".join(more_cards)}</div></section>'
        )

    bread = (
        f'<div class="bread"><a href="../index.html">Home</a> / <a href="./index.html">Video Picks</a> / {html.escape(slug.upper())}</div>'
        if is_en
        else f'<div class="bread"><a href="../index.html">首页</a> / <a href="./index.html">视频合集</a> / {html.escape(slug.upper())}</div>'
    )
    stat_items = f"{len(cards_html)} Featured Picks" if is_en else f"本期共收录 {len(cards_html)} 款"
    stat_os = f"{open_source_cnt} Open Source" if is_en else f"含 {open_source_cnt} 款开源"
    body = f"""
    <section class="hero" style="padding-bottom:14px;">
      {bread}
      <h1>{html.escape(title)}</h1>
      <p>{html.escape(lead)}</p>
      <div class="stats-grid">
        <div class="stat-pill"><span class="stat-val accent">{len(cards_html)}</span><span class="stat-lbl">{html.escape(stat_items)}</span></div>
        <div class="stat-pill"><span class="stat-val mint">{open_source_cnt}</span><span class="stat-lbl">{html.escape(stat_os)}</span></div>
        <div class="stat-pill"><span class="stat-val">{html.escape(pub_date)}</span><span class="stat-lbl">{"Published" if is_en else "发布日期"}</span></div>
      </div>
    </section>
    {embed_html}
    <div class="grid flat">{"".join(cards_html)}</div>
    {more_section}"""

    zh_path = f"/collections/{slug}.html"
    en_path = f"/en/collections/{slug}.html"
    return _page_shell(
        title=f"{title} - AI Game Atlas",
        description=(lead or title)[:155],
        body_html=body,
        css_href="../../styles.css" if is_en else "../styles.css",
        home_href="../index.html",
        guides_href="../guides/index.html",
        collections_href="./index.html",
        about_href="../about.html",
        privacy_href="../privacy.html",
        disclaimer_href="../disclaimer.html",
        canonical_path=en_path if is_en else zh_path,
        alt_zh_path=zh_path,
        alt_en_path=en_path,
        switch_href=f"../../collections/{slug}.html" if is_en else f"../en/collections/{slug}.html",
        lang="en" if is_en else "zh-CN",
        repo_url=repo_url,
    )


def build_seo_and_compliance_pages(
    active_games: list[dict[str, Any]],
    docs_dir: Path,
    updated_date: str,
    repo_slug: str = "ggyiyi888-ship-it/ai-game-atlas",
    custom_domain: str = CUSTOM_DOMAIN,
    deep_guides_path: Path | None = None,
    collections_path: Path | None = None,
    css_ver: str = "",
) -> dict[str, Any]:
    """Build CNAME, ads.txt, bilingual compliance pages, bilingual guides, robots.txt & hreflang sitemap.xml."""
    global _ACTIVE_CSS_VER
    _ACTIVE_CSS_VER = css_ver
    repo_url = f"https://github.com/{repo_slug}" if repo_slug else "https://github.com/ggyiyi888-ship-it/ai-game-atlas"
    issues_url = f"{repo_url}/issues"
    en_dir = docs_dir / "en"
    en_dir.mkdir(parents=True, exist_ok=True)

    # 1. CNAME + GSC verification + ads.txt
    if custom_domain:
        (docs_dir / "CNAME").write_text(f"{custom_domain}\n", encoding="utf-8")
    if GSC_VERIFY_FILE:
        (docs_dir / GSC_VERIFY_FILE).write_text(f"google-site-verification: {GSC_VERIFY_FILE}", encoding="utf-8")
    if ADSENSE_PUB_ID:
        (docs_dir / "ads.txt").write_text(f"google.com, {ADSENSE_PUB_ID}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")

    # 2. Compliance pages (zh-CN)
    about_zh = f"""
    <article class="doc-article">
      <div class="bread"><a href="./index.html">首页</a> / 关于我们</div>
      <h1>关于 AI Game Atlas</h1>
      <div class="doc-lead">AI Game Atlas（{html.escape(custom_domain)}）是一个面向独立游戏开发者、前端工程师与 AI 编程爱好者的开放索引与技术学习站。</div>
      <h2>我们为什么要做这个站？</h2>
      <p>随着大语言模型在代码生成、WebGL / WebGPU 着色器编写和程序化内容生成上的突破，每天都有大量开发者在浏览器中做出令人惊叹的零安装小游戏与 3D 引擎实验。但这些优秀作品散落在 X、GitHub、Hacker News 与 itch.io 等各个角落，很快就会被信息流淹没。</p>
      <p>我们搭建了自动化收录与人工复核结合的策展流程：不仅确保每款入选作品都能直接试玩、附带清晰的实机动态预览，更重点沉淀 <strong>GitHub 开源源码</strong>、<strong>渲染管线拆解</strong> 与 <strong>可复用的 AI 协作方法论</strong>。</p>
      <h2>收录标准与透明机制</h2>
      <ul>
        <li><strong>真实可玩与画质核验</strong>：每一款上线展示的作品均经过可访问性检测与视频画面抽检，剔除失效链接、报错页与纯广告内容。</li>
        <li><strong>尊重原创与完整署名</strong>：全站严格保留原作者账号、原始发布页链接与开源协议出处。</li>
        <li><strong>社区共建</strong>：欢迎任何开发者通过 <a href="{html.escape(issues_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">GitHub Issues</a> 投稿优秀 AI 游戏，或提出修改/移除需求。</li>
      </ul>
    </article>"""
    (docs_dir / "about.html").write_text(
        _page_shell(
            "关于我们 - AI Game Atlas",
            "了解 AI Game Atlas 的收录原则、开源游戏学习定位与社区联系方式。",
            about_zh,
            canonical_path="/about.html",
            alt_zh_path="/about.html",
            alt_en_path="/en/about.html",
            switch_href="./en/about.html",
            lang="zh-CN",
            repo_url=repo_url,
            css_ver=css_ver,
        ),
        encoding="utf-8",
    )

    privacy_zh = f"""
    <article class="doc-article">
      <div class="bread"><a href="./index.html">首页</a> / 隐私政策</div>
      <h1>隐私政策（Privacy Policy）</h1>
      <div class="doc-meta"><span>生效与最近更新日期：{html.escape(updated_date)}</span></div>
      <p>欢迎访问 AI Game Atlas（<code>{html.escape(custom_domain)}</code>）。我们高度重视您的隐私安全，本政策说明您访问本站时可能涉及的信息处理方式。</p>
      <h2>1. 信息收集与本地静态架构</h2>
      <p>本站采用纯静态网页架构，不设用户注册系统，也不主动收集您的姓名、手机号、邮箱或支付信息。您的搜索与筛选操作完全在浏览器本地完成。</p>
      <h2>2. Cookie 与第三方广告服务（Google AdSense）</h2>
      <p>本站可能接入 Google AdSense 或其他第三方广告与访问统计服务以维持网站运营：</p>
      <ul>
        <li>包括 Google 在内的第三方供应商会使用 Cookie，根据您此前访问本站或其他网站的记录向您展示相关广告。</li>
        <li>Google 使用广告 Cookie 使其和合作伙伴能够基于用户访问本站及互联网上其他站点的情况展示广告。</li>
        <li>您可以随时访问 <a href="https://adssettings.google.com" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">Google 广告设置（Ads Settings）</a> 选择停用个性化广告，也可通过浏览器设置清除或禁用 Cookie。</li>
      </ul>
      <h2>3. 第三方外部链接</h2>
      <p>本站收录的试玩地址、GitHub 源码仓库与原帖均指向第三方网站。点击离开本站后，目标站点的隐私与 Cookie 规则由其各自运营方负责，与本站无关。</p>
      <h2>4. 联系方式</h2>
      <p>如对本隐私政策有任何疑问，请通过 <a href="{html.escape(issues_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">GitHub Issues</a> 与站点维护者联系。</p>
    </article>"""
    (docs_dir / "privacy.html").write_text(
        _page_shell(
            "隐私政策 - AI Game Atlas",
            "AI Game Atlas 隐私政策，涵盖静态站点说明、Cookie 与 Google AdSense 广告政策。",
            privacy_zh,
            canonical_path="/privacy.html",
            alt_zh_path="/privacy.html",
            alt_en_path="/en/privacy.html",
            switch_href="./en/privacy.html",
            lang="zh-CN",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    disclaimer_zh = f"""
    <article class="doc-article">
      <div class="bread"><a href="./index.html">首页</a> / 免责声明与版权政策</div>
      <h1>免责声明与版权移除政策</h1>
      <div class="doc-meta"><span>最近更新：{html.escape(updated_date)}</span></div>
      <h2>1. 知识产权归属</h2>
      <p>AI Game Atlas 仅作为面向学习交流的开源与可玩游戏索引站点。本站展示的所有游戏本体、源代码、美术素材与原始视频的知识产权均完全归属于各自原作者及对应开源许可协议。</p>
      <h2>2. 预览片段与不托管声明</h2>
      <p>本站不托管第三方游戏可执行代码本体，仅在卡片页提供短时预览片段与原创中文技术要点摘要，并在显著位置提供直达原作者主页、试玩页与 GitHub 仓库的链接。</p>
      <h2>3. 版权投诉与快速移除通道</h2>
      <p>如果您是某款收录作品的创作者或权利人，希望更正署名、补充开源链接或要求从本站撤下对应条目及预览片段，请直接提交 <a href="{html.escape(issues_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">GitHub Issue</a> 说明项目链接，我们会在核实后第一时间处理并同步下线。</p>
    </article>"""
    (docs_dir / "disclaimer.html").write_text(
        _page_shell(
            "免责声明与版权政策 - AI Game Atlas",
            "AI Game Atlas 版权声明、开源署名原则与原作者移除通道。",
            disclaimer_zh,
            canonical_path="/disclaimer.html",
            alt_zh_path="/disclaimer.html",
            alt_en_path="/en/disclaimer.html",
            switch_href="./en/disclaimer.html",
            lang="zh-CN",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    # 2b. Compliance pages (en)
    about_en = f"""
    <article class="doc-article">
      <div class="bread"><a href="./index.html">Home</a> / About</div>
      <h1>About AI Game Atlas</h1>
      <div class="doc-lead">AI Game Atlas ({html.escape(custom_domain)}) is an open showcase and technical study hub for indie game makers, graphics programmers, and AI-assisted builders.</div>
      <h2>Why We Built This Index</h2>
      <p>Advances in coding models, WebGL/WebGPU shader generation, and procedural synthesis have sparked a wave of playable zero-install browser games and 3D engine demos. Yet these projects scatter across X, GitHub, Hacker News, and itch.io and vanish quickly from social feeds.</p>
      <p>We combine automated daily discovery with quality verification: every listed game is checked for live browser playability and crisp preview video, with a special focus on <strong>open-source GitHub repositories</strong>, <strong>rendering architecture breakdowns</strong>, and <strong>reusable AI workflows</strong>.</p>
      <h2>Curation Principles</h2>
      <ul>
        <li><strong>Verified Playability &amp; Real Previews</strong>: Every listed title passes liveness verification and video quality inspection to exclude dead links, bot walls, and pure ads.</li>
        <li><strong>Full Creator Attribution</strong>: Original creator handles, source posts, playable demos, and open-source licenses are always credited prominently.</li>
        <li><strong>Community Contributions</strong>: Submit new AI-coded games or request attribution updates/removals anytime via <a href="{html.escape(issues_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">GitHub Issues</a>.</li>
      </ul>
    </article>"""
    (en_dir / "about.html").write_text(
        _page_shell(
            "About - AI Game Atlas",
            "Learn about AI Game Atlas curation standards, open-source browser game breakdowns, and how to submit or update a listing.",
            about_en,
            css_href="../styles.css",
            home_href="./index.html",
            guides_href="./guides/index.html",
            about_href="./about.html",
            privacy_href="./privacy.html",
            disclaimer_href="./disclaimer.html",
            canonical_path="/en/about.html",
            alt_zh_path="/about.html",
            alt_en_path="/en/about.html",
            switch_href="../about.html",
            lang="en",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    privacy_en = f"""
    <article class="doc-article">
      <div class="bread"><a href="./index.html">Home</a> / Privacy Policy</div>
      <h1>Privacy Policy</h1>
      <div class="doc-meta"><span>Effective &amp; Last Updated: {html.escape(updated_date)}</span></div>
      <p>Welcome to AI Game Atlas (<code>{html.escape(custom_domain)}</code>). We respect your privacy and keep this site lean and transparent.</p>
      <h2>1. Static Architecture &amp; Personal Data</h2>
      <p>AI Game Atlas is a static website with no user accounts or sign-in forms. We do not collect your name, phone number, email address, or payment information. Search and filtering happen entirely in your browser.</p>
      <h2>2. Cookies &amp; Third-Party Advertising (Google AdSense)</h2>
      <p>We may use Google AdSense and related analytics services to support ongoing hosting and curation:</p>
      <ul>
        <li>Third-party vendors, including Google, use cookies to serve ads based on a user's prior visits to this website or other websites.</li>
        <li>Google's use of advertising cookies enables it and its partners to serve ads to users based on their visits to this site and/or other sites on the Internet.</li>
        <li>You may opt out of personalized advertising at any time via <a href="https://adssettings.google.com" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">Google Ads Settings</a>, or manage cookies directly in your browser.</li>
      </ul>
      <h2>3. External Links</h2>
      <p>Playable game URLs, GitHub repositories, and original creator posts link to external third-party websites governed by their respective privacy policies.</p>
      <h2>4. Contact</h2>
      <p>For privacy inquiries, please open an issue on <a href="{html.escape(issues_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">GitHub Issues</a>.</p>
    </article>"""
    (en_dir / "privacy.html").write_text(
        _page_shell(
            "Privacy Policy - AI Game Atlas",
            "AI Game Atlas Privacy Policy covering our static architecture, cookies, Google AdSense advertising, and external links.",
            privacy_en,
            css_href="../styles.css",
            home_href="./index.html",
            guides_href="./guides/index.html",
            about_href="./about.html",
            privacy_href="./privacy.html",
            disclaimer_href="./disclaimer.html",
            canonical_path="/en/privacy.html",
            alt_zh_path="/privacy.html",
            alt_en_path="/en/privacy.html",
            switch_href="../privacy.html",
            lang="en",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    disclaimer_en = f"""
    <article class="doc-article">
      <div class="bread"><a href="./index.html">Home</a> / Disclaimer &amp; Copyright</div>
      <h1>Disclaimer &amp; Takedown Policy</h1>
      <div class="doc-meta"><span>Last Updated: {html.escape(updated_date)}</span></div>
      <h2>1. Intellectual Property</h2>
      <p>AI Game Atlas is an educational directory and technical breakdown index. All copyrights, trademarks, source code, artwork, and original footage belong strictly to their respective creators and open-source licenses.</p>
      <h2>2. Short Previews &amp; No Game Hosting</h2>
      <p>We do not host third-party game binaries or source bundles. Cards display short silent preview clips alongside original technical summaries and link directly to each creator's playable demo, post, and GitHub repository.</p>
      <h2>3. Fast Attribution Updates &amp; Removal</h2>
      <p>If you are the creator or rights holder of any listed project and wish to update attribution, add a repo link, or remove an entry and its preview clip, please file a <a href="{html.escape(issues_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">GitHub Issue</a> with the project URL and we will honor it promptly.</p>
    </article>"""
    (en_dir / "disclaimer.html").write_text(
        _page_shell(
            "Disclaimer & Copyright - AI Game Atlas",
            "AI Game Atlas copyright attribution principles and fast creator takedown process.",
            disclaimer_en,
            css_href="../styles.css",
            home_href="./index.html",
            guides_href="./guides/index.html",
            about_href="./about.html",
            privacy_href="./privacy.html",
            disclaimer_href="./disclaimer.html",
            canonical_path="/en/disclaimer.html",
            alt_zh_path="/disclaimer.html",
            alt_en_path="/en/disclaimer.html",
            switch_href="../disclaimer.html",
            lang="en",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    # 3. Independent SEO Guide Pages (both zh-CN and en!)
    deep_zh, deep_en = load_deep_guides(deep_guides_path)
    guides_zh_dir = docs_dir / "guides"
    guides_en_dir = en_dir / "guides"
    guides_zh_dir.mkdir(parents=True, exist_ok=True)
    guides_en_dir.mkdir(parents=True, exist_ok=True)

    os_games = [g for g in active_games if g.get("is_open_source") and g.get("repo_url")]
    os_games.sort(
        key=lambda g: (
            1 if g.get("id") in deep_zh else 0,
            str((deep_zh.get(str(g.get("id") or "")) or {}).get("created_at") or ""),
            int(g.get("likes") or 0) + int(g.get("stars") or 0) * 5,
        ),
        reverse=True,
    )

    guide_limit = max(60, len(deep_zh) + 45)
    guide_pairs: list[tuple[str, str]] = []
    hub_cards_zh: list[str] = []
    hub_cards_en: list[str] = []
    for g in os_games[:guide_limit]:
        gid = str(g["id"])
        (guides_zh_dir / f"{gid}.html").write_text(
            _render_guide_article(g, updated_date, repo_url, lang="zh-CN", deep_zh=deep_zh, deep_en=deep_en),
            encoding="utf-8",
        )
        (guides_en_dir / f"{gid}.html").write_text(
            _render_guide_article(g, updated_date, repo_url, lang="en", deep_zh=deep_zh, deep_en=deep_en),
            encoding="utf-8",
        )
        guide_pairs.append((f"/guides/{gid}.html", f"/en/guides/{gid}.html"))

        flag_zh = deep_zh.get(gid)
        card_title_zh = flag_zh["headline"] if flag_zh else f"{g.get('title_zh') or g.get('title')} · 源码拆解"
        card_desc_zh = (flag_zh["lead"] if flag_zh else str(g.get("summary_zh") or ""))[:110]
        badge_zh = (
            '<span class="badge badge-os" style="align-self:flex-start;">深度源码精读</span>'
            if flag_zh
            else '<span class="tag" style="align-self:flex-start;">开源项目解析</span>'
        )
        hub_cards_zh.append(
            f'<a class="guide-card" href="./{html.escape(gid)}.html">'
            f'{badge_zh}<h3>{html.escape(card_title_zh)}</h3><p>{html.escape(card_desc_zh)}</p>'
            f'<div style="font-size:12px;color:var(--accent);margin-top:auto;">阅读拆解详情 →</div></a>'
        )

        flag_en = deep_en.get(gid)
        summary_en, _ = derive_english_fields(g)
        raw_en_title = str(g.get("title") or gid)
        if has_cjk(raw_en_title):
            raw_en_title = gid.replace("-", " ").title()
        card_title_en = flag_en["headline"] if flag_en else f"{raw_en_title} · Source Breakdown"
        card_desc_en = (flag_en["lead"] if flag_en else summary_en)[:140]
        badge_en = (
            '<span class="badge badge-os" style="align-self:flex-start;">Deep-Dive Breakdown</span>'
            if flag_en
            else '<span class="tag" style="align-self:flex-start;">Open-Source Study</span>'
        )
        hub_cards_en.append(
            f'<a class="guide-card" href="./{html.escape(gid)}.html">'
            f'{badge_en}<h3>{html.escape(card_title_en)}</h3><p>{html.escape(card_desc_en)}</p>'
            f'<div style="font-size:12px;color:var(--accent);margin-top:auto;">Read breakdown →</div></a>'
        )

    hub_zh = f"""
    <section class="hero" style="padding-bottom:10px;">
      <div class="bread"><a href="../index.html">首页</a> / 开源源码拆解专栏</div>
      <h1>AI 游戏开源源码拆解专栏</h1>
      <p>挑选最具学习价值的 GitHub 开源浏览器 AI 游戏，逐项拆解它们的渲染管线、着色器巧思、零贴图程序化生成与 AI 工程协作流程。</p>
    </section>
    <div class="guide-grid" style="padding-bottom:56px;">{''.join(hub_cards_zh)}</div>"""
    (guides_zh_dir / "index.html").write_text(
        _page_shell(
            "AI 游戏开源源码拆解专栏 - AI Game Atlas",
            "精选开源浏览器 AI 游戏深度技术拆解与架构分析，涵盖 Three.js、WebGL2 延迟渲染、WebGPU 体积云与纯代码游戏开发。",
            hub_zh,
            css_href="../styles.css",
            home_href="../index.html",
            guides_href="./index.html",
            about_href="../about.html",
            privacy_href="../privacy.html",
            disclaimer_href="../disclaimer.html",
            canonical_path="/guides/index.html",
            alt_zh_path="/guides/index.html",
            alt_en_path="/en/guides/index.html",
            switch_href="../en/guides/index.html",
            lang="zh-CN",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    hub_en = f"""
    <section class="hero" style="padding-bottom:10px;">
      <div class="bread"><a href="../index.html">Home</a> / Open-Source Breakdowns</div>
      <h1>Open-Source AI Game Architecture &amp; Code Guides</h1>
      <p>Curated technical breakdowns of standout open-source browser AI games — covering Three.js shaders, WebGL2 deferred HDR pipelines, WebGPU volumetric clouds, and procedural assets.</p>
    </section>
    <div class="guide-grid" style="padding-bottom:56px;">{''.join(hub_cards_en)}</div>"""
    (guides_en_dir / "index.html").write_text(
        _page_shell(
            "Open-Source AI Game Breakdowns - AI Game Atlas",
            "Deep-dive technical guides for open-source AI browser games covering Three.js, WebGL2 deferred HDR, WebGPU volumetric clouds, and procedural coding.",
            hub_en,
            css_href="../../styles.css",
            home_href="../index.html",
            guides_href="./index.html",
            about_href="../about.html",
            privacy_href="../privacy.html",
            disclaimer_href="../disclaimer.html",
            canonical_path="/en/guides/index.html",
            alt_zh_path="/guides/index.html",
            alt_en_path="/en/guides/index.html",
            switch_href="../../guides/index.html",
            lang="en",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    # 3b. Bilingual YouTube Video Collections Hub & Episode Landing Pages
    collections = load_collections(collections_path)
    cols_zh_dir = docs_dir / "collections"
    cols_en_dir = en_dir / "collections"
    cols_zh_dir.mkdir(parents=True, exist_ok=True)
    cols_en_dir.mkdir(parents=True, exist_ok=True)

    games_by_id = {str(g.get("id") or ""): g for g in active_games if g.get("id")}
    col_pairs: list[tuple[str, str]] = []
    col_cards_zh: list[str] = []
    col_cards_en: list[str] = []

    for col in collections:
        slug = str(col["slug"]).strip()
        (cols_zh_dir / f"{slug}.html").write_text(
            _render_collection_page(col, games_by_id, active_games, updated_date, repo_url, lang="zh-CN"),
            encoding="utf-8",
        )
        (cols_en_dir / f"{slug}.html").write_text(
            _render_collection_page(col, games_by_id, active_games, updated_date, repo_url, lang="en"),
            encoding="utf-8",
        )
        col_pairs.append((f"/collections/{slug}.html", f"/en/collections/{slug}.html"))

        cnt = len(col.get("items") or [])
        t_zh = str(col.get("title_zh") or col.get("title_en") or slug)
        l_zh = str(col.get("lead_zh") or col.get("lead_en") or "")[:120]
        t_en = str(col.get("title_en") or slug)
        l_en = str(col.get("lead_en") or "")[:130]
        col_cards_zh.append(
            f'<a class="guide-card" href="./{html.escape(slug)}.html">'
            f'<span class="badge badge-os" style="align-self:flex-start;">视频同款 · {cnt} 款</span>'
            f'<h3>{html.escape(t_zh)}</h3><p>{html.escape(l_zh)}</p>'
            f'<div style="font-size:12px;color:var(--accent);margin-top:auto;">打开本期全部试玩链接 →</div></a>'
        )
        col_cards_en.append(
            f'<a class="guide-card" href="./{html.escape(slug)}.html">'
            f'<span class="badge badge-os" style="align-self:flex-start;">Video Episode · {cnt} Picks</span>'
            f'<h3>{html.escape(t_en)}</h3><p>{html.escape(l_en)}</p>'
            f'<div style="font-size:12px;color:var(--accent);margin-top:auto;">Play all picks from this video →</div></a>'
        )

    empty_zh = '<div class="empty-state">首期 YouTube 精选视频合集正在制作中，敬请期待！你可以先去<a href="../index.html" style="color:var(--accent);">首页探索全部游戏</a>。</div>'
    empty_en = '<div class="empty-state">Our first YouTube showcase collection is landing soon. Explore <a href="../index.html" style="color:var(--accent);">all playable AI games</a> meanwhile!</div>'
    col_hub_zh = f"""
    <section class="hero" style="padding-bottom:10px;">
      <div class="bread"><a href="../index.html">首页</a> / 视频合集</div>
      <h1>📺 YouTube 节目同款 AI 游戏合集</h1>
      <p>每期视频中展示的所有浏览器可玩游戏、开源源码与创意演示全部按章节编号整理于此，看完视频一键直达开玩。</p>
    </section>
    {'<div class="guide-grid" style="padding-bottom:56px;">' + ''.join(col_cards_zh) + '</div>' if col_cards_zh else empty_zh}"""
    (cols_zh_dir / "index.html").write_text(
        _page_shell(
            "视频合集 · YouTube 同款 AI 游戏直达 - AI Game Atlas",
            "汇总每期 AI Game Atlas YouTube 视频中展示的全部浏览器可玩游戏与开源仓库直达链接。",
            col_hub_zh,
            css_href="../styles.css",
            home_href="../index.html",
            guides_href="../guides/index.html",
            collections_href="./index.html",
            about_href="../about.html",
            privacy_href="../privacy.html",
            disclaimer_href="../disclaimer.html",
            canonical_path="/collections/index.html",
            alt_zh_path="/collections/index.html",
            alt_en_path="/en/collections/index.html",
            switch_href="../en/collections/index.html",
            lang="zh-CN",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    col_hub_en = f"""
    <section class="hero" style="padding-bottom:10px;">
      <div class="bread"><a href="../index.html">Home</a> / Video Picks</div>
      <h1>📺 Playable AI Games Featured in Our Videos</h1>
      <p>Every playable browser game, open-source repo, and AI simulation featured in our YouTube &amp; TikTok showcases — numbered by chapter for instant play.</p>
    </section>
    {'<div class="guide-grid" style="padding-bottom:56px;">' + ''.join(col_cards_en) + '</div>' if col_cards_en else empty_en}"""
    (cols_en_dir / "index.html").write_text(
        _page_shell(
            "Video Picks · Playable AI Game Collections - AI Game Atlas",
            "Play every AI browser game and explore every open-source repository featured in AI Game Atlas YouTube and TikTok episodes.",
            col_hub_en,
            css_href="../../styles.css",
            home_href="../index.html",
            guides_href="../guides/index.html",
            collections_href="./index.html",
            about_href="../about.html",
            privacy_href="../privacy.html",
            disclaimer_href="../disclaimer.html",
            canonical_path="/en/collections/index.html",
            alt_zh_path="/collections/index.html",
            alt_en_path="/en/collections/index.html",
            switch_href="../../collections/index.html",
            lang="en",
            repo_url=repo_url,
        ),
        encoding="utf-8",
    )

    # 4. robots.txt + bilingual hreflang sitemap.xml
    (docs_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    url_pairs: list[tuple[str, str]] = [
        ("/", "/en/"),
        ("/collections/index.html", "/en/collections/index.html"),
        ("/guides/index.html", "/en/guides/index.html"),
        ("/about.html", "/en/about.html"),
        ("/privacy.html", "/en/privacy.html"),
        ("/disclaimer.html", "/en/disclaimer.html"),
        *col_pairs,
        *guide_pairs,
    ]
    url_nodes: list[str] = []
    for zh_p, en_p in url_pairs:
        zh_u = html.escape(BASE_URL + zh_p)
        en_u = html.escape(BASE_URL + en_p)
        alts = (
            f'    <xhtml:link rel="alternate" hreflang="zh-CN" href="{zh_u}"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="en" href="{en_u}"/>\n'
            f'    <xhtml:link rel="alternate" hreflang="x-default" href="{zh_u}"/>'
        )
        for loc in (zh_u, en_u):
            url_nodes.append(
                f"  <url>\n"
                f"    <loc>{loc}</loc>\n"
                f"    <lastmod>{html.escape(updated_date)}</lastmod>\n"
                f"{alts}\n"
                f"  </url>"
            )

    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(url_nodes)
        + "\n</urlset>\n"
    )
    (docs_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    return {
        "guide_count": len(guide_pairs),
        "en_guide_count": len(guide_pairs),
        "deep_guide_count": sum(1 for g in os_games[:guide_limit] if str(g["id"]) in deep_zh),
        "collection_count": len(col_pairs),
        "sitemap_urls": len(url_pairs) * 2,
    }
