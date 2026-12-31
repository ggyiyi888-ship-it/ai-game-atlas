# YouTube AI Showcase Channel × xiayxi.com Funnel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (Native / inline execution recommended to avoid 4x custom-agent overhead and share tight interface context across site + video modules). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the end-to-end YouTube 15–20 item AI showcase channel production pipeline (`video_studio/`) integrated with bilingual episode collection landing pages (`/en/collections/<slug>.html` & `/collections/<slug>.html`) and an `AI Demos & Experiments` category on `https://xiayxi.com`.

**Architecture:** Extend `ai-game-atlas`'s static site builder (`scripts/build_site.py`, `scripts/build_seo_pages.py`, `scripts/i18n_en.py`, `scripts/daily_pipeline.py`) to render bilingual YouTube episode collection landing pages from `data/collections.json` and support `kind: "game" | "demo"` entries under a new `AI 创意实验 / AI Demos & Experiments` genre. In parallel, add a modular showcase producer inside `video_studio/` (`audition_en_voices.py`, `render_showcase_overlays.py`, `produce_showcase.py`, `sync_collection.py`) reusing the local RTX 4090 `Qwen3-TTS 1.7B` weights, Playwright, and FFmpeg to render 8–10 min 1080p showcase videos with soft `.srt` subtitles, 16:9 covers, YouTube publish packs, and one-command collection sync.

**Tech Stack:** Python 3.10+ (site builder & tests), Python 3.12 CUDA venv at `video_studio/.venv` (`torch 2.7.1+cu128`, `qwen-tts`, `soundfile`, `playwright`, `ffmpeg`/`ffprobe`), HTML/CSS/Vanilla JS static GitHub Pages.

**Spec:** `d:\claude wx\ai-game-atlas\specs\2026-12-31-youtube-showcase-funnel-design.md`

## Global Constraints

- Preserve all existing Chinese & English URLs on `https://xiayxi.com/`, `docs/CNAME`, `docs/ads.txt`, `docs/googleb99b62ce83ffcda8.html`, and AdSense `ca-pub-1175815813540648` tags across all new pages.
- Every HTML file under `docs/` must use relative paths only (no leading `/` in `href`, `src`, or `fetch`).
- Every English page under `docs/en/` must have zero leaked CJK characters outside the `🌐 中文` language switcher.
- Do NOT hardcode burnt-in English subtitles onto showcase video pixels (keep video clean for YouTube 40-language Auto-Dubbing; export soft `.srt`).
- Keep `video_studio/output/`, `video_studio/cache/`, and `video_studio/auditions/` gitignored; never commit large MP4s to GitHub Pages.
- If a showcase master MP4 exceeds 200 MB, automatically also generate an Antigravity-playable preview MP4 under 190 MB.
- Before rendering Episode 1 full video, generate 3 short (~10s) English voice auditions (`ryan`, `aiden`, `serena`) for the user to choose the channel's permanent voice.

## Review Focus

1. **Missing or expired upstream `video_url` during showcase media fetch**: `produce_showcase.py` must gracefully fall back to the verified local `docs/assets/media/{game_id}.mp4` clip (looping cleanly if shorter than narration) instead of crashing or emitting a black screen.
2. **Portrait or non-16:9 source clips in showcase assembly**: `build_showcase_video_filter()` must scale and pad non-16:9 footage onto a blurred 1920×1080 background fill so there are never raw black pillarboxes.
3. **Collection referencing a removed/offline `game_id` or standalone external demo**: `build_seo_and_compliance_pages()` must skip broken/missing `game_id` references cleanly (or render inline item metadata when `play_url` is provided directly) without crashing `build_site()`.
4. **Nightly `daily_pipeline.py` runs preserving `data/collections.json`**: `SAFE_GIT_STAGE_PATHS` must include `data/collections.json`, and `build_site()` must load `collections.json` automatically so nightly runs never erase `/collections/` or `/en/collections/` pages or drop them from `sitemap.xml`.
5. **Non-interactive `kind: "demo"` entries vs playable games**: `demo` cards must show `↗ Watch Demo` / `↗ 查看作品` instead of misleading `▶ Play` / `▶ 试玩`, while keeping all 783 existing entries defaulting to `"game"` with zero schema breakage.

---

### Task 1: Add `AI Demos & Experiments` Category, `kind` Support, and Bilingual YouTube Collection Pages on `xiayxi.com`

**Files:**
- Modify: `scripts/i18n_en.py`
- Modify: `scripts/build_site.py`
- Modify: `scripts/build_seo_pages.py`
- Modify: `scripts/daily_pipeline.py`
- Create: `data/collections.json` (initialized cleanly as `[]` until Episode 1 syncs)
- Create: `tests/test_collections.py`

**Interfaces:**
- Consumes: `data/games.json`, `data/collections.json`, `scripts/i18n_en.py` helpers.
- Produces:
  - `GENRE_EN["AI 创意实验"] = "AI Demos & Experiments"` in `scripts/i18n_en.py`.
  - `build_site(..., collections_path: Path | None = None)` returning `collection_count` in its stats dict.
  - `build_seo_and_compliance_pages(..., collections_path: Path | None = None)` generating `docs/collections/index.html`, `docs/en/collections/index.html`, `docs/collections/<slug>.html`, `docs/en/collections/<slug>.html`, all linked in nav/footer and included in `docs/sitemap.xml` with bidirectional `hreflang`.
  - `SAFE_GIT_STAGE_PATHS` in `scripts/daily_pipeline.py` including `"data/collections.json"`.

- [ ] **Step 1: Write failing unit tests in `tests/test_collections.py`**

Cover:
1. `test_safe_git_stage_paths_includes_collections` — asserts `"data/collections.json"` in `SAFE_GIT_STAGE_PATHS`.
2. `test_demo_kind_and_ai_demos_genre_render_correctly` — passes one `kind: "game"` and one `kind: "demo"` (`genre: "AI 创意实验"`) into `build_site()`; asserts `docs/data/games.json` keeps `kind`, `docs/app.js` renders demo action labels (`Watch Demo` / `查看作品`) and `AI Demos & Experiments`, and all existing games default to `"game"`.
3. `test_bilingual_collections_pages_hreflang_sitemap_and_missing_id_resilience` — creates a temp `data/collections.json` with `ep01` referencing 1 valid `game_id`, 1 missing `game_id` (gracefully skipped), and 1 inline standalone demo item; runs `build_site(..., collections_path=...)`; asserts:
   - `docs/collections/index.html`, `docs/en/collections/index.html`, `docs/collections/ep01.html`, `docs/en/collections/ep01.html` all exist;
   - relative paths only (no leading `/`) and `ca-pub-1175815813540648` present on all 4 files;
   - `docs/en/collections/ep01.html` and `docs/en/collections/index.html` have zero CJK characters (excluding `🌐 中文`);
   - numbered `#01` and timestamp `00:00` appear on both ZH & EN collection pages;
   - `docs/sitemap.xml` contains both `https://xiayxi.com/collections/ep01.html` and `https://xiayxi.com/en/collections/ep01.html` with `hreflang` links;
   - top nav on `index.html` and `en/index.html` links to `./collections/index.html`.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_collections -v`
Expected: FAIL (missing `collections_path` parameter / missing `data/collections.json` in `SAFE_GIT_STAGE_PATHS`).

- [ ] **Step 3: Implement category, `kind` handling, and bilingual collections renderer**

1. Add `"AI 创意实验": "AI Demos & Experiments"` to `GENRE_EN` in `scripts/i18n_en.py`.
2. In `scripts/build_site.py`:
   - Add `'AI 创意实验': { icon: '🧪', order: 8, en: 'AI Demos & Experiments' }` (shifting `'其他'` to `order: 9`) in `APP_JS`.
   - Include `"kind"` in `public_fields` (defaulting to `"game"`).
   - In `APP_JS` `renderCard` and `openModal`, render `UI.btnWatch` (`↗ Watch Demo` / `↗ 查看作品`) when `g.kind === 'demo'` instead of `▶ Play` / `▶ 试玩`.
   - Add top-nav & footer link `./collections/index.html` (`📺 Video Picks` / `📺 视频合集`) in `_render_index_html`.
   - Accept optional `collections_path: Path | None = None` in `build_site()` and forward to `build_seo_and_compliance_pages()`.
3. In `scripts/build_seo_pages.py`:
   - Add `collections_href` parameter to `_page_shell()` (linking top nav & footer to collections hub).
   - Implement `load_collections(collections_path)` and `_render_collection_page(col, games_by_id, all_games, updated_date, repo_url, lang)` rendering numbered `#01` cards with timestamp badges, autoplay `<video>` previews, Play/Watch/Code/Post buttons, optional YouTube embed iframe if `youtube_url` is set, and a 6-card "More Playable AI Games" discovery grid.
   - Generate `docs/collections/index.html`, `docs/en/collections/index.html`, and per-slug ZH/EN pages, appending every `(zh_path, en_path)` pair to `sitemap.xml`.
4. Add `"data/collections.json"` to `SAFE_GIT_STAGE_PATHS` in `scripts/daily_pipeline.py` and create empty `data/collections.json` (`[]`).

- [ ] **Step 4: Run full project test suite**

Run: `python -m unittest discover -s tests -v`
Expected: ALL tests pass (including new `tests/test_collections.py` and all existing 42 tests).

- [ ] **Step 5: Commit**

Commit `scripts/i18n_en.py`, `scripts/build_site.py`, `scripts/build_seo_pages.py`, `scripts/daily_pipeline.py`, `data/collections.json`, `tests/test_collections.py`.

---

### Task 2: English Voice Audition Tool (`video_studio/audition_en_voices.py`)

**Files:**
- Create: `video_studio/audition_en_voices.py`

**Interfaces:**
- Consumes: Cached `video_studio/cache/models/Qwen3-TTS-12Hz-1.7B-CustomVoice` and `polish_studio_voice()` pattern from `video_studio/audition_qwen3.py`.
- Produces: 3 polished 10-second conversational English MP3 samples in `video_studio/auditions/en_channel/` (`01_en_ryan_casual.mp3`, `02_en_aiden_crisp.mp3`, `03_en_serena_host.mp3`) + `manifest.json`.

- [ ] **Step 1: Write `video_studio/audition_en_voices.py`**

Synthesize a realistic 3-sentence English hook matching `JavaScript King`'s casual storytelling tone (`"What if you could play a realistic 3D shooter built by AI in just 18 minutes? Today I'm showing you 18 crazy browser games people are building right now. Best part — every single link is waiting on one page in the description so you can play them yourself."`) across `Ryan`, `Aiden`, and `Serena` (`language="English"`), studio-polished to `-16 LUFS` and exported as MP3s.

- [ ] **Step 2: Run audition generator on RTX 4090 and verify output files exist & are audible**

Run: `video_studio\.venv\Scripts\python.exe video_studio/audition_en_voices.py`
Expected: Exit 0, 3 MP3 files > 80 KB each in `video_studio/auditions/en_channel/`, durations ~9–12s verified via `ffprobe`.

- [ ] **Step 3: Commit**

Commit `video_studio/audition_en_voices.py`.

---

### Task 3: Showcase Video Core, Overlay Renderer, Producer & Collection Sync (`video_studio/`)

**Files:**
- Create: `video_studio/showcase_core.py`
- Create: `video_studio/render_showcase_overlays.py`
- Create: `video_studio/produce_showcase.py`
- Create: `video_studio/sync_collection.py`
- Create: `video_studio/tests/test_showcase_core.py`

**Interfaces:**
- `showcase_core.py` produces:
  - `build_showcase_video_filter(src_w: int, src_h: int, duration: float, has_overlay: bool) -> str`: FFmpeg filtergraph that fills non-16:9 sources onto a blurred 1920×1080 canvas (never black pillarboxes) and normalizes 16:9 clips cleanly to 1920×1080@30fps.
  - `resolve_item_media_source(item: dict, games_by_id: dict, docs_dir: Path, cache_dir: Path, downloader=...) -> Path`: downloads `video_url` if reachable, else falls back cleanly to `docs/assets/media/{id}.mp4` (raises clear error only if neither exists).
  - `build_showcase_publish_pack(ep: dict, timelines: list[dict], collection_url: str) -> str`: builds YouTube publish pack with 3 title variants, `00:00 - ...` chapters, SEO description, pinned comment CTA, and tags.
  - `build_collection_entry(ep: dict, timelines: list[dict]) -> dict`: converts showcase config + exact measured chapter start timestamps into a `data/collections.json` entry.
- `render_showcase_overlays.py` produces:
  - `render_all_overlays(ep: dict, out_dir: Path, cover_path: Path) -> dict[str, Path]`: renders transparent 1920×1080 PNG overlays (top-left `#01 / 18` + title + model + OSS badge, bottom-right `Creator: @handle`, bottom thin progress bar, plus subtle CTA banner ONLY on intro/midpoint/outro items) and high-CTR `cover_16x9.png`.
- `produce_showcase.py` produces:
  - CLI `produce_showcase.py <episode.json> [--voice ryan|aiden|serena] [--speed 1.06] [--also-zh-dub] [--export-shorts N]`: synthesizes hash-cached English Qwen3-TTS audio, renders full-screen 1080p clips with overlays, mixes upbeat BGM (`-14 LUFS`, `-1.2 dBFS`), outputs `final_1080p.mp4` (plus `<190 MB` preview MP4 if master > 200 MB), soft `subtitles_en.srt`, `cover_16x9.png`, `timeline.json`, and `youtube_publish_pack.md`.
  - When `--export-shorts N` is passed (e.g., `--export-shorts 5`), automatically reuses the already-synthesized per-item voice WAVs and 1080p clips to export `N` vertical **9:16 (`1080x1920`) TikTok / YouTube Shorts MP4s** (`shorts/01_<id>.mp4` ..) with blurred vertical backdrop, top hook title card, bold captions, and `Play free → xiayxi.com/en` CTA (zero extra TTS cost!).
- `sync_collection.py` produces:
  - CLI `sync_collection.py <episode.json> <timeline.json> [--build] [--push]`: merges collection entry into `data/collections.json` and rebuilds bilingual site + `sitemap.xml`.

- [ ] **Step 1: Write failing unit tests in `video_studio/tests/test_showcase_core.py`**

Cover:
1. `test_portrait_source_uses_blur_fill_not_black_bars` — calls `build_showcase_video_filter(720, 1280, 28.0, has_overlay=True)` and asserts `gblur` + `overlay=(W-w)/2:(H-h)/2` are present (not raw black `pad`).
2. `test_media_source_falls_back_to_local_preview_when_remote_fails` — injects failing `downloader` and asserts `resolve_item_media_source()` returns local `docs/assets/media/g1.mp4`.
3. `test_publish_pack_and_collection_entry_sync_timestamps` — feeds 3 mock timelines (`0.0s`, `28.4s`, `59.1s`) and asserts YouTube chapters start at `00:00`, `00:28`, `00:59`, CTA URL `https://xiayxi.com/en/collections/ep01.html` appears, and `build_collection_entry()` populates matching `#01`..`#03` items.
4. `test_cta_overlay_appears_only_on_intro_mid_outro` — asserts `should_show_cta(idx, total)` is `True` only for `idx == 0`, `idx == total // 2`, and `idx == total - 1`.
5. `test_vertical_short_filter_outputs_1080x1920_with_blur_backdrop` — calls `build_vertical_short_filter(duration=28.0, has_overlay=True)` and asserts `1080:1920`, `gblur`, and centered foreground overlay are present.

- [ ] **Step 2: Run video_studio unit tests to verify RED**

Run: `python -m unittest discover -s video_studio/tests -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'video_studio.showcase_core'`).

- [ ] **Step 3: Implement `showcase_core.py`, `render_showcase_overlays.py`, `produce_showcase.py`, and `sync_collection.py`**

Follow interfaces above cleanly, reusing `studio_core.generate_srt`, `polish_voice_wav`, `trim_audio_edges`, and `apply_tempo` rather than duplicating FFmpeg logic.

- [ ] **Step 4: Run ALL unit tests (root + `video_studio/tests`)**

Run: `python -m unittest discover -s tests -v; python -m unittest discover -s video_studio/tests -v`
Expected: ALL tests pass.

- [ ] **Step 5: Commit**

Commit `video_studio/showcase_core.py`, `video_studio/render_showcase_overlays.py`, `video_studio/produce_showcase.py`, `video_studio/sync_collection.py`, `video_studio/tests/test_showcase_core.py`.

---

### Task 4: Author Episode 1 Config (`ep01`), Audition Voices With User, Render Episode 1 & Publish Live `/en/collections/ep01.html`

**Files:**
- Create: `video_studio/showcase_ep01.json` (18 hand-picked verified playable 1080p games from `data/games.json` with conversational English hooks/commentary + Chinese highlights for the bilingual collection page)
- Update: `data/collections.json` (via `sync_collection.py`)
- Update: `docs/` (rebuilt bilingual site with live `/en/collections/ep01.html`, `/collections/ep01.html`, and updated `sitemap.xml`)

- [ ] **Step 1: Curate `video_studio/showcase_ep01.json` from top verified 1080p `video_url` games in `data/games.json`**

Pick 18 visually distinct, verified-live playable browser games across `GPT-6.3 Astra`, `Claude Opus 5.6`, `Claude Fable 5.2`, and `Claude Opus 5.5` (including open-source highlights `breakwater`, `worm-rider`, `tailfin-an-open-source-flight-sim-for-the-browse`, `paintfield`, `blockworld-hdr`, `passbound-sky`, plus top-viral hits `aftershock`, `saltline-first-person-shooter`, `starry-nightrider`, `the-little-prince-across-the-stars`, `muterin-jakarta`, `usaciv-the-united-states-as-a-strategy-game`, `black-rain-requiem`, `shuto-edenfall`, `emberwick-a-pixel-metroidvania`, `crosstown-open-world-new-york-early-preview`, `salmon-run`, `komorebi`). Write engaging, plain-English 25–30s scripts (~70–80 words per item, total ~1,350 words → ~9:00 runtime).

- [ ] **Step 2: Deliver the 3 English voice auditions (`01_en_ryan_casual.mp3`, `02_en_aiden_crisp.mp3`, `03_en_serena_host.mp3`) to the user for voice selection**

Wait for user pick before rendering the full 9-minute Episode 1 audio/video.

- [ ] **Step 3: Render Episode 1 full showcase (`produce_showcase.py`) + sync & deploy `xiayxi.com/en/collections/ep01.html` (`sync_collection.py --build --push`)**

Verify:
- Output video duration is between `8:15` and `10:00`, `1920x1080`, 30fps, `-14 ± 1 LUFS`, zero burnt-in English subtitles, soft `.srt` valid, `<200 MB` preview playable in Antigravity, contact sheet visually checked for zero black bars or text clipping.
- Live `https://xiayxi.com/en/collections/ep01.html` and `https://xiayxi.com/collections/ep01.html` return `HTTP 200`, zero CJK leakage on EN page, all 18 cards + Play/Source links work, and `sitemap.xml` lists both URLs.
