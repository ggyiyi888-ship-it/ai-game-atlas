"""Generate AdSense-ready bilingual (zh-CN + en) compliance pages, SEO open-source guides, robots.txt, and sitemap.xml."""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from scripts.common import load_json
from scripts.guide_diagrams import extract_guide_keyframes, render_step_diagram_svg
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
GA4_MEASUREMENT_ID = "G-PVL6QMBLYZ"
_ACTIVE_CSS_VER = ""


def render_ga4_head_snippet(measurement_id: str = GA4_MEASUREMENT_ID) -> str:
    mid = html.escape(str(measurement_id or "").strip())
    if not mid:
        return ""
    return (
        f'  <script async src="https://www.googletagmanager.com/gtag/js?id={mid}"></script>\n'
        f"  <script>\n"
        f"    window.dataLayer = window.dataLayer || [];\n"
        f"    function gtag(){{dataLayer.push(arguments);}}\n"
        f"    gtag('js', new Date());\n"
        f"    gtag('config', '{mid}');\n"
        f"  </script>\n"
    )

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
    og_image: str = "",
    extra_head: str = "",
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

    og_locale = "en_US" if is_en else "zh_CN"
    og_img_tags = (
        f'  <meta property="og:image" content="{html.escape(og_image)}">\n'
        f'  <meta name="twitter:image" content="{html.escape(og_image)}">\n'
        if og_image
        else ""
    )

    return f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta name="google-adsense-account" content="{ADSENSE_CLIENT}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="AI Game Atlas">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{html.escape(canonical)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title)}">
  <meta name="twitter:description" content="{html.escape(description)}">
{og_img_tags}{extra_head}  <link rel="canonical" href="{html.escape(canonical)}">
  <link rel="alternate" hreflang="zh-CN" href="{html.escape(alt_zh_url)}">
  <link rel="alternate" hreflang="en" href="{html.escape(alt_en_url)}">
  <link rel="alternate" hreflang="x-default" href="{html.escape(alt_zh_url)}">
{render_ga4_head_snippet()}  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>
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
    .guide-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; display: flex; flex-direction: column; transition: 0.16s; }}
    .guide-card:hover {{ border-color: var(--accent); transform: translateY(-3px); box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35); }}
    .guide-thumb {{ position: relative; aspect-ratio: 16 / 9; background: #0b111d; overflow: hidden; border-bottom: 1px solid var(--border); }}
    .guide-thumb img {{ width: 100%; height: 100%; object-fit: cover; display: block; transition: transform 0.25s ease; }}
    .guide-card:hover .guide-thumb img {{ transform: scale(1.04); }}
    .guide-thumb-badge {{ position: absolute; top: 10px; left: 10px; display: inline-flex; align-items: center; }}
    .guide-card-body {{ padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 9px; flex: 1; }}
    .guide-card h3 {{ margin: 0; font-size: 16.5px; line-height: 1.42; color: #f1f6ff; }}
    .guide-card p {{ margin: 0; font-size: 13.5px; color: var(--muted); line-height: 1.6; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }}
    .bread {{ font-size: 13px; color: var(--muted); margin-bottom: 14px; }}
    .bread a {{ color: var(--accent); }}
    .guide-quickstart {{ background: rgba(76, 194, 255, 0.06); border: 1px solid rgba(76, 194, 255, 0.25); border-radius: 14px; padding: 18px 20px; margin: 20px 0 26px; }}
    .guide-quickstart h3 {{ margin: 0 0 12px; font-size: 16px; color: var(--accent); }}
    .qs-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px 14px; margin-bottom: 12px; }}
    .qs-item {{ background: rgba(10, 14, 22, 0.55); border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; }}
    .qs-label {{ font-size: 11.5px; color: var(--muted); margin-bottom: 4px; }}
    .qs-val {{ font-size: 13.5px; color: #eef3fb; font-weight: 600; }}
    .code-copy-wrap {{ position: relative; margin-top: 8px; }}
    .copy-code-btn {{
      position: absolute; top: 8px; right: 8px; padding: 4px 10px; border-radius: 7px;
      border: 1px solid rgba(168, 127, 255, 0.45); background: rgba(24, 30, 44, 0.92);
      color: #d8c2ff; font-size: 12px; font-weight: 600; cursor: pointer; transition: 0.15s;
    }}
    .copy-code-btn:hover {{ background: rgba(168, 127, 255, 0.24); color: #fff; }}
    .code-copy-wrap pre {{ margin: 0; padding: 12px 92px 12px 14px; background: #0a0f18; border: 1px solid var(--border-hi); border-radius: 10px; font-size: 12.8px; line-height: 1.6; white-space: pre-wrap; word-break: break-word; color: #dce7fa; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    .file-map-table {{ width: 100%; border-collapse: collapse; margin: 14px 0 24px; font-size: 14px; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }}
    .file-map-table th {{ text-align: left; background: rgba(255,255,255,0.04); color: var(--accent); padding: 10px 12px; font-size: 12.5px; border-bottom: 1px solid var(--border); }}
    .file-map-table td {{ padding: 10px 12px; border-bottom: 1px solid rgba(255,255,255,0.06); color: #d5dfef; vertical-align: top; line-height: 1.6; }}
    .file-map-table code {{ background: rgba(76, 194, 255, 0.12); color: #9adfff; padding: 2px 6px; border-radius: 5px; font-size: 12.5px; }}
    .step-list {{ display: flex; flex-direction: column; gap: 18px; margin: 16px 0 26px; }}
    .step-card {{ background: rgba(14, 20, 32, 0.72); border: 1px solid var(--border-hi); border-radius: 14px; padding: 18px 20px; }}
    .step-head {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }}
    .step-num {{ display: inline-flex; align-items: center; justify-content: center; padding: 3px 10px; border-radius: 999px; background: rgba(46, 230, 166, 0.15); border: 1px solid rgba(46, 230, 166, 0.4); color: var(--mint); font-size: 12px; font-weight: 700; }}
    .step-head h3 {{ margin: 0; font-size: 17px; color: #f3f7ff; line-height: 1.35; }}
    .step-goal {{ font-size: 13.5px; color: #9adfff; background: rgba(76, 194, 255, 0.08); border-radius: 8px; padding: 7px 11px; margin: 8px 0 10px; }}
    .step-exp {{ margin: 0 0 10px; font-size: 14.8px; color: #d5dfef; line-height: 1.78; }}
    .step-prompt-lbl {{ font-size: 12.5px; font-weight: 700; color: #d3b8ff; margin: 10px 0 4px; }}
    .step-verify {{ margin-top: 10px; font-size: 13.5px; color: #a7f3d0; background: rgba(46, 230, 166, 0.07); border-left: 3px solid var(--mint); border-radius: 0 8px 8px 0; padding: 7px 11px; }}
    .step-figure {{ margin: 12px 0 14px; background: #090f1b; border: 1px solid rgba(76, 194, 255, 0.24); border-radius: 12px; padding: 10px 10px 8px; overflow: hidden; }}
    .step-svg {{ width: 100%; height: auto; display: block; border-radius: 8px; }}
    .step-img {{ width: 100%; max-height: 360px; object-fit: cover; display: block; border-radius: 8px; }}
    .step-figcaption {{ margin-top: 8px; font-size: 12.5px; color: #9fb2cf; text-align: center; line-height: 1.5; }}
    .keyframe-strip {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 16px 0 24px; }}
    .keyframe-card {{ margin: 0; background: #0b111d; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }}
    .keyframe-card img {{ width: 100%; aspect-ratio: 16 / 9; object-fit: cover; display: block; }}
    .keyframe-card figcaption {{ padding: 6px 8px; font-size: 12px; color: var(--muted); text-align: center; }}
    .pitfall-list {{ display: flex; flex-direction: column; gap: 12px; margin: 14px 0 24px; }}
    .pitfall-item {{ background: rgba(255, 184, 77, 0.06); border: 1px solid rgba(255, 184, 77, 0.25); border-radius: 12px; padding: 13px 16px; }}
    .pitfall-prob {{ font-weight: 700; color: #ffd089; font-size: 14.5px; margin-bottom: 5px; }}
    .pitfall-fix {{ font-size: 14px; color: #e2e8f5; line-height: 1.7; }}
    @media (max-width: 680px) {{ .doc-article {{ padding: 22px 18px; }} .file-map-table {{ display: block; overflow-x: auto; }} .keyframe-strip {{ grid-template-columns: 1fr; }} }}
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
  <script>
  document.addEventListener('click', function (e) {{
    var btn = e.target && e.target.closest ? e.target.closest('.copy-code-btn') : null;
    if (!btn) return;
    var wrap = btn.parentElement;
    var pre = wrap ? wrap.querySelector('pre') : null;
    if (!pre) return;
    var text = pre.textContent || '';
    var orig = btn.dataset.origLabel || btn.textContent;
    btn.dataset.origLabel = orig;
    var doneLabel = btn.dataset.doneLabel || 'Copied';
    var ok = function () {{
      btn.textContent = doneLabel;
      setTimeout(function () {{ btn.textContent = orig; }}, 1600);
    }};
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(text).then(ok).catch(function () {{}});
    }} else {{
      var ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      try {{ document.execCommand('copy'); ok(); }} catch (_) {{}}
      document.body.removeChild(ta);
    }}
  }});
  </script>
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


def _render_copy_pre(code_text: str, is_en: bool) -> str:
    btn_lbl = "📋 Copy" if is_en else "📋 复制"
    done_lbl = "✅ Copied" if is_en else "✅ 已复制"
    return (
        f'<div class="code-copy-wrap">'
        f'<button type="button" class="copy-code-btn" data-done-label="{done_lbl}">{btn_lbl}</button>'
        f'<pre>{html.escape(code_text)}</pre>'
        f'</div>'
    )


def _render_tutorial_blocks(
    block: dict[str, Any],
    is_en: bool,
    game_id: str = "",
    raw_genre: str = "其他",
    is_3d: bool = True,
    media_prefix: str = "../",
) -> tuple[str, str]:
    """Return (top_blocks_html, bottom_blocks_html) for quick-start, file map, step-by-step build, and pitfalls."""
    top_parts: list[str] = []
    bottom_parts: list[str] = []

    qs = block.get("quick_start")
    if isinstance(qs, dict) and qs:
        qs_head = "🚀 Quick Start: What You Need Before Building" if is_en else "🚀 零基础开工准备清单"
        items_html = []
        label_map = (
            [("difficulty", "Difficulty"), ("time_estimate", "Est. Time"), ("tools", "Recommended Tools")]
            if is_en
            else [("difficulty", "上手难度"), ("time_estimate", "预计耗时"), ("tools", "准备工具")]
        )
        for k, lbl in label_map:
            if qs.get(k):
                items_html.append(
                    f'<div class="qs-item"><div class="qs-label">{lbl}</div><div class="qs-val">{html.escape(str(qs[k]))}</div></div>'
                )
        cmd_html = ""
        if qs.get("run_cmd"):
            cmd_lbl = "Clone &amp; run original repo locally:" if is_en else "一键把原作者源码拉到本地运行："
            cmd_html = f'<div class="qs-label" style="margin-top:8px;">{cmd_lbl}</div>' + _render_copy_pre(str(qs["run_cmd"]), is_en)
        top_parts.append(
            f'<section class="guide-quickstart"><h3>{qs_head}</h3>'
            f'<div class="qs-grid">{"".join(items_html)}</div>{cmd_html}</section>'
        )

    fmap = block.get("file_map")
    if isinstance(fmap, list) and fmap:
        fm_head = "🗂️ Core File Map (Only Read These Files First)" if is_en else "🗂️ 核心文件地图（小白打开仓库先看这几个文件）"
        th1, th2, th3 = ("File Path", "What It Does", "Key Detail to Inspect") if is_en else ("文件路径", "它负责什么", "小白重点看哪里")
        rows_html = "".join(
            f'<tr><td><code>{html.escape(str(r[0]))}</code></td>'
            f'<td>{html.escape(str(r[1]))}</td>'
            f'<td>{html.escape(str(r[2]) if len(r) > 2 else "")}</td></tr>'
            for r in fmap
            if isinstance(r, (list, tuple)) and len(r) >= 2
        )
        top_parts.append(
            f'<h2>{fm_head}</h2>'
            f'<table class="file-map-table"><thead><tr><th>{th1}</th><th>{th2}</th><th>{th3}</th></tr></thead>'
            f'<tbody>{rows_html}</tbody></table>'
        )

    steps = block.get("build_steps")
    if isinstance(steps, list) and steps:
        st_head = (
            "🛠️ Step-by-Step Build Tutorial: Recreate This Game From Scratch With AI"
            if is_en
            else "🛠️ 手把手从零做出来：小白分步实战教程（每步配可复制提示词）"
        )
        st_intro = (
            "<p>Do not dump the whole game into a single giant prompt. Copy each step's prompt into Cursor, Claude, or ChatGPT in order, test it in your browser, and move on only after the checkpoint passes.</p>"
            if is_en
            else "<p>切忌把整款游戏一次喂给 AI，那样极易写崩。请按顺序把下面每一步的提示词复制发给 Cursor / Claude / ChatGPT，每做完一步就在浏览器打开验收通过，再进入下一步：</p>"
        )
        cards = []
        for idx, st in enumerate(steps, 1):
            if not isinstance(st, dict):
                continue
            badge = f"STEP {idx}" if is_en else f"第 {idx} 步"
            goal_html = ""
            if st.get("goal"):
                g_lbl = "🎯 Goal: " if is_en else "🎯 本步目标："
                goal_html = f'<div class="step-goal"><strong>{g_lbl}</strong>{html.escape(str(st["goal"]))}</div>'
            prompt_html = ""
            if st.get("prompt"):
                p_lbl = "💬 Copy-Paste AI Prompt for This Step:" if is_en else "💬 本步可直接复制发给 AI 的提示词："
                prompt_html = f'<div class="step-prompt-lbl">{p_lbl}</div>' + _render_copy_pre(str(st["prompt"]), is_en)
            verify_html = ""
            if st.get("verify"):
                v_lbl = "✅ Checkpoint: " if is_en else "✅ 验收标准："
                verify_html = f'<div class="step-verify"><strong>{v_lbl}</strong>{html.escape(str(st["verify"]))}</div>'
            fig_html = ""
            custom_img = str(st.get("image") or "").strip()
            if custom_img:
                cap_txt = str(st.get("image_caption") or st.get("goal") or st.get("title") or "")
                img_src = custom_img if custom_img.startswith(("http://", "https://")) else f"{media_prefix}{custom_img.lstrip('/')}"
                fig_html = (
                    f'<figure class="step-figure">'
                    f'<img class="step-img" loading="lazy" src="{html.escape(img_src)}" alt="{html.escape(cap_txt)}">'
                    f'<figcaption class="step-figcaption">{html.escape(cap_txt)}</figcaption>'
                    f'</figure>'
                )
            else:
                svg_markup, svg_cap = render_step_diagram_svg(
                    game_id=game_id,
                    step_idx=idx,
                    raw_genre=raw_genre,
                    is_3d=is_3d,
                    is_en=is_en,
                )
                fig_html = (
                    f'<figure class="step-figure">{svg_markup}'
                    f'<figcaption class="step-figcaption">{html.escape(svg_cap)}</figcaption>'
                    f'</figure>'
                )
            cards.append(
                f'<div class="step-card">'
                f'<div class="step-head"><span class="step-num">{badge}</span><h3>{html.escape(str(st.get("title") or ""))}</h3></div>'
                f'{goal_html}'
                f'<p class="step-exp">{html.escape(str(st.get("explanation") or ""))}</p>'
                f'{fig_html}'
                f'{prompt_html}{verify_html}</div>'
            )
        bottom_parts.append(f'<h2>{st_head}</h2>{st_intro}<div class="step-list">{"".join(cards)}</div>')

    pitfalls = block.get("pitfalls")
    if isinstance(pitfalls, list) and pitfalls:
        pf_head = "⚠️ Common Beginner Pitfalls & Quick Fixes" if is_en else "⚠️ 小白最容易踩的坑与救火方案"
        pf_cards = "".join(
            f'<div class="pitfall-item">'
            f'<div class="pitfall-prob">⚠️ {html.escape(str(pf[0]))}</div>'
            f'<div class="pitfall-fix">🔧 {html.escape(str(pf[1]))}</div>'
            f'</div>'
            for pf in pitfalls
            if isinstance(pf, (list, tuple)) and len(pf) >= 2
        )
        bottom_parts.append(f'<h2>{pf_head}</h2><div class="pitfall-list">{pf_cards}</div>')

    return "".join(top_parts), "".join(bottom_parts)


def _build_auto_tutorial_block(
    orig_title: str,
    raw_genre: str,
    genre_display: str,
    techs: list[str],
    models: str,
    code_url: str,
    is_en: bool,
) -> dict[str, Any]:
    """Generate a thorough, genre- and tech-stack-tailored 5-step beginner build guide for any OSS game."""
    tech_blob = " ".join(techs).lower()
    is_3d = any(k in tech_blob for k in ("three", "webgl", "webgpu", "3d", "babylon"))
    is_single = "单文件" in tech_blob or "single-file" in tech_blob
    is_native = any(k in tech_blob for k in ("unreal", "godot", "unity", "c#", "rust", "wasm"))
    repo_slug = code_url.rstrip("/").rsplit("/", 1)[-1] if code_url else "my-ai-game"

    if code_url:
        if is_native:
            run_cmd = f"git clone {code_url}\ncd {repo_slug}\n# Follow README.md build/run instructions for the engine"
        else:
            run_cmd = f"git clone {code_url}\ncd {repo_slug}\n# If package.json exists: npm install && npm run dev\n# Otherwise start a local static server:\nnpx serve ."
    else:
        run_cmd = "mkdir my-ai-game && cd my-ai-game && npx serve ."

    stack_label = "Three.js (WebGL)" if is_3d else "HTML5 Canvas 2D"
    genre_mechanics_zh = {
        "射击 FPS": ("第一人称视角移动、鼠标锁屏瞄准与准星射线命中检测", "加入 2 种敌人巡逻/追踪、弹道火花粒子和击中反馈", "加入波次计时、血量/弹药 HUD 和 Web Audio 枪声合成"),
        "RPG/冒险": ("角色移动、镜头平滑跟随与可探索地图场景", "加入 NPC 对话/任务触发点、基础战斗或收集物品机制", "加入状态栏 HUD、任务进度提示、存档与程序化氛围音效"),
        "动作/平台": ("流畅角色移动、跳跃重力、土狼时间（Coyote Time）与地形碰撞", "加入机关障碍、敌人或连击反馈、受击顿帧和粒子特效", "加入关卡终点/计分、死亡秒重生和节奏感 Web Audio 音效"),
        "竞速/物理": ("车辆/飞行器加速、转向惯性、漂移手感与跟随相机", "加入赛道边界/检查点、坡道或障碍物以及速度拖尾特效", "加入圈速计时器、小地图/速度表 HUD 与随转速变化的引擎合成音"),
        "策略/模拟": ("清晰的网格/地图视角、鼠标拖拽缩放与核心资源数值面板", "加入单位/建筑放置、自动产出或 AI 对手决策循环", "加入波次/回合节奏控制、加速暂停按钮与关键事件提示音效"),
        "益智/解谜": ("精准的棋盘/机关网格布局与顺滑的点击或键盘响应", "加入核心解谜规则校验、撤销（Undo）与重开（Reset）功能", "加入 5 个由浅入深的内置关卡、通关动画与清脆交互音效"),
        "沙盒/3D 探索": ("开放自由漫游视角、动态天空光照与程序化生成地形", "加入可交互元素（建造、破坏、采集或传送点）与物理反馈", "加入小地图/指南针、昼夜光线过渡与沉浸式环境风声合成"),
    }
    genre_mechanics_en = {
        "射击 FPS": ("first-person WASD movement, Pointer Lock mouse look, and raycast hit detection", "2 enemy behaviors, muzzle flash / hit sparks, and knockback feedback", "wave counter, health/ammo HUD, and Web Audio procedural gunshots"),
        "RPG/冒险": ("smooth character movement, follow camera, and an explorable starter map", "interactive NPC dialogue or quest triggers, pickups, and core combat", "status HUD, quest tracker, localStorage save, and ambient Web Audio"),
        "动作/平台": ("crisp movement, gravity jumping with coyote time, and solid platform collisions", "hazards, enemies or combo attacks, hit-stop, and dust particles", "goal trigger, instant respawn, score HUD, and Web Audio jump/hit SFX"),
        "竞速/物理": ("responsive acceleration, drift/steering physics, and spring follow camera", "track boundaries, checkpoints, ramps/obstacles, and tire/speed trails", "lap timer, speedometer HUD, and RPM-modulated Web Audio engine sound"),
        "策略/模拟": ("clear map/grid camera with pan/zoom and core resource economy", "unit or building placement, production ticks, and basic AI opponent logic", "speed/pause controls, victory/loss states, and crisp UI audio cues"),
        "益智/解谜": ("clean interactive grid/board layout with snappy mouse & keyboard controls", "core rule validation, step-by-step Undo, and instant level Reset", "5 progressive handcrafted levels, win transition, and Web Audio chimes"),
        "沙盒/3D 探索": ("free-roam camera, atmospheric lighting, and procedural terrain generation", "core world interaction (building, carving, collecting, or portals)", "compass/HUD, day-night lighting cycle, and procedural ambient soundscape"),
    }

    if is_en:
        m1, m2, m3 = genre_mechanics_en.get(
            raw_genre,
            ("core player controls, camera framing, and a clean game loop", "main interactive objects, collision rules, and visual feedback", "HUD score/restart flow, polish effects, and Web Audio SFX"),
        )
        file_note = "single standalone index.html file" if is_single else "clean 3-file folder (index.html, style.css, game.js)"
        return {
            "quick_start": {
                "difficulty": "Beginner-Friendly (Step-by-Step)" if not is_native else "Intermediate (Native Engine)",
                "time_estimate": "30–60 min for a playable MVP",
                "tools": "Browser + Cursor / Claude / ChatGPT" + (" + Node.js" if not is_single else ""),
                "run_cmd": run_cmd,
            },
            "build_steps": [
                {
                    "title": f"Step 1: Run the Original Repo & Dissect the Entry Loop",
                    "goal": "Play the original build locally and spot where rendering, input, and state live.",
                    "explanation": f"Before writing a single line, clone {orig_title} from GitHub and run it locally. Open Chrome DevTools (F12) and inspect the entry HTML and main JS/TS file so you know whether it runs on {stack_label} and how its requestAnimationFrame loop ticks.",
                    "prompt": f"I just cloned {code_url or orig_title}. Read the entry HTML and main game loop files, then explain in plain beginner-friendly language: (1) what the 4 most important files do, (2) how the main loop updates physics and rendering, and (3) what minimal MVP we should build first.",
                    "verify": "The original game opens in your browser and you have a clear 4-file mental map.",
                },
                {
                    "title": f"Step 2: Lock a Minimal Playable Stage ({stack_label})",
                    "goal": "Render a clean lit stage with responsive core player controls — zero clutter.",
                    "explanation": f"Most beginners fail by asking AI for the whole game at once. Start with a {file_note} focused strictly on {m1}, using simple geometric placeholder shapes so you can feel the movement immediately.",
                    "prompt": f"Help me build a beginner-friendly {genre_display} browser game inspired by {orig_title} using {stack_label} in a {file_note}. In Step 1 ONLY implement: {m1}. Use clean procedural geometry (no external images/models yet) and clamp deltaTime to 0.05s for smooth 60fps.",
                    "verify": "Opening http://localhost renders smoothly at 60fps and controls respond instantly with zero console errors.",
                },
                {
                    "title": "Step 3: Add Core Gameplay Rules, Collisions & Feedback",
                    "goal": "Turn the movement sandbox into a real playable game loop with win/loss stakes.",
                    "explanation": f"Now layer the heart of {orig_title}'s genre onto your working prototype: {m2}. Keep each rule in its own small function so you can tune speed, difficulty, and feel without breaking rendering.",
                    "prompt": f"Keep our working movement and scene intact. Now add the core gameplay loop: {m2}. Put tuning constants (speed, gravity, cooldowns, spawn rates) in a single CONFIG object at the top of the file so I can tweak game feel easily.",
                    "verify": "You can play a full loop from start to win/game-over and tweak numbers inside CONFIG cleanly.",
                },
                {
                    "title": "Step 4: Layer Visual Atmosphere, HUD & Procedural Web Audio",
                    "goal": "Make it look and sound alive without downloading heavy external assets.",
                    "explanation": f"Atmosphere is what makes AI-coded games feel impressive. Add lighting contrast, subtle screen shake or particles, plus {m3} generated 100% with the built-in browser Web Audio API.",
                    "prompt": f"Upgrade visual polish and game juice without external assets: add {m3}, a clean start overlay + instant R-key restart, and improve lighting contrast/fog so foreground objects pop clearly against the background.",
                    "verify": "Audio triggers cleanly after the first click/keypress, HUD updates accurately, and pressing R restarts cleanly.",
                },
                {
                    "title": "Step 5: Performance Audit & Publish Your Own Version Online",
                    "goal": "Eliminate lag spikes and publish a shareable browser link for free.",
                    "explanation": "Ask the AI to audit per-frame object allocations (preventing GC stutters) and resize handling, then deploy the folder directly to GitHub Pages, Cloudflare Pages, or Vercel.",
                    "prompt": "Review my game code for beginner performance traps: (1) eliminate unnecessary new object/material allocations inside the animation loop, (2) ensure window resize and mobile/touch fallback work cleanly, and (3) fix any edge-case bugs when restarting.",
                    "verify": "Framerate stays steady over 2 minutes of play, resizing the browser never stretches the canvas, and restarting resets all state.",
                },
            ],
            "pitfalls": [
                ["Double-clicking index.html shows a blank page or CORS error", "Modern ES modules and WebGL textures are blocked on file:// URLs. Always run a local server (`npx serve .` or `python -m http.server 8000`) and visit http://localhost."],
                ["Asking AI to add 5 features at once breaks working code", "Commit or copy a backup after each passing step, and only ask for 1 focused mechanic per prompt."],
                ["Audio doesn't play when the page loads", "Browsers mute Web Audio until a user gesture. Always call `audioCtx.resume()` inside the Start button click or first keydown handler."],
            ],
        }

    m1, m2, m3 = genre_mechanics_zh.get(
        raw_genre,
        ("核心主角操控、相机视角与稳定的主循环", "核心交互元素、碰撞规则与画面反馈", "界面 HUD、重开流程与 Web Audio 程序化音效"),
    )
    file_note = "单个可直接运行的 index.html 文件" if is_single else "清爽的 3 文件目录（index.html、style.css、game.js）"
    return {
        "quick_start": {
            "difficulty": "零基础可跟着 AI 复刻" if not is_native else "进阶（需对应本地引擎）",
            "time_estimate": "约 30～60 分钟跑出可玩原型",
            "tools": "浏览器 + Cursor / Claude / ChatGPT" + (" + Node.js" if not is_single else ""),
            "run_cmd": run_cmd,
        },
        "build_steps": [
            {
                "title": "第 1 步：先把原作者源码拉到本地跑起来，摸清骨架",
                "goal": "在自己电脑浏览器里跑通原版，并看懂哪几个文件最核心",
                "explanation": f"小白学开源游戏最忌讳一上来硬啃几百行代码。先用上面的命令把《{orig_title}》克隆到本地跑起来玩两分钟，再让 AI 帮你通读入口文件，把「渲染画面、处理输入、算游戏逻辑」三块拆明白。",
                "prompt": f"我刚把开源游戏 {code_url or orig_title} 克隆到了本地。请你帮我通读入口 HTML 和核心 JS/TS 文件，用完全零基础小白也能听懂的大白话告诉我：1）最核心的 4 个文件分别管什么；2）游戏主循环每一帧依次做了什么；3）如果我要从零做一个精简复刻版，第一步先做什么最稳。",
                "verify": "本地浏览器能正常打开试玩，且你已经清楚整个项目最核心的 3～4 个文件。",
            },
            {
                "title": f"第 2 步：先搭出最小可动舞台（{stack_label}）",
                "goal": "画面里出现清晰光照、场景底座和能丝滑操控的主角，不贪多",
                "explanation": f"新手最容易翻车的原因就是第一句话就把所有系统全塞给 AI。我们先把目标缩小到极致：用{file_note}，只实现「{m1}」，角色和场景先用纯几何体占位，确保手感和帧率立得住。",
                "prompt": f"请帮我用 {stack_label} 做一个参考《{orig_title}》风格的{genre_display}网页游戏，代码组织为{file_note}。这一步先不要加菜单、音效和复杂关卡，只专注做好：{m1}。全部用代码生成基础几何体（不依赖外部图片和模型），主循环里限制最大 deltaTime=0.05 防止切屏瞬移。",
                "verify": "通过本地服务打开页面，画面 60fps 流畅运行、操控跟手，按 F12 看控制台没有任何红字报错。",
            },
            {
                "title": "第 3 步：加上核心玩法规则、碰撞与胜负循环",
                "goal": "从“能动的测试场景”升级成有挑战、有输赢的真正小游戏",
                "explanation": f"舞台稳了之后，再往里加核心玩法：{m2}。特别关键的一个技巧是要求 AI 把速度、重力、刷怪间隔等参数集中放在文件顶部的 `CONFIG` 配置对象里，方便你随时微调手感。",
                "prompt": f"请保留刚才已经跑通的场景与操控代码不要大改。现在加入核心玩法循环：{m2}。请把所有手感与难度数值（移动速度、冷却时间、生成频率等）统一抽到文件顶部的 CONFIG 常量对象里，方便我后续自己调参数。",
                "verify": "能完整体验「开局 → 互动挑战 → 得分或失败 → 重开」闭环，修改 CONFIG 里的数字能立刻看到手感变化。",
            },
            {
                "title": "第 4 步：拉满氛围光影、UI 界面与零素材程序化音效",
                "goal": "不用找一张贴图和一段 MP3，就让游戏有“成品感”",
                "explanation": f"AI 写出的游戏有没有高级感，八成靠光影层次、微反馈和音效。这一步给游戏加上{m3}，并让 AI 用浏览器自带的 Web Audio API 纯代码合成音效，体积零膨胀。",
                "prompt": f"在不引入外部图片和音频文件的前提下，帮我提升游戏的成品观感和打击/操作反馈：1）加入{m3}；2）加一个清爽的开始界面和按 R 键秒重开功能；3）优化场景光照对比度与雾效/阴影，让主角和障碍物一眼就能分清。",
                "verify": "点击开始后音效正常触发，界面 HUD 实时刷新，按 R 键能干净重置所有状态不残留旧物体。",
            },
            {
                "title": "第 5 步：排雷稳帧，并免费发布成在线试玩网址",
                "goal": "修掉隐性卡顿和缩放变形，把自己的作品发给朋友点开就玩",
                "explanation": "很多小白做完游戏玩两分钟就开始掉帧，通常是因为每一帧都在重复创建临时对象触发垃圾回收。让 AI 做一次专门的性能与边界体检，验收通过后就能直接免费部署到 GitHub Pages 或 Cloudflare Pages。",
                "prompt": "请帮我做一轮发布前体检并直接修复代码：1）检查主循环里有没有每帧重复创建对象或材质导致内存泄漏/掉帧；2）确保浏览器窗口缩放时画布自适应不变形；3）检查连续重开 5 次后定时器、粒子和分数是否完全清空不叠加。",
                "verify": "连续玩 2 分钟帧率平稳，拖动缩放浏览器窗口画面不变形，连按多次重开无异常。",
            },
        ],
        "pitfalls": [
            ["直接双击 index.html 打开白屏，控制台报 CORS 错误", "现代浏览器禁止本地 file:// 协议加载 ES 模块或纹理。请用终端执行 `npx serve .` 或 `python -m http.server 8000`，再访问 http://localhost 即可解决。"],
            ["一次让 AI 改四五个功能，结果把原本能跑的画面改崩了", "每完成一步验收通过，就先复制备份一份（或 `git commit` 一次）；每次对话只提 1 个明确小目标，翻车立刻回退。"],
            ["代码写了音效，但打开网页完全没声音", "浏览器安全策略要求必须由用户点击或按键后才能播放声音。确保在「开始游戏」按钮点击事件里调用 `audioCtx.resume()`。"],
        ],
    }


def _render_guide_article(
    g: dict[str, Any],
    updated_date: str,
    repo_url: str,
    lang: str = "zh-CN",
    deep_zh: dict[str, dict[str, Any]] | None = None,
    deep_en: dict[str, dict[str, Any]] | None = None,
    docs_dir: Path | None = None,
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
    raw_genre = str(g.get("genre") or "其他")
    models = ", ".join(dict.fromkeys(translate_tag_en(m) for m in raw_models)) if is_en else ", ".join(raw_models)
    techs = list(dict.fromkeys(translate_tag_en(t) for t in raw_techs)) if is_en else raw_techs
    genre = translate_genre_en(raw_genre) if is_en else raw_genre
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

    is_3d = any(k in " ".join(techs).lower() for k in ("three", "webgl", "webgpu", "3d", "babylon"))

    keyframe_html = ""
    if docs_dir is not None:
        kf_dir = docs_dir / "assets" / "media" / "guides"
        mp4_src = docs_dir / "assets" / "media" / f"{gid}.mp4"
        if mp4_src.exists() and not (kf_dir / f"{gid}_f1.webp").exists():
            extract_guide_keyframes(mp4_src, kf_dir, gid)
        kf_cards = []
        kf_labels = (
            ("Frame 1 · Opening Atmosphere", "Frame 2 · Core Gameplay Action", "Frame 3 · Visual & HUD Detail")
            if is_en
            else ("实机画面 1 · 场景光影基调", "实机画面 2 · 核心交互动态", "实机画面 3 · 细节与氛围效果")
        )
        for k_i, k_lbl in enumerate(kf_labels, 1):
            kf_file = kf_dir / f"{gid}_f{k_i}.webp"
            if kf_file.exists():
                kf_cards.append(
                    f'<figure class="keyframe-card">'
                    f'<img loading="lazy" src="{media_prefix}assets/media/guides/{html.escape(gid)}_f{k_i}.webp" alt="{html.escape(title_display)} - {k_lbl}">'
                    f'<figcaption>{k_lbl}</figcaption>'
                    f'</figure>'
                )
        if kf_cards:
            kf_head = "🎬 Real Gameplay Keyframes (Visual Reference)" if is_en else "🎬 实机关键帧分解（开工前先看目标画面）"
            keyframe_html = f'<h2>{kf_head}</h2><div class="keyframe-strip">{"".join(kf_cards)}</div>'

    if flagship:
        h1 = flagship["headline"]
        lead = flagship["lead"]
        top_tut, bottom_tut = _render_tutorial_blocks(
            flagship, is_en, game_id=gid, raw_genre=raw_genre, is_3d=is_3d, media_prefix=media_prefix
        )
        sec_blocks = [f"<h2>{html.escape(sh)}</h2><p>{html.escape(sp)}</p>" for sh, sp in flagship["sections"]]
        take_lis = "".join(f"<li>{html.escape(t)}</li>" for t in flagship["takeaways"])
        take_heading = "Key Takeaways for AI Game Builders" if is_en else "可复用的开发启发"
        sections_html = keyframe_html + top_tut + "".join(sec_blocks) + bottom_tut + f"<h2>{take_heading}</h2><ul>{take_lis}</ul>"
    else:
        auto_tut = _build_auto_tutorial_block(orig_title, raw_genre, genre, techs, models, code_url, is_en)
        top_tut, bottom_tut = _render_tutorial_blocks(
            auto_tut, is_en, game_id=gid, raw_genre=raw_genre, is_3d=is_3d, media_prefix=media_prefix
        )
        if is_en:
            summary_en, how_en = derive_english_fields(g)
            h1 = f"{orig_title}: Open-Source AI Game Breakdown & Step-by-Step Build Guide"
            lead = summary_en
            tech_desc = ", ".join(techs)
            sections_html = (
                keyframe_html
                + top_tut
                + f"<h2>1. Overview &amp; Core Gameplay</h2>"
                f"<p><strong>{html.escape(orig_title)}</strong> is an open-source <strong>{html.escape(genre)}</strong> web game by <strong>{html.escape(author)}</strong>, built with <strong>{html.escape(models)}</strong> for instant browser play. {html.escape(summary_en)}</p>"
                f"<h2>2. Tech Stack &amp; Architecture Notes</h2>"
                f"<p>Core stack: <strong>{html.escape(tech_desc)}</strong>. {html.escape(how_en)}</p>"
                + bottom_tut
            )
        else:
            h1 = f"{title_display}：开源 AI 游戏彻底拆解与小白从零复刻教程"
            summary = str(g.get("summary_zh") or f"由 {author} 打造的浏览器可玩 AI 代码游戏。")
            how = str(g.get("how_it_was_made") or "该项目完全基于 Web 前端技术栈运行，推荐先克隆其 GitHub 仓库再按下方步骤拆解复刻。")
            lead = summary
            tech_desc = "、".join(techs)
            sections_html = (
                keyframe_html
                + top_tut
                + f"<h2>一、项目定位与核心玩法</h2>"
                f"<p><strong>{html.escape(orig_title)}</strong> 属于 <strong>{html.escape(genre)}</strong> 品类，由 <strong>{html.escape(author)}</strong> 借助 <strong>{html.escape(models)}</strong> 开发并在浏览器端直接运行。{html.escape(summary)}</p>"
                f"<h2>二、技术栈与原作者实现思路</h2>"
                f"<p>核心技术栈采用 <strong>{html.escape(tech_desc)}</strong>。{html.escape(how)}</p>"
                + bottom_tut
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
        prompt_html = f'<h2>📝 {p_head}</h2>' + _render_copy_pre(raw_prompt, is_en)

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
        if entry.get("guide_file"):
            label = "Read breakdown" if is_en else "查看拆解"
            acts.append(f'<a class="btn btn-os" href="../guides/{html.escape(entry["guide_file"])}">{label} →</a>')
        if play_url:
            if entry.get("guide_file") and play_url.startswith("https://github.com/"):
                p_lbl = "Open project" if is_en else "打开项目"
            elif kind == "demo":
                p_lbl = "↗ Watch Demo" if is_en else "↗ 查看作品"
            else:
                p_lbl = "▶ Play Now" if is_en else "▶ 立即试玩"
            acts.append(f'<a class="btn btn-primary" href="{html.escape(play_url)}" target="_blank" rel="noopener noreferrer">{p_lbl}</a>')
        if repo_u:
            acts.append(f'<a class="btn btn-os" href="{html.escape(repo_u)}" target="_blank" rel="noopener noreferrer">&lt;/&gt; {"Source" if is_en else "源码"}</a>')
        if post_u and post_u != play_url:
            acts.append(f'<a class="btn" href="{html.escape(post_u)}" target="_blank" rel="noopener noreferrer">{"Post ↗" if is_en else "原帖 ↗"}</a>')

        anchor = f' id="game-{num:02d}" style="scroll-margin-top:98px"' if entry.get("guide_file") else ""
        cards_html.append(
            f'<article class="card"{anchor}>'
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
    guide_count = sum(bool(it.get("guide_file")) for it in col.get("items") or [] if isinstance(it, dict))
    if guide_count:
        stat_os = "Breakdowns" if is_en else "同款拆解"
        stat_items = "Games" if is_en else "游戏"
    body = f"""
    <section class="hero" style="padding-bottom:14px;">
      {bread}
      <h1>{html.escape(title)}</h1>
      <p>{html.escape(lead)}</p>
      <div class="stats-grid">
        <div class="stat-pill"><span class="stat-val accent">{len(cards_html)}</span><span class="stat-lbl">{html.escape(stat_items)}</span></div>
        <div class="stat-pill"><span class="stat-val mint">{guide_count or open_source_cnt}</span><span class="stat-lbl">{html.escape(stat_os)}</span></div>
        <div class="stat-pill"><span class="stat-val">{html.escape(pub_date)}</span><span class="stat-lbl">{"Published" if is_en else "发布日期"}</span></div>
      </div>
    </section>
    {embed_html}
    <div class="grid flat">{"".join(cards_html)}</div>
    {more_section}"""

    zh_path = f"/collections/{slug}.html"
    en_path = f"/en/collections/{slug}.html"
    if guide_count:
        body = "\n".join(line.rstrip() for line in body.strip().splitlines())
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

    os_games = [
        g for g in active_games
        if (g.get("is_open_source") and g.get("repo_url")) or (str(g.get("id") or "") in deep_zh)
    ]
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
            _render_guide_article(g, updated_date, repo_url, lang="zh-CN", deep_zh=deep_zh, deep_en=deep_en, docs_dir=docs_dir),
            encoding="utf-8",
        )
        (guides_en_dir / f"{gid}.html").write_text(
            _render_guide_article(g, updated_date, repo_url, lang="en", deep_zh=deep_zh, deep_en=deep_en, docs_dir=docs_dir),
            encoding="utf-8",
        )
        guide_pairs.append((f"/guides/{gid}.html", f"/en/guides/{gid}.html"))

        cover_rel = str(g.get("preview_poster") or "").strip().lstrip("/")
        if not cover_rel and (docs_dir / "assets" / "media" / "guides" / f"{gid}_f2.webp").exists():
            cover_rel = f"assets/media/guides/{gid}_f2.webp"
        if not cover_rel:
            cover_rel = str(g.get("gif") or "").strip().lstrip("/") or "assets/no-preview.svg"

        flag_zh = deep_zh.get(gid)
        card_title_zh = flag_zh["headline"] if flag_zh else f"{g.get('title_zh') or g.get('title')} · 源码拆解"
        card_desc_zh = (flag_zh["lead"] if flag_zh else str(g.get("summary_zh") or ""))[:110]
        badge_zh = (
            '<span class="badge badge-os">深度源码精读 · 含手把手教程</span>'
            if flag_zh
            else '<span class="badge" style="background:rgba(12,18,30,0.86);color:#cde0f8;border:1px solid rgba(130,165,215,0.4);">开源拆解 · 5 步实战教程</span>'
        )
        hub_cards_zh.append(
            f'<a class="guide-card" href="./{html.escape(gid)}.html">'
            f'<div class="guide-thumb">'
            f'<img loading="lazy" src="../{html.escape(cover_rel)}" alt="{html.escape(card_title_zh)}" onerror="this.onerror=null;this.src=\'../assets/no-preview.svg\';">'
            f'<div class="guide-thumb-badge">{badge_zh}</div>'
            f'</div>'
            f'<div class="guide-card-body">'
            f'<h3>{html.escape(card_title_zh)}</h3><p>{html.escape(card_desc_zh)}</p>'
            f'<div style="font-size:12.5px;color:var(--accent);margin-top:auto;padding-top:4px;font-weight:600;">进入手把手拆解教程 →</div>'
            f'</div></a>'
        )

        flag_en = deep_en.get(gid)
        summary_en, _ = derive_english_fields(g)
        raw_en_title = str(g.get("title") or gid)
        if has_cjk(raw_en_title):
            raw_en_title = gid.replace("-", " ").title()
        card_title_en = flag_en["headline"] if flag_en else f"{raw_en_title} · Step-by-Step Build Guide"
        card_desc_en = (flag_en["lead"] if flag_en else summary_en)[:140]
        badge_en = (
            '<span class="badge badge-os">Deep-Dive Breakdown · Step-by-Step</span>'
            if flag_en
            else '<span class="badge" style="background:rgba(12,18,30,0.86);color:#cde0f8;border:1px solid rgba(130,165,215,0.4);">Open-Source · 5-Step Tutorial</span>'
        )
        hub_cards_en.append(
            f'<a class="guide-card" href="./{html.escape(gid)}.html">'
            f'<div class="guide-thumb">'
            f'<img loading="lazy" src="../../{html.escape(cover_rel)}" alt="{html.escape(card_title_en)}" onerror="this.onerror=null;this.src=\'../../assets/no-preview.svg\';">'
            f'<div class="guide-thumb-badge">{badge_en}</div>'
            f'</div>'
            f'<div class="guide-card-body">'
            f'<h3>{html.escape(card_title_en)}</h3><p>{html.escape(card_desc_en)}</p>'
            f'<div style="font-size:12.5px;color:var(--accent);margin-top:auto;padding-top:4px;font-weight:600;">Open step-by-step guide →</div>'
            f'</div></a>'
        )

    from scripts import build_grok5_field, build_maxblade, episode_guides
    creator_games = build_maxblade.members(active_games)

    field_data = build_grok5_field.data_path(collections_path or docs_dir.parent / "data" / "collections.json")
    has_field = field_data.is_file()
    collections = load_collections(collections_path)
    episodes = list(episode_guides.load_episodes(collections, collections_path))
    guide_pairs.extend(episode_guides.publish(
        _page_shell, episodes, active_games, repo_url, guides_zh_dir, guides_en_dir,
    ))
    hub_zh = f"""
    <section class="hero" style="padding-bottom:10px;">
      <div class="bread"><a href="../index.html">首页</a> / 开源源码拆解专栏</div>
      <h1>AI 游戏源码拆解与小白手把手教程专栏</h1>
      <p>按时间码找到视频里的游戏。标有「源码实读」的文章会带你看具体实现，「创作过程拆解」结合实机和作者资料讲设计。往下还可以找到开源项目的分步教程。</p>
    </section>
    {build_grok5_field.entry(False, "../collections") if has_field else ""}
    {episode_guides.hub(episodes, False)}
    <div class="guide-grid" style="padding-bottom:56px;">{''.join(hub_cards_zh)}</div>"""
    (guides_zh_dir / "index.html").write_text(
        _page_shell(
            "AI 游戏源码拆解与小白手把手教程专栏 - AI Game Atlas",
            "面向零基础与独立开发者的开源 AI 浏览器游戏彻底拆解与 5 步手把手实战教程，每步配备可复制提示词与避坑指南。",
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
      <div class="bread"><a href="../index.html">Home</a> / Open-Source Build Guides</div>
      <h1>Open-Source AI Game Breakdowns &amp; Step-by-Step Build Guides</h1>
      <p>Find a game by timestamp. Code walkthroughs examine the implementation. Build breakdowns draw on the games and their creators’ notes. Scroll down for step-by-step open-source tutorials.</p>
    </section>
    {build_grok5_field.entry(True, "../collections") if has_field else ""}
    {episode_guides.hub(episodes, True)}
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
    cols_zh_dir = docs_dir / "collections"
    cols_en_dir = en_dir / "collections"
    cols_zh_dir.mkdir(parents=True, exist_ok=True)
    cols_en_dir.mkdir(parents=True, exist_ok=True)
    if has_field:
        build_grok5_field.publish(field_data, cols_zh_dir, cols_en_dir, repo_url, _page_shell, _render_copy_pre, active_games)
    if creator_games:
        build_maxblade.publish(creator_games, cols_zh_dir, cols_en_dir, repo_url, _page_shell, has_field)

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
    {build_grok5_field.entry(False, ".") if has_field else ""}
    {build_maxblade.entry(False, ".") if creator_games else ""}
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
    {build_grok5_field.entry(True, ".") if has_field else ""}
    {build_maxblade.entry(True, ".") if creator_games else ""}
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

    # 4. Standalone bilingual game detail pages + directory (/games/<id>.html & /en/games/<id>.html)
    from scripts.build_game_pages import build_game_detail_pages

    guide_id_set = {Path(zh_p).stem for zh_p, _ in guide_pairs}
    game_pairs = build_game_detail_pages(
        active_games=active_games,
        docs_dir=docs_dir,
        guide_ids=guide_id_set,
        page_shell=_page_shell,
        updated_date=updated_date,
        repo_url=repo_url,
        css_ver=css_ver,
    )

    # 5. Custom 404.html to catch legacy domain URLs and guide visitors into active pages
    not_found_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>页面未找到 · Page Not Found · AI Game Atlas</title>
  <meta name="robots" content="noindex,follow">
{render_ga4_head_snippet()}  <style>
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0a0e16; color: #eef3fb; display: flex; min-height: 100vh; align-items: center; justify-content: center; padding: 24px; }}
    .box {{ max-width: 620px; width: 100%; background: #121826; border: 1px solid #243047; border-radius: 16px; padding: 32px; text-align: center; }}
    h1 {{ margin: 0 0 10px; font-size: 26px; }}
    p {{ color: #9fb0c9; line-height: 1.7; margin: 0 0 22px; }}
    .links {{ display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }}
    a {{ display: inline-block; padding: 10px 16px; border-radius: 10px; text-decoration: none; font-weight: 600; font-size: 14px; background: #1b263b; color: #eef3fb; border: 1px solid #2f4263; }}
    a.primary {{ background: #2ee6a6; color: #07131a; border-color: #2ee6a6; }}
  </style>
</head>
<body>
  <main class="box">
    <h1>404 · 页面已迁移或不存在</h1>
    <p>你访问的链接可能是旧版路径。欢迎直接进入 AI Game Atlas 探索 890+ 款浏览器可玩的 AI 代码游戏与开源源码拆解。<br>This page has moved. Browse playable AI-coded browser games and open-source breakdowns below.</p>
    <div class="links">
      <a class="primary" href="{BASE_URL}/">中文首页</a>
      <a class="primary" href="{BASE_URL}/en/">English Home</a>
      <a href="{BASE_URL}/collections/max-blade.html">Max Blade 作品库</a>
      <a href="{BASE_URL}/collections/grok5.html">Grok 5 创意观察</a>
      <a href="{BASE_URL}/guides/index.html">源码拆解专栏</a>
    </div>
  </main>
</body>
</html>
"""
    (docs_dir / "404.html").write_text(not_found_html, encoding="utf-8")

    # 5. robots.txt + bilingual hreflang sitemap.xml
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
        *game_pairs,
    ]
    if has_field:
        url_pairs.append(build_grok5_field.PATHS)
    if creator_games:
        url_pairs.append(build_maxblade.PATHS)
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
        "game_page_count": len(game_pairs),
        "sitemap_urls": len(url_pairs) * 2,
    }
