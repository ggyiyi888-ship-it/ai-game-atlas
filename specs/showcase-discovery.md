# 每日采集里的 YouTube 作品合集

第一次采集还会回查配置里的四条参考片，建立本地线索档案。原定时任务仍每天北京时间 21:30 运行。原命令 `python scripts/daily_pipeline.py --collect --max-candidates 55` 会同时检查 `config/showcase_channels.json` 中两个频道各自最近两条视频，按配置筛选主题，最多解析 80 条公开帖子。它只读简介、章节、公开帖子与署名信息，不下载视频，也不依赖本机 Brave 登录。当天 21:30 之后的新片要到下一轮才有机会被发现。

## 每次审选

1. 先读 `data/candidates.json` 里的 `showcase_report` 和 `showcase_review`。后者按试玩链接去重，保留来源视频、章节和原帖。此处均为待核验线索，不能原样加入发布批次。
2. 对照 `sources` 中的画面、游戏名称和原帖。区分片段发布者 `poster` 和实际作者 `author`。没有直链时，先看按章节或原帖识别出的游戏线索 showcase_follow_up。再从 `data/showcase_candidates.json` 中查 `demo_only` 的 `follow_up`，沿引用、作者主页和作品目录寻找入口。无法确认原作就保留线索。
3. 确认游戏能进入并互动、无需额外登录、预览对应原作，再核对作者署名、源码路径及许可证。作者提示词要有可核实的出处。把已确认项目整理成正常候选，与既有库、待审核记录和本轮常规候选去重后再统一审选。保留每日最多新增 15 款及原有审核和发布流程。

`data/showcase_candidates.json` 是本地线索档案，重复运行会按帖子和分镜、直链或章节合并并保存历史出处。`collected`、`pending`、`seen` 分别表示命中已收录记录、待审核记录和历史去重记录。它们不再进入本轮待查清单。常规 `candidates` 列表保持独立，`--auto-heuristic` 只读取该列表。

## 异常和复查

新帖优先。当天剩余额度会用于重试最多 8 条此前没能读取或暂缓读取的原帖，即使原视频已经离开频道最新列表。重试按上次检查时间从早到晚进行，总量仍不超过 80 条。查看每条记录的 `metadata` 即可区分已读、读取失败和待重试。待核验数量也包含尚未读到内容的原帖，不代表有这么多款游戏可玩。

网络异常时看 `showcase_report.status` 和日志告警。部分失败为 `partial`，已有线索会保留。子进程超时上限为 120 秒，失败为 `error`，保留上次成功档案并继续常规采集。使用 `--skip-x` 只跳过原来的 Brave 通道。手动复查单个视频可以运行以下只读采集命令，结果单独放在 `.tmp`。

```powershell
python -m scripts.collect_showcases --video x6FGEYNgBDY -o .tmp/showcase-review.json
python -m pytest -q tests/test_collect_showcases.py tests/test_showcase_integration.py
```
