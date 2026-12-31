# YouTube AI 创意游戏合集频道 × xiayxi.com 导流闭环设计方案

- **日期**：2026-12-31
- **适用项目**：`d:\claude wx\ai-game-atlas`（站点 `https://xiayxi.com` + 本地 RTX 4090 `video_studio/`）
- **参考标杆**：`JavaScript King` — *GPT-6.3 Astra – 20 Crazy New Things People Are Building*（`https://www.youtube.com/watch?v=_sIixvt--7w`，8:50 / 20 章节 / 英文原声 + YouTube 自动配音 40 语种）
- **选定方案**：方案 1 —「网站合集导流页 + 视频工厂 15～20 合集速览模式」一体化流水线

---

## 1. 目标与核心逻辑（Intent & Why）

通过高节奏、通俗易懂的英文 YouTube 合集频道持续获取全球自然流量，将视频观众精准导流至 `https://xiayxi.com/en/` 的「当期节目专属合集页」，形成 **YouTube 广告（8 分钟以上中插广告）+ 网站 Google AdSense（欧美高单价自然流量）** 的双重变现闭环。

### 现有基础资产
- `data/games.json` 已收录 **783 款** 活跃可玩游戏，其中 **702 款自带原始全长 1080p `video_url`**（含 `Claude Opus 5.6` 259 款、`GPT-6.3 Astra` 211 款、`Claude Fable 5.2` 141 款、`Claude Opus 5.5` 88 款），天然具备 **35+ 期** 现成高质量片源。
- 网站已具备中英双语独立站（`/` + `/en/`）、`hreflang`、`sitemap.xml` 与 AdSense 代码。
- 本地 RTX 4090 已部署 `Qwen3-TTS 1.7B`（原生支持自然英文与中文语音）及 Playwright + FFmpeg 渲染环境。

---

## 2. 目标、非目标与底线（Goals / Non-Goals / Anti-Goals）

### Goals
1. **高转化导流落地页**：每期 YouTube 视频在 `xiayxi.com` 上自动拥有对应的中英双语合集页（如 `/en/collections/ep01.html` 与 `/collections/ep01.html`），按视频章节编号 `#01`–`#18` 与时间戳一一对应，观众点进一个链接即可试玩当期全部游戏或直达源码/原帖。
2. **兼容泛 AI 创意内容而不稀释游戏体验**：网站新增 `AI 创意实验 / AI Demos & Experiments` 分类，并引入 `kind: "game" | "demo"` 字段，让非交互的 AI 动画/模拟实验也能被收录与导流，同时绝不误导游戏玩家。
3. **可周更 2～3 期的自动化合集视频工厂**：在 `video_studio/` 新增 `showcase` 生产模式，一键完成英文口播合成、1080p 全屏剪辑、原创角标与章节进度条包装、BGM 混音、YouTube 章节时间戳与封面生成，并同步更新网站合集页。

### Non-Goals
- 本期不开发自动上传 YouTube API 的脚本（由用户亲自审片后在 YouTube Studio 上传，确保标题、封面、自动配音开关与社区合规完全可控）。
- 不重做现有 `produce_episode.py` 的深度源码单集模式（两者共存，互不干扰）。

### Anti-Goals（绝不能踩的红线）
- **严禁触发 YouTube「重复使用内容（Reused Content）」拒审**：不做无解说纯搬运混剪；每条片段必须包含原创通俗口播点评、统一视觉包装（编号/标题/模型/开源角标/章节条）和显著原作者署名（`Creator: @handle`）。
- **严禁硬烧录英文字幕进视频画面**：为配合 YouTube 自动配音（Auto-Dubbing）服务全球 40 语种观众，默认导出外挂 `.srt` 软字幕供 YouTube 原生 CC 自动翻译，不在视频画面上焊死英文字幕。
- **严禁影响现有 `xiayxi.com` 稳定性与 AdSense 审核**：所有网站新增路径均为增量扩展，不改动既有 URL、不删 `CNAME` / `ads.txt` / 验证文件、不把大体积 MP4 放进 Git 仓库。

---

## 3. 备选方案对比（Approaches）

| 方案 | 核心做法 | 优点 | 权衡 | 结论 |
|---|---|---|---|---|
| **方案 1（已选）** | 网站合集导流页 + `AI 创意实验` 分区 + `video_studio` 速览模式一体化 | 导流转化率最高；建好后每期 9 分钟成片 + 导流页仅需约半小时，可周更 2～3 期 | 首次搭建需投入少量开发工作 | **采用** |
| 方案 2 | 仅改 `video_studio` 出样片，简介直接链到 `/en/` 首页 | 最快出第一条片 | 观众在 780+ 款里找不到视频对应游戏，导流转化大打折扣 | 放弃 |
| 方案 3 | 脚本出素材包 + 剪映/达芬奇纯手工精剪 | 画面细节上限最高 | 每期需人工剪辑 2～3 小时，难以长期高频更新 | 放弃 |

---

## 4. 详细设计

### 4.1 网站侧改造（`xiayxi.com`）

#### A. 泛 AI 创意分类与 `kind` 区分
- 在 `scripts/build_site.py` 的 `GENRE_META` 与 `scripts/i18n_en.py` 的 `GENRE_EN` 中新增：
  - `'AI 创意实验'` ↔ `'AI Demos & Experiments'`（图标 `🧪`）
- 数据字段向后兼容：游戏条目新增可选字段 `"kind": "game" | "demo"`（缺省为 `"game"`，现有 783 条数据零迁移成本）。
  - `kind === "demo"` 时：卡片主按钮显示 `↗ 查看作品 / ↗ Watch Demo` 而非 `▶ 试玩 / ▶ Play`，避免误导；主站默认首页统计聚焦可玩游戏与创意总数，点击 `🧪 AI 创意实验` 标签即可专项浏览。

#### B. 双语 YouTube 节目合集导流页（`data/collections.json`）
- 新增受版本管理的数据文件 `data/collections.json`（加入 `SAFE_GIT_STAGE_PATHS`，确保每晚 21:30 定时更新自动保留与重建）。
- 结构示例：
  ```json
  [
    {
      "slug": "ep01",
      "published_at": "2026-12-31",
      "youtube_url": "",
      "title_en": "18 Crazy Playable Browser Games Built With AI",
      "title_zh": "第 1 期：18 款用 AI 写出的逆天浏览器可玩游戏",
      "lead_en": "Every playable browser game and open-source repo featured in Episode 1 — click any card to play instantly.",
      "lead_zh": "本期 YouTube 视频中出现的全部 18 款浏览器可玩游戏与开源地址汇总，点击即可直接试玩。",
      "items": [
        { "num": 1, "timestamp": "00:00", "game_id": "breakwater", "highlight_en": "Realistic FPS generated in 18 minutes.", "highlight_zh": "18 分钟生成的写实 FPS。" }
      ]
    }
  ]
  ```
- 由 `scripts/build_seo_pages.py` 自动生成：
  - 列表页：`docs/en/collections/index.html`、`docs/collections/index.html`（顶部导航与页脚新增 **`📺 Video Picks` / `📺 视频合集`** 入口）
  - 单期页：`docs/en/collections/<slug>.html`、`docs/collections/<slug>.html`
- **单期页布局草图**：
  ```
  [ Topbar: AI Game Atlas | All Games | Source Guides | Video Picks | 🌐 中文 ]
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ Home / Video Picks / Episode 01                                         │
  │ 18 Crazy Playable Browser Games Built With AI                           │
  │ [Optional YouTube Embed once published]  [Count: 18 Games · 4 Open-Src] │
  ├─────────────────────────────────────────────────────────────────────────┤
  │  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────┐  │
  │  │ #01 · 00:00  [OSS]  │  │ #02 · 00:31         │  │ #03 · 01:02     │  │
  │  │  [Autoplay MP4]     │  │  [Autoplay MP4]     │  │  [Autoplay MP4] │  │
  │  │ Breakwater          │  │ Aftershock          │  │ Worm Rider      │  │
  │  │ [▶ Play] [</> Code] │  │ [▶ Play] [↗ Post]   │  │ [▶ Play] [Code] │  │
  │  └─────────────────────┘  └─────────────────────┘  └─────────────────┘  │
  ├─────────────────────────────────────────────────────────────────────────┤
  │ More Playable AI Games You'll Love (6 curated cards)  [Browse All 780+] │
  └─────────────────────────────────────────────────────────────────────────┘
  ```
- 全套合集页均带 `canonical`、双向 `hreflang`、Google AdSense 脚本，并自动写入 `docs/sitemap.xml`。

### 4.2 视频工厂改造（`video_studio/`）

在 `video_studio/` 新增轻量模块化脚本（不破坏原有 `produce_episode.py`）：
1. **`video_studio/audition_en_voices.py`**：基于现有本地 `Qwen3-TTS-12Hz-1.7B-CustomVoice` 生成 3 条 10 秒自然美式英语样音（`ryan`、`aiden`、`serena`），供用户在出第 1 期前选定频道固定声线。
2. **`video_studio/render_showcase_overlays.py`**：用 Playwright 生成 1920×1080 透明 PNG 视觉包装层与 16:9 高点击封面（`cover_16x9.png`）：
   - 左上角卡片角标：`#01 / 18` + 游戏名 + 模型徽章 + 开源标识
   - 右下角原作者署名：`Creator: @handle`
   - 底部极细章节进度条
   - 仅在 **片头 5 秒 / 中段 4:30 / 片尾 8 秒** 出现克制的导流提示条：`Play all 18 games → xiayxi.com/en/collections/ep01`
3. **`video_studio/produce_showcase.py`**：
   - 自动下载并缓存当期 15～20 个条目的 1080p 原片（优先 `video_url`，失效自动回退 `docs/assets/media/{id}.mp4`）；非 16:9 画面自动叠加柔和模糊背景铺满，杜绝黑边。
   - 逐条合成英文口播（支持 `--also-zh-dub` 可选附带输出一条普通话配音轨 `audio_zh.wav`），按语音实际时长 + 0.5s 呼吸转场自动剪辑拼接，确保全片落在 **8:30～9:30** 黄金区间。
   - 自动叠加轻量 upbeat BGM（侧链闪避，响度 `-14 LUFS` / 峰值 `-1.2 dBFS`）。
   - 自动产出：
     - `epXX_showcase_1080p.mp4`（YouTube 上传母带）
     - `epXX_preview.mp4`（若母带 > 200 MB，额外压一份 < 190 MB 供在 Antigravity 内直接预览）
     - `epXX_en.srt`（外挂英文字幕，不硬烧进画面）
     - `cover_16x9.png`（高对比度 16:9 封面）
     - `youtube_publish_pack.md`（3 套高点击英文标题、精确到秒的 `00:00 - ...` YouTube 章节表、含导流链接的英文简介、置顶评论话术与标签）
4. **`video_studio/sync_collection.py`**：读取某期节目配置 + 实测时间轴（`timeline.json`），一键写入/更新 `data/collections.json` 并调用 `build_site` 重建中英双语合集页与 `sitemap.xml`。

### 4.3 第 1 期样片推荐选题（`ep01`）
- **主标题建议**：`18 Insane Playable Browser Games Built With AI (Play Now)`
- **片源策略**：全部从现有 `data/games.json` 702 条 1080p 原片库中精选高点赞 + 强视觉冲击 + 跨模型代表作（涵盖 `Breakwater`、`Aftershock`、`Worm Rider`、`Tailfin`、`Blockworld HDR`、`Starry Nightrider`、`The Little Prince`、`Saltline`、`BLACK RAIN`、`Paintfield`、`Muterin Jakarta`、`usaciv` 等），确保 **100% 实机 1080p、100% 浏览器可玩、含多款开源源码**。

---

## 5. 默认决策与留给实现阶段的事项

以下为本次先替你做好的默认工程拍板（如有不同想法请直接指出）：
- **频道默认标识名**：`AI Game Atlas`（与网站品牌一致，可在节目配置 JSON 中随时改为其他频道名）。
- **字幕策略**：默认外挂 `.srt` 软字幕，不硬烧进画面，完美兼容 YouTube 40 语种自动配音。
- **单期默认条数与节奏**：18 个作品 × 28～32 秒 ≈ 8 分 40 秒～9 分 20 秒（稳过 8 分钟中插广告线）。
- **先试听再出片**：实现完工具后，先在 RTX 4090 上出 3 条 10 秒英文样音让你挑声音，确认声音后再一键渲染第 1 期全片与上线 `/en/collections/ep01.html`。
