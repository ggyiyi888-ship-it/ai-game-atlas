"""English localization helpers, curated English summaries, and flagship deep-dive articles."""
from __future__ import annotations

import re
from typing import Any

_CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]")

GENRE_EN: dict[str, str] = {
    "射击 FPS": "FPS & Shooter",
    "RPG/冒险": "RPG & Adventure",
    "动作/平台": "Action & Platformer",
    "竞速/物理": "Racing & Physics",
    "策略/模拟": "Strategy & Sim",
    "益智/解谜": "Puzzle & Logic",
    "沙盒/3D 探索": "Sandbox & 3D World",
    "AI 创意实验": "AI Demos & Experiments",
    "其他": "Experimental",
}

TAG_EN: dict[str, str] = {
    "AI 辅助编程": "AI-Assisted",
    "独立代码游戏": "Indie Code",
    "纯代码无素材": "Procedural / Zero-Asset",
    "单文件": "Single-File",
    "开源代码": "Open Source",
    "OSM 地理数据": "OSM Geo Data",
    "开放世界": "Open World",
    "体素引擎": "Voxel Engine",
    "物理破坏": "Physics Destruction",
    "3D 叙事": "3D Narrative",
    "体积雾 Shader": "Volumetric Fog Shader",
    "多智能体编排": "Multi-Agent",
    "动作战斗": "Action Combat",
    "Persistent 模式": "Persistent Mode",
    "Blender 脚本": "Blender Script",
    "像素美术": "Pixel Art",
    "互动叙事": "Interactive Fiction",
    "fal AI 素材": "fal AI Assets",
    "塔防策略": "Tower Defense",
    "高速夜景": "Night Racing",
    "js13k 极限代码": "js13k Compact",
}

SOURCE_EN: dict[str, str] = {
    "X / AI 榜单": "X / AI Showcase",
    "GitHub 开源": "GitHub OSS",
    "Show HN": "Show HN",
    "itch.io": "itch.io",
    "Spawn.co": "Spawn.co",
    "Patch.gg": "Patch.gg",
    "Websim": "Websim",
    "Devin Arcade": "Devin Arcade",
    "HF Spaces": "HF Spaces",
    "Reddit": "Reddit",
    "其他来源": "Community",
}

# Hand-crafted English summaries & method notes for flagship / top open-source projects
CURATED_EN: dict[str, dict[str, str]] = {
    "worm-rider": {
        "summary_en": "3D desert action game where you ride a giant sandworm across procedural dunes — 220 KB and 3,400 lines of open-source vanilla JS with zero external models or textures.",
        "how_it_was_made_en": "Built in 16 native JS files by first locking lighting in a static look-dev frame and isolated asset lab (lab.html), then deforming a straight worm mesh on the GPU via a float spine DataTexture and customDepthMaterial shadow bending.",
    },
    "a-one-shot-browser-game-with-no-libraries": {
        "summary_en": "Open-source WebGL2 deferred HDR browser engine (Aether Engine) powering both a photorealistic voxel world (VoxelCraft) and an RTS game (Reinos) with procedural PBR textures and audio.",
        "how_it_was_made_en": "Implements an 11-pass deferred HDR render graph (cascaded shadows, 3-MRT G-buffer, SSAO, TAA with 16-sample Halton jitter, overlayScene for first-person tools, Bloom, and Tonemap) plus deterministic Float32 procedural PBR synthesis.",
    },
    "tailfin-an-open-source-flight-sim-for-the-browse": {
        "summary_en": "Open-source browser flight simulator powered by Three.js WebGPU and TSL shaders, streaming real-world satellite terrain tiles with volumetric clouds and aerodynamic physics.",
        "how_it_was_made_en": "Combines a floating-origin coordinate system to eliminate 32-bit float jitter, wing-ghosting-free volumetric cloud raymarching with dynamic checkerboard sampling, and a concise 7-line AGENTS.md quality rubric.",
    },
    "breakwater": {
        "summary_en": "Realistic first-person shooter generated in just 18 minutes using GPT-6.3 Astra, complete with an AI-directed launch trailer and open-source Three.js/WebGL2 codebase.",
        "how_it_was_made_en": "Driven by a direct high-level prompt asking for a realistic browser FPS and matching trailer, making it a strong case study for long-horizon coding models.",
    },
    "passbound-sky": {
        "summary_en": "Open-source 3D open-world motorcycle exploration simulator built with Three.js and WebGL2, playable on both desktop and mobile browsers.",
        "how_it_was_made_en": "Includes full vehicle suspension physics tuning, chunked terrain streaming, and responsive touch controls in an approachable GitHub repo.",
    },
    "slay-the-singularity": {
        "summary_en": "Slay the Spire-inspired roguelike deckbuilder created in just two conversational turns, featuring a complete turn-based combat loop and card synergies.",
        "how_it_was_made_en": "Structured with clean state transitions for deck shuffling, energy economy, enemy intents, and relic buffs inside a lightweight browser codebase.",
    },
    "komorebi": {
        "summary_en": "Atmospheric Japanese forest driving experience bathed in dappled sunlight, shipped as a smooth single-file HTML5 WebGL experience.",
        "how_it_was_made_en": "Focuses on lighting mood, foliage shadow filtering, and streamlined single-file packaging that runs offline in any modern browser.",
    },
    "blockworld-hdr": {
        "summary_en": "HDR-lit Minecraft-style voxel sandbox built in 19 minutes with block placement, destruction, and real-time day-night atmospheric lighting.",
        "how_it_was_made_en": "Uses chunk-meshed WebGL voxel rendering paired with HDR tone mapping and dynamic sky illumination generated through rapid AI iteration.",
    },
    "fly-in-kit-a-flying-mini-game-for-a-caf": {
        "summary_en": "Custom 3D neighborhood flying mini-game built for a local café, recreating 7,970 surrounding buildings where you collect 5 coffee beans and land on the rooftop.",
        "how_it_was_made_en": "Streams real OpenStreetMap building footprints into Three.js geometry and layers playful arcade flight controls on top of a real-world neighborhood.",
    },
    "monaco-grand-prix": {
        "summary_en": "Cinematic Monaco F1 street circuit racer that swoops from a balcony into the cockpit, challenging you to charge from P4 to the podium in two laps.",
        "how_it_was_made_en": "Pairs a choreographed camera intro transition with arcade-sim cornering physics and dense street-circuit track dressing in Three.js.",
    },
    "ashfall": {
        "summary_en": "Close-quarters arena melee brawler featuring real-time destructible environments, shipping both a Godot project and a Three.js browser prototype.",
        "how_it_was_made_en": "Demonstrates cross-engine prototyping with destructible arena geometry, hit-stop combat feel, and open-source Godot + WebGL implementations.",
    },
    "swalpa-adjust": {
        "summary_en": "Chaotic arcade auto-rickshaw racer weaving between elevated metro pillars along Bengaluru's MG Road at breakneck speed.",
        "how_it_was_made_en": "Combines tight lane-dodging arcade physics, procedural urban traffic obstacles, and playful local flavor in an open-source web build.",
    },
    "garua": {
        "summary_en": "Open-source 1:1 scale browser exploration experience recreating the Miraflores district of Lima, Peru directly in WebGL.",
        "how_it_was_made_en": "Uses real geographic data to reconstruct streets, coastal cliffs, and neighborhood scale with lightweight browser rendering.",
    },
    "spindle-city": {
        "summary_en": "Open-source 3D street-level city driving and free-roam browser game recreating the roads and landmarks of Fall River, Massachusetts.",
        "how_it_was_made_en": "Streams street-scale geometry and vehicle driving controls cleanly in JavaScript so players can explore a real town right in the browser.",
    },
    "vana-rush": {
        "summary_en": "Lightweight open-source HTML5 endless runner playable instantly in the browser with a clean, beginner-friendly codebase.",
        "how_it_was_made_en": "A great starter repo for learning game loops, obstacle spawning, collision detection, and responsive controls in vanilla HTML5/JS.",
    },
    "pacman": {
        "summary_en": "Classic HTML5 Canvas Pac-Man recreation designed as a clean reference implementation for 2D grid-based browser game development.",
        "how_it_was_made_en": "Implements tile-map navigation, ghost state-machine AI, pellet scoring, and sprite animation on HTML5 Canvas.",
    },
    "above-the-forgotten-kingdom": {
        "summary_en": "Dragon-riding graphics showcase pushing visual fidelity with C# and custom Direct3D shaders at ~54 fps in 1080p.",
        "how_it_was_made_en": "Open-source graphics experiment demonstrating custom Direct3D shader pipelines and atmospheric terrain rendering written with AI assistance.",
    },
    "evenfall-the-first-night": {
        "summary_en": "Unreal Engine narrative RPG about uncovering who locked the sun and bringing the first night in a century, built with AI-assisted workflows.",
        "how_it_was_made_en": "Explores AI-assisted quest logic, lighting transitions, and environment assembly inside an open-source Unreal Engine repository.",
    },
    "cryptbound": {
        "summary_en": "One-shot dark-fantasy dungeon prototype benchmarking GPT-6.3 Astra on scene composition with assets generated via Unity CLI.",
        "how_it_was_made_en": "Combines scripted Unity CLI asset generation with high-level scene-building prompts for atmospheric lighting and level layout.",
    },
    "junkyard-titan": {
        "summary_en": "3.5-hour Unreal Engine mech action prototype combining Unreal, Tripo 3D generation, and Blender pipelines for robots, cars, and debris.",
        "how_it_was_made_en": "Shows a fast multi-tool pipeline connecting AI 3D asset synthesis (Tripo + Blender) directly into an interactive Unreal level.",
    },
    "paintfield": {
        "summary_en": "5v5 woodland paintball skirmish with four AI teammates, complete with open-source WebGPU game source code.",
        "how_it_was_made_en": "Uses WebGPU rendering and squad bot behaviors to deliver fast team paintball matches directly in the browser.",
    },
    "living-room-tennis": {
        "summary_en": "Proof-of-concept mixed-reality tennis turning your living room into a court: a projector casts the court while your phone's motion sensors act as the racket.",
        "how_it_was_made_en": "Streams smartphone IMU gyroscope/accelerometer telemetry over WebSockets to a TV browser game built with GPT-6.3 Astra.",
    },
    "tidefall": {
        "summary_en": "Single-player 3D sci-fi island adventure built in Godot 4 where you and a robot dog investigate a mysterious distress signal.",
        "how_it_was_made_en": "Developed by running an autonomous Codex coding loop alongside Godot 4 scene scripting and open-source project architecture.",
    },
    "dustline": {
        "summary_en": "Engine-free 2D off-road rally racer written in C# and .NET 10 using WinUI, Win2D, and GPU ComputeShaders.",
        "how_it_was_made_en": "Skips traditional game engines to render dust, terrain, and rally physics directly via Win2D and ComputeSharp.",
    },
}

# Hand-crafted English flagship engineering deep-dive articles (matches Chinese FLAGSHIP_ARTICLES)
FLAGSHIP_ARTICLES_EN: dict[str, dict[str, Any]] = {
    "worm-rider": {
        "headline": "Worm Rider Source Breakdown: How 16 Vanilla JS Files Deliver Dune-Style 3D Without Models or Textures",
        "lead": "Most AI-generated 3D browser games collapse under their own complexity when prompted as a giant monolith. Opening amirmushichge/worm-rider reveals a remarkably disciplined 16-file vanilla JS workflow worth studying.",
        "sections": [
            (
                "1. Why One Session Didn't Collapse: Build an Asset Lab Before the World",
                "Instead of prompting the entire desert world at once, the author first locked sunlight, fog, and contrast in a single static look-dev frame (look-frame-01.html). Next came an isolated asset laboratory (lab.html supporting ?a=truck|rock|worm) where the truck, rocks, and giant sandworm were tuned under real lighting until each met a cinematic bar — only then were they assembled into world.js and game.js, alongside a custom src/capture.js utility for locked 60fps capture and offline audio rendering.",
            ),
            (
                "2. Core Shader Engineering (src/wormrig.js): Straight Mesh + GPU Spine DataTexture Bending",
                "In just 111 lines, wormrig.js avoids expensive CPU vertex skinning. The sandworm geometry is constructed completely straight in worm.js; every frame, the spine trajectory's position P, tangent T, and normal N are packed into an N x 3 floating-point DataTexture (tSpine). A concise GLSL snippet injected via mat.onBeforeCompile evaluates spineFrame(position.z) using texelFetch, reconstructs the binormal via cross product, and adds a sinusoidal breathing pulse. Crucially, the exact same bendable() transform is applied to customDepthMaterial — otherwise the worm bends through the sand while casting a straight shadow.",
            ),
            (
                "3. 68-Line Procedural Dune Audio (src/audio.js) & Pragmatic Performance Tradeoffs",
                "With zero external audio recordings, src/audio.js routes Web Audio noise through a DynamicsCompressor and three parallel filters (85 Hz low-pass subterranean rumble, 2600 Hz band-pass sand hiss, 140 Hz muffled burrow) layered over a 37 Hz sub-sine and detuned sawtooth drone driven continuously by (speed, surface, depth). Equally smart are the visual shortcuts: instead of deforming terrain vertices in real time, a furrow ribbon plus dust particles sell sand carving, and dynamic shadows cover only a 150 m radius around the player.",
            ),
        ],
        "takeaways": [
            "Start AI 3D projects with a static look-dev frame and an isolated asset preview lab (lab.html) before wiring gameplay.",
            "Animate long flexible creatures via a float DataTexture and vertex shader — and always mirror the deformation in customDepthMaterial.",
            "Use smart visual illusions (furrow ribbons, 150 m dynamic shadow bounds, dynamic resolution scaling) to keep browser WebGL locked at 60fps.",
        ],
    },
    "a-one-shot-browser-game-with-no-libraries": {
        "headline": "Aether Engine Breakdown: An 11-Pass Deferred HDR WebGL2 Pipeline Powering Two Browser Games",
        "lead": "At first glance vinilana/browser-game-engine looks like a voxel demo, yet its 87 source modules actually form a custom WebGL2 deferred HDR engine powering both a realistic voxel game (VoxelCraft) and an Age of Empires-style RTS (Reinos).",
        "sections": [
            (
                "1. 536 Lines of RenderPipeline.js: A Console-Grade 11-Stage Browser Render Graph",
                "Using Three.js only as a thin WebGL2 buffer and shader wrapper, the project hand-builds an 11-pass deferred HDR render pipeline: Cascaded Shadow Maps -> Atmospheric Scattering Sky -> 3-MRT G-Buffer -> Screen-Space Ambient Occlusion (SSAO) -> Deferred Direct Lighting -> Forward Transparency Pass (water refraction, glass, particles) -> Volumetric Light Scattering -> Temporal Anti-Aliasing (TAA) -> Multi-Mip Bloom -> Auto Exposure -> Filmic Tonemapping.",
            ),
            (
                "2. Veteran Graphics Details: 16-Sample Halton Jitter & Anti-Ghosting overlayScene",
                "At the top of RenderPipeline.js sits a classic 16-sample Halton(2, 3) low-discrepancy jitter sequence that subtly offsets the projection matrix each frame to eliminate sharp voxel aliasing. Even better, the engine renders first-person hands and torches inside a dedicated overlayScene and overlayCamera composited after TAA and before Tonemap — preventing fast camera turns from smearing ghostly temporal trails across held tools.",
            ),
            (
                "3. Zero-Texture Procedural PBR (TextureSynth.js) & Off-Thread Cloud Workers",
                "In 214 lines, TextureSynth.js hashes deterministic string seeds (seedFromString) with tileable noise (TileNoise) into Float32Array heightfields, derives tangent-space normals and cavity AO automatically, and packs full Albedo, Normal+Height, and Roughness/Metalness/AO/Emission RGBA8 textures at startup. Heavy 3D cloud noise evaluation is offloaded to cloudNoise.worker.js so the main render loop stays silky smooth.",
            ),
        ],
        "takeaways": [
            "Building a clean reusable rendering and asset foundation with AI unlocks multiple complete games instead of throwaway prototypes.",
            "Always composite first-person tools/weapons in a post-TAA overlayScene to eliminate temporal ghosting.",
            "Procedural heightfields that auto-derive normals and cavity AO can achieve rich PBR depth with zero external texture packs.",
        ],
    },
    "tailfin-an-open-source-flight-sim-for-the-browse": {
        "headline": "Tailfin Architecture Deep Dive: WebGPU Volumetric Clouds Without Wing Ghosting & a 7-Line AGENTS.md",
        "lead": "felixpy/tailfin is a rare production-grade open-source WebGPU flight simulator for the browser, complete with real-world satellite terrain streaming, architecture docs, unit tests, and clever fixes for classic large-scale 3D headaches.",
        "sections": [
            (
                "1. Floating Origin: Eliminating Large-World Coordinate Jitter",
                "Once an aircraft flies tens of kilometers from the origin, 32-bit floating-point precision degrades rapidly, making fuselages and cockpits visibly shake. Tailfin's atlas-streamer.ts continuously re-centers the local coordinate origin underneath the aircraft while reprojecting nearby AI traffic and dropped cargo so precision stays razor sharp everywhere on Earth.",
            ),
            (
                "2. Anti-Ghosting Volumetric Clouds & Dynamic Checkerboard Sampling Above 1M Pixels",
                "Flying fast wings through volumetric clouds notoriously leaves black temporal ghost trails. Tailfin's cloud-raymarch-shader.ts first integrates clouds behind the aircraft so moving wings cannot punch holes in temporal history; cloud-composite-shader.ts then uses an aircraft-sized bounding sphere to blend foreground haze cleanly around the fuselage while keeping outside cargo properly depth-occluded. To hold smooth frame rates, cloud-volume.ts caches wide-area lighting in two shifting 3D grids, and cloud-sampling.ts drops to alternating checkerboard raymarching above 1 million pixels — snapping back to full resolution instantly on camera cuts, hard turns, lightning, or near-fog.",
            ),
            (
                "3. The Highest-Leverage 7 Lines in the Repo: AGENTS.md",
                "The repository's root AGENTS.md is only two short paragraphs, yet it closes the exact failure modes AI models usually gloss over in 3D games: it instructs coding agents to verify scale, physics, and motion against real-world references, reject misleading simplifications, and specifically hunt for WebGPU transition judder, ghosting, and lost scale. Turning visual failure modes into explicit review criteria dramatically elevates AI-generated engineering quality.",
            ),
        ],
        "takeaways": [
            "Adopt Floating Origin early in any open-world 3D or flight simulation project to prevent late-stage coordinate rewrites.",
            "Isolate moving foreground aircraft geometry during volumetric cloud compositing and adapt raymarch sampling dynamically to pixel count and camera motion.",
            "A short, concrete AGENTS.md listing real visual/physics red lines outperforms long generic prompt instructions.",
        ],
    },
}

_TMPL_HOW_RE = re.compile(r"^基于\s+(.+?)\s+构建，借助\s+(.+?)\s+生成核心玩法与场景代码。$")
_EN_PREFIX_RE = re.compile(r"^(?:作者公开了制作说明/技术特点：|开源项目（详见\s*GitHub\s*README）：)\s*")


def has_cjk(text: str | None) -> bool:
    return bool(_CJK_RE.search(str(text or "")))


def translate_genre_en(genre: str | None) -> str:
    raw = str(genre or "").strip()
    if raw in GENRE_EN:
        return GENRE_EN[raw]
    if raw and not has_cjk(raw):
        return raw
    return "Experimental"


def translate_tag_en(tag: str | None) -> str:
    raw = str(tag or "").strip()
    if not raw:
        return ""
    if raw in TAG_EN:
        return TAG_EN[raw]
    if not has_cjk(raw):
        return raw
    # Strip residual CJK if an unknown hybrid tag appears
    cleaned = _CJK_RE.sub("", raw).strip(" /·-")
    return cleaned or "Web Game"


def translate_source_en(source_bucket: str | None) -> str:
    raw = str(source_bucket or "").strip()
    return SOURCE_EN.get(raw, raw if raw and not has_cjk(raw) else "Community")


def _clean_english_snippet(text: str) -> str:
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    # Strip HTML/markdown noise if present
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def derive_english_fields(game: dict[str, Any]) -> tuple[str, str]:
    """Return clean (summary_en, how_it_was_made_en) with zero CJK characters."""
    gid = str(game.get("id") or "").strip()
    curated = CURATED_EN.get(gid, {})

    genre_en = translate_genre_en(game.get("genre"))
    models_en = [translate_tag_en(m) for m in (game.get("models") or []) if translate_tag_en(m)]
    techs_en = [translate_tag_en(t) for t in (game.get("tech_stack") or []) if translate_tag_en(t)]
    models_str = ", ".join(dict.fromkeys(models_en)) or "AI-assisted coding"
    techs_str = ", ".join(dict.fromkeys(techs_en)) or "HTML5 / JS"
    author = str(game.get("author") or "").strip()
    author_en = author if author and not has_cjk(author) else "an indie creator"
    is_os = bool(game.get("is_open_source"))

    # 1. summary_en
    summary_en = str(game.get("summary_en") or "").strip()
    if not summary_en or has_cjk(summary_en):
        summary_en = curated.get("summary_en", "")
    if not summary_en:
        raw_sum = _clean_english_snippet(str(game.get("summary_zh") or ""))
        if raw_sum and not has_cjk(raw_sum) and len(raw_sum) >= 12:
            summary_en = raw_sum
    if not summary_en:
        if is_os:
            summary_en = f"Open-source playable {genre_en} browser game by {author_en}, built with {models_str} and {techs_str}."
        else:
            summary_en = f"Playable {genre_en} web game by {author_en}, created with {models_str} ({techs_str})."

    # 2. how_it_was_made_en
    how_en = str(game.get("how_it_was_made_en") or "").strip()
    if not how_en or has_cjk(how_en):
        how_en = curated.get("how_it_was_made_en", "")
    if not how_en:
        raw_how = str(game.get("how_it_was_made") or "").strip()
        m_tmpl = _TMPL_HOW_RE.match(raw_how)
        if m_tmpl:
            t_part = ", ".join(translate_tag_en(x.strip()) for x in re.split(r"[、,]", m_tmpl.group(1)) if x.strip()) or techs_str
            m_part = ", ".join(translate_tag_en(x.strip()) for x in re.split(r"[、,]", m_tmpl.group(2)) if x.strip()) or models_str
            how_en = f"Built with {t_part} using {m_part} to generate core gameplay mechanics and scene rendering."
        elif _EN_PREFIX_RE.match(raw_how):
            payload = _clean_english_snippet(_EN_PREFIX_RE.sub("", raw_how))
            if payload and not has_cjk(payload) and len(payload) >= 12:
                prefix = "Open-source project (see GitHub README): " if "README" in raw_how else "Creator notes: "
                how_en = f"{prefix}{payload}"
        elif raw_how and not has_cjk(raw_how) and len(raw_how) >= 12:
            how_en = _clean_english_snippet(raw_how)

    if not how_en or has_cjk(how_en):
        if is_os:
            how_en = f"Built with {techs_str} and {models_str}. Explore the GitHub repository to study its game loop, rendering, and AI coding workflow."
        else:
            how_en = f"Built with {techs_str} using {models_str} for instant browser play."

    return summary_en, how_en
