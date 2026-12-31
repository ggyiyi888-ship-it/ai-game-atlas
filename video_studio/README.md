# AI Game Atlas · 16:9 开源游戏深度拆解视频工厂 (`video_studio`)

本地化、数据驱动、可复用的 16:9 1080p 技术拆解视频生产流水线：
- **配音引擎**：本地 RTX 4090 运行 `Qwen3-TTS-12Hz-1.7B-CustomVoice`（零 API 费用、真人聊天语气、按句 SHA-256 缓存，改一句只重录一句）
- **视觉渲染**：Playwright + 本地字体（`Noto Sans SC` / `JetBrains Mono` / `Space Grotesk`）渲染 1920×1080 RGBA 源码高亮卡、管线架构图与 16:9 封面，预留透明视频挖空窗口
- **成片合成**：FFmpeg 将 1080p 原生实机视频、画中画、多节拍源码高亮卡、自动闪避 BGM（`-14 LUFS`）与清晰 `.ass` 硬字幕精准合成

## 后续制作第 2、3、N 期的三步流程

1. 复制 [episode_01.json](episode_01.json) 改为 `episode_02.json`，替换实机素材、源码片段与口播台词；
2. 渲染新一期视觉图板：
   ```powershell
   python render_plates.py episode_02.json cache/ep02 cache/ep02/plates
   ```
3. 合成配音、成片、字幕与发布文案包：
   ```powershell
   .\.venv\Scripts\python.exe produce_episode.py --episode episode_02.json --voice 05_mandarin_aiden --speed 1.12 --pause-scale 0.72 --cache-dir cache/ep02 --out-dir output/ep02
   ```

## 输出产物（`output/epXX/`）
- `epXX_final.mp4`：1920×1080 · 30fps · 带硬字幕与自动闪避 BGM 的发布成片
- `epXX_clean.mp4`：无硬字幕母带（便于二次剪辑或上传纯 CC 软字幕）
- `epXX_subtitles.srt`：精确时间轴字幕（可直接上传 B站 / YouTube）
- `cover_16x9.png`：1920×1080 高点击率视频封面
- `publish_pack.md`：标题备选、章节时间戳、原作者开源署名与仓库链接

## YouTube 频道创作原则（第 2 期及以后固定执行）
- **内容优先、弱化推广**：每段讲解以「**这款游戏是怎么做出来的**」（提示词策略、迭代耗时、核心渲染/着色器/物理/音频巧思、踩坑与取舍）为主体，用大白话讲透制作方法。
- **画面零广告感**：
  - 16:9 主片默认不出现任何网站 URL 推广条，只保留左上角编号/标题/模型/开源徽章、右下角原作者署名与底部极细进度条；
  - 16:9 封面只用高饱和撞色实机画面 + 2～4 个好奇心大字，绝不放网址或促销胶囊；
  - 9:16 竖屏短片仅留克制的 `Playable demo & repo · link in bio` 提示；
  - 口播中段与片头不硬插网站口播广告，仅在简介与置顶评论自然附上当期合集页与开源仓库整理链接。
