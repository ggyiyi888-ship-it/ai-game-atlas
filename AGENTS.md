# AI Game Atlas 项目内容与工程规范

## 1. 新增游戏必须配套高质量「5 步提示词拆解教程」
凡后续新增到合集或重点收录的可试玩/代表性游戏，**不能只写一句笼统的练习提示词**，必须同步在 `data/deep_guides.json` 中补齐中英双语的 5 步深度拆解教程，标准对齐 `docs/guides/hypersomnia.html` 与 `docs/guides/brick-nyc.html`：
- **双语完整**：`zh` 与 `en` 均包含 `headline`、`lead`、`quick_start`、`sections`（>=3 节核心原理）、`takeaways`（>=3 条）、`file_map`（核心模块说明）、`build_steps`（固定 5 个递进步骤）、`pitfalls`（常见踩坑与排查）。
- **每步必含 5 要素**：
  1. `title`（本步小标题）
  2. `goal`（本步目标）
  3. `explanation`（白话原理说明）
  4. `prompt`（可直接复制发给 AI 的完整单步提示词，递进修改同一个 `index.html`）
  5. `verify`（可肉眼或手算验证的明确验收标准）
- **定制双语 SVG 原理图**：每步配套一张 `800x324` 深蓝主题原理图（`docs/assets/media/guides/<game_id>-{zh,en}-{1..5}.svg`），在 `build_steps` 中配置 `image` 与 `image_caption`（可参考 `scripts/grok5_guide_svgs.py`）。
- **合集页直达入口**：若作品出现在专题合集（如 `grok5_field.json`），同时补充 `"guide_id"` 字段，让卡片直接出现「5 步拆解教程 →」/「5-Step Guide →」按钮。

## 2. 构建与验收要求
- 英文页面（含英文 SVG）严格保证 **0 CJK 字符泄漏**（语言切换按钮「中文」除外）。
- 修改数据或构建脚本后，必须运行 `python scripts/build_site.py` 重新生成站点，并运行 `python -m unittest discover -s tests -p "test_*.py"` 确保全部测试通过。
