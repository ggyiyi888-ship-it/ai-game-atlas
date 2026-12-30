from __future__ import annotations

import random
import re
import sys
import urllib.parse
from typing import Any, Callable

from scripts.common import extract_github_repo, extract_tweet_id, normalize_url

AUTH_URL_TOKENS = ("/i/flow/login", "/login", "/account/access")
AUTH_TEXT_TOKENS = (
    "sign in to x",
    "log in to x",
    "don't miss what's happening",
    "create account",
    "登录 x",
    "登录到 x",
)
CHALLENGE_TEXT_TOKENS = (
    "verify you are human",
    "arkose",
    "are you a robot",
    "something went wrong. try reloading",
    "rate limit exceeded",
    "unusual login activity",
    "cloudflare",
    "captcha",
)
PROMPT_HINTS = (
    "prompt",
    "提示词",
    "how i built",
    "how i made",
    "one-shot",
    "one shot",
    "workflow",
    "shader",
    "three.js",
    "threejs",
    "webgl",
    "canvas",
    "open source",
    "source code",
    "开源",
)
URL_REGEX = re.compile(r"https?://[^\s<>'\"`)\]]+")


def detect_x_block_reason(page_url: str, body_text: str) -> str | None:
    url_low = (page_url or "").lower()
    text_low = (body_text or "").lower()
    if any(tok in url_low for tok in AUTH_URL_TOKENS):
        return "auth_required"
    if any(tok in text_low for tok in CHALLENGE_TEXT_TOKENS):
        return "challenge_blocked"
    # Auth wall text only counts when there's no real tweet feed / sign-in modal dominates
    if any(tok in text_low for tok in AUTH_TEXT_TOKENS) and len(text_low.strip()) < 800:
        return "auth_required"
    return None


def _host_matches(host: str, domains: list[str]) -> bool:
    h = (host or "").lower()
    return any(h == d.lower() or h.endswith("." + d.lower()) for d in domains)


def _extract_urls(text: str, explicit_links: list[str] | None = None) -> list[str]:
    found: list[str] = []
    for link in explicit_links or []:
        norm = normalize_url(link)
        if norm and norm not in found:
            found.append(norm)
    for m in URL_REGEX.findall(text or ""):
        norm = normalize_url(m.rstrip(".,;:!?"))
        if norm and norm not in found:
            found.append(norm)
    return found


def parse_thread_links(
    main_tweet: dict[str, Any],
    replies: list[dict[str, Any]],
    hosting_domains: list[str],
    blocked_domains: list[str],
) -> dict[str, Any]:
    main_author = str(main_tweet.get("author") or "").lstrip("@").lower()
    self_posts = [main_tweet]
    for r in replies or []:
        r_author = str(r.get("author") or "").lstrip("@").lower()
        if main_author and r_author == main_author:
            self_posts.append(r)

    all_urls: list[str] = []
    texts: list[str] = []
    for post in self_posts:
        txt = str(post.get("text") or "").strip()
        if txt:
            texts.append(txt)
        for u in _extract_urls(txt, post.get("links")):
            if u not in all_urls:
                all_urls.append(u)

    repo_url: str | None = None
    preferred_play: list[str] = []
    fallback_play: list[str] = []
    extra_links: list[str] = []

    for u in all_urls:
        repo = extract_github_repo(u)
        if repo:
            if not repo_url:
                repo_url = repo
            else:
                extra_links.append(repo)
            continue
        host = urllib.parse.urlparse(u).netloc.lower()
        if _host_matches(host, blocked_domains):
            continue
        if _host_matches(host, hosting_domains):
            preferred_play.append(u)
        else:
            fallback_play.append(u)

    play_url = ""
    if preferred_play:
        play_url = preferred_play[0]
        extra_links.extend(preferred_play[1:] + fallback_play)
    elif fallback_play:
        play_url = fallback_play[0]
        extra_links.extend(fallback_play[1:])

    combined_text = "\n".join(texts)
    prompt_lines = [t for t in texts if any(h in t.lower() for h in PROMPT_HINTS)]

    return {
        "play_url": play_url,
        "repo_url": repo_url,
        "extra_links": list(dict.fromkeys(extra_links)),
        "combined_text": combined_text,
        "prompt_text": "\n".join(prompt_lines),
    }


def _parse_like_count(raw: str) -> int:
    s = (raw or "").strip().replace(",", "").upper()
    if not s:
        return 0
    m = re.match(r"^(\d+(?:\.\d+)?)([KMB])?$", s)
    if not m:
        digits = re.search(r"\d+", s)
        return int(digits.group(0)) if digits else 0
    val = float(m.group(1))
    mult = {"K": 1000, "M": 1_000_000, "B": 1_000_000_000}.get(m.group(2) or "", 1)
    return int(val * mult)


def _scrape_articles_on_page(page: Any) -> list[dict[str, Any]]:
    js = r"""() => {
      const arts = Array.from(document.querySelectorAll('article[data-testid="tweet"]'));
      return arts.map(art => {
        const statusLink = art.querySelector('a[href*="/status/"]');
        const postUrl = statusLink ? statusLink.href : '';
        const timeEl = art.querySelector('time');
        const postedAt = timeEl ? (timeEl.getAttribute('datetime') || '').slice(0, 10) : '';
        let author = '';
        if (postUrl) {
          const m = postUrl.match(/x\.com\/([^/]+)\/status\//i);
          if (m) author = m[1];
        }
        const textEl = art.querySelector('[data-testid="tweetText"]');
        const text = textEl ? textEl.innerText : '';
        const links = [];
        art.querySelectorAll('a[href]').forEach(a => {
          const href = a.href || '';
          const txt = (a.innerText || '').trim();
          if (txt.startsWith('http://') || txt.startsWith('https://')) {
            links.push(txt.replace(/…$/, ''));
          } else if (href && !href.includes('x.com/') && !href.includes('twitter.com/')) {
            links.push(href);
          } else if (href.includes('t.co/')) {
            const title = a.getAttribute('title') || '';
            if (title.startsWith('http')) links.push(title);
          }
        });
        const likeBtn = art.querySelector('[data-testid="like"], [data-testid="unlike"]');
        const likeText = likeBtn ? (likeBtn.getAttribute('aria-label') || likeBtn.innerText || '') : '';
        const hasVideo = Boolean(art.querySelector('video, [data-testid="videoPlayer"]'));
        return { post_url: postUrl, author, text, links, like_text: likeText, posted_at: postedAt, has_video: hasVideo };
      });
    }"""
    try:
        rows = page.evaluate(js)
        return rows if isinstance(rows, list) else []
    except Exception:
        return []


def _extract_likes_from_aria(like_text: str) -> int:
    m = re.search(r"(\d+(?:[.,]\d+)?[KMB]?)", like_text or "", re.I)
    return _parse_like_count(m.group(1)) if m else 0


def _title_from_text(text: str, fallback: str) -> str:
    first_line = (text or "").strip().splitlines()[0] if (text or "").strip() else ""
    cleaned = URL_REGEX.sub("", first_line).strip(" -–—:|")
    if len(cleaned) > 80:
        cleaned = cleaned[:77].rstrip() + "..."
    return cleaned or fallback


def collect_x_candidates(
    sources_cfg: dict[str, Any],
    queries_cfg: dict[str, Any],
    creators: list[str],
    max_queries: int = 8,
    max_creators: int = 12,
    playwright_factory: Callable[[], Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cdp_url = str(sources_cfg.get("cdp_url") or "http://127.0.0.1:9222")
    hosting_domains = list(sources_cfg.get("hosting_domains") or [])
    blocked_domains = list(sources_cfg.get("blocked_domains") or [])
    x_queries = list(queries_cfg.get("x_queries") or [])[:max_queries]
    creator_list = [c.lstrip("@").strip() for c in (creators or []) if c.strip()][:max_creators]

    report: dict[str, Any] = {
        "status": "ok",
        "message": "",
        "queries_run": 0,
        "creators_checked": 0,
        "found": 0,
    }

    if playwright_factory is None:
        from playwright.sync_api import sync_playwright

        playwright_factory = sync_playwright

    collected: list[dict[str, Any]] = []
    seen_tweet_ids: set[str] = set()

    try:
        with playwright_factory() as pw:
            try:
                browser = pw.chromium.connect_over_cdp(cdp_url, timeout=5000)
            except Exception as exc:
                report["status"] = "cdp_unreachable"
                report["message"] = f"无法连接 Brave CDP ({cdp_url}): {exc}"
                return [], report

            contexts = getattr(browser, "contexts", None) or []
            if not contexts:
                report["status"] = "cdp_unreachable"
                report["message"] = "Brave CDP 已连接但未找到可用浏览器上下文"
                return [], report

            page = contexts[0].new_page()
            try:
                raw_tweets: list[dict[str, Any]] = []

                # 1. Multi-language keyword search (Latest tab)
                for q in x_queries:
                    report["queries_run"] += 1
                    print(f"[x] query {report['queries_run']}/{len(x_queries)}: {q[:50]}", file=sys.stderr, flush=True)
                    search_url = f"https://x.com/search?q={urllib.parse.quote(q)}&src=typed_query&f=live"
                    page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(random.randint(2000, 3200))
                    body = ""
                    try:
                        body = page.inner_text("body")[:2000]
                    except Exception:
                        pass
                    block = detect_x_block_reason(page.url, body)
                    if block:
                        report["status"] = block
                        report["message"] = f"X 返回 {block}，已立即中止 X 通道（不重试绕过）"
                        return [], report

                    for item in _scrape_articles_on_page(page):
                        tid = extract_tweet_id(item.get("post_url"))
                        if tid and tid not in seen_tweet_ids:
                            seen_tweet_ids.add(tid)
                            item["source_channel"] = "x_search"
                            raw_tweets.append(item)

                # 2. Tracked creators recent posts
                for handle in creator_list:
                    report["creators_checked"] += 1
                    print(f"[x] creator {report['creators_checked']}/{len(creator_list)}: @{handle}", file=sys.stderr, flush=True)
                    profile_url = f"https://x.com/{urllib.parse.quote(handle)}"
                    page.goto(profile_url, wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(random.randint(1800, 2800))
                    body = ""
                    try:
                        body = page.inner_text("body")[:2000]
                    except Exception:
                        pass
                    block = detect_x_block_reason(page.url, body)
                    if block:
                        report["status"] = block
                        report["message"] = f"X 创作者巡检遇到 {block}，已停止 X 通道"
                        break

                    for item in _scrape_articles_on_page(page)[:6]:
                        if (item.get("author") or "").lower() != handle.lower():
                            continue
                        tid = extract_tweet_id(item.get("post_url"))
                        if tid and tid not in seen_tweet_ids:
                            seen_tweet_ids.add(tid)
                            item["source_channel"] = "x_creator"
                            raw_tweets.append(item)

                # 3. Expand self-reply threads for promising tweets missing direct play_url
                thread_expansions = 0
                for tw in raw_tweets:
                    parsed = parse_thread_links(tw, [], hosting_domains, blocked_domains)
                    likes = _extract_likes_from_aria(tw.get("like_text", ""))
                    needs_thread = (not parsed["play_url"] or not parsed["repo_url"]) and (
                        tw.get("has_video") or likes >= 15
                    )
                    if needs_thread and thread_expansions < 12 and report["status"] == "ok":
                        thread_expansions += 1
                        try:
                            page.goto(tw["post_url"], wait_until="domcontentloaded", timeout=20000)
                            page.wait_for_timeout(random.randint(1600, 2500))
                            body = page.inner_text("body")[:1500]
                            block = detect_x_block_reason(page.url, body)
                            if block:
                                report["status"] = block
                                report["message"] = f"展开自回复遇到 {block}，停止继续展开"
                                break
                            thread_arts = _scrape_articles_on_page(page)
                            parsed = parse_thread_links(tw, thread_arts[1:], hosting_domains, blocked_domains)
                        except Exception:
                            pass

                    if not parsed["play_url"]:
                        continue
                    author_clean = str(tw.get("author") or "").lstrip("@").strip()
                    collected.append(
                        {
                            "title": _title_from_text(tw.get("text", ""), parsed["play_url"]),
                            "title_zh": "",
                            "play_url": parsed["play_url"],
                            "repo_url": parsed["repo_url"],
                            "post_url": normalize_url(tw.get("post_url")),
                            "author": f"@{author_clean}" if author_clean else "",
                            "author_url": f"https://x.com/{author_clean}" if author_clean else "",
                            "raw_text": parsed["combined_text"],
                            "readme_excerpt": "",
                            "video_url": normalize_url(tw.get("post_url")) if tw.get("has_video") else "",
                            "likes": likes,
                            "stars": 0,
                            "posted_at": tw.get("posted_at") or "",
                            "source_channel": tw.get("source_channel", "x_search"),
                            "extra_links": parsed["extra_links"],
                            "models_hint": [],
                        }
                    )
            finally:
                try:
                    page.close()
                except Exception:
                    pass
    except Exception as exc:
        report["status"] = "error"
        report["message"] = f"X 采集异常: {exc}"

    report["found"] = len(collected)
    return collected, report
