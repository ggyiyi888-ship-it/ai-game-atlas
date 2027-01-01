"""Collect public lead metadata only. Try python -m scripts.collect_showcases --recent 2.
Offline replay: --replay video_studio/output/grok5_showcase/sources
No browser, credentials, API key, link probing, media downloads or changes to the catalog.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import html
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET

import requests

if __package__:
    from .common import PROJECT_ROOT, extract_github_repo, extract_tweet_id, load_json, normalize_url, save_json
else:
    from common import PROJECT_ROOT, extract_github_repo, extract_tweet_id, load_json, normalize_url, save_json

YT = "https://www.youtube.com"
PROVIDERS = ("api.fxtwitter.com", "api.vxtwitter.com")
VID = r"[\w-]{11}"
X = re.compile(r"https?://(?:(?:www|mobile)\.)?(?:x|twitter)\.com/([a-z0-9_]{1,25})/status/(\d{1,23})(?:/video/(\d+))?/?$", re.I)
LINK = re.compile(r"""https?://[^\s<>"'，。！；）】]+""", re.I)
CHAPTER = re.compile(r"^\s*(\d{1,3}:\d\d(?::\d\d)?)\s*(?:[-–—|]\s*|\s+)(.+)$")
SOCIAL = {"x.com","twitter.com","t.co","youtu.be","youtube.com","instagram.com","facebook.com",
          "tiktok.com","patreon.com","discord.gg","linktr.ee","ko-fi.com","drive.google.com","linkedin.com"}
MEDIA = re.compile(r"\.(?:mp4|mov|m3u8|webm|jpe?g|webp|png|gif|wav|mp3|zip|exe)$",re.I)


def video_id(raw):
    raw = raw.strip().replace(r"\_", "_").replace(r"\&", "&")
    if re.fullmatch(VID, raw, re.ASCII):
        return raw
    u = urlsplit(raw)
    if u.hostname in {"www.youtube.com","youtube.com","m.youtube.com","youtu.be"}:
        v = parse_qs(u.query).get("v", [""])[0] if u.path == "/watch" else u.path.rstrip("/").split("/")[-1]
        if re.fullmatch(VID, v, re.ASCII):
            return v
    raise ValueError("expected YouTube URL or video ID")


def public_get(url):
    # Construct requests from validated identifiers only, never follow an external redirect.
    if urlsplit(url).netloc not in {"www.youtube.com", *PROVIDERS} or not url.startswith("https://"):
        raise ValueError("unapproved host")
    with requests.Session() as session:
        # Honor system proxy routing but never attach credentials from .netrc.
        session.trust_env = False
        session.proxies.update(requests.utils.get_environ_proxies(url))
        start = time.monotonic()
        with session.get(url, stream=True, allow_redirects=False, timeout=(4, 8)) as r:
            if r.status_code != 200 or r.headers.get("Content-Type","").startswith(("video/", "audio/", "image/")):
                raise ValueError("unavailable metadata")
            data = bytearray()
            for block in r.iter_content(65536):
                data.extend(block)
                if len(data) > 6_000_000 or time.monotonic() - start > 15:
                    raise ValueError("metadata limit")
            return data.decode("utf-8-sig")


def latest(channel_id, fetch):
    if not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", channel_id):
        raise ValueError("channel ID")
    try:
        raw = fetch(f"{YT}/feeds/videos.xml?channel_id={channel_id}")
        if "<!DOCTYPE" not in raw:
            ids = [x.text for x in ET.fromstring(raw).findall(".//{*}entry/{*}videoId")
                   if re.fullmatch(VID, x.text or "", re.ASCII)]
            if ids:
                return list(dict.fromkeys(ids)), "rss"
    except (ValueError, requests.RequestException, ET.ParseError, OSError):
        pass
    raw = fetch(f"{YT}/channel/{channel_id}/videos")
    ids = re.findall(r'"videoId"\s*:\s*"([a-zA-Z0-9_-]{11})"', raw)
    if not ids:
        raise ValueError("no channel entries")
    return list(dict.fromkeys(ids)), "channel"


def urls(raw):
    if not isinstance(raw, str):
        return
    for m in LINK.finditer(html.unescape(raw or "")):
        s = m[0].rstrip(".,;:!?)]}…")
        try:
            u = urlsplit(s)
            if not u.hostname or u.username is not None or "\\" in s or len(s) > 700:
                continue
            if re.search(r"(?i)[?&](?:access_token|token|key|sig|auth|password|x-amz-[^=]+)=",s):
                continue
            yield s
        except ValueError:
            continue


def kind(s):
    u = urlsplit(s)
    if X.fullmatch(s.split("?")[0]):
        return "post"
    if extract_github_repo(s) and u.hostname in {"github.com", "www.github.com"}:
        return "repo"
    if MEDIA.search(u.path) or any(u.hostname == h or u.hostname.endswith("."+h) for h in SOCIAL|{"github.com","twimg.com"}):
        return "reference"
    return "link"


def video_details(yid, raw):
    marker = re.search(r"\bytInitialPlayerResponse\s*=\s*", raw)
    if not marker:
        raise ValueError("player metadata unavailable")
    obj = json.JSONDecoder().raw_decode(raw[marker.end():])[0]
    d = obj["videoDetails"]
    if d.get("videoId") != yid:
        raise ValueError("video ID mismatch")
    desc = d.get("shortDescription","")
    chapters = []
    links = []
    for line in desc.splitlines():
        m = CHAPTER.match(line)
        if m:
            chapters.append([m[1], LINK.sub("",m[2]).strip()])
        links.extend((link, len(chapters) if m else 0) for link in urls(line))
    meta = obj.get("microformat",{}).get("playerMicroformatRenderer",{})
    return dict(videoId=yid,title=d["title"],channel=d.get("author",""),channel_id=d.get("channelId",""),
                published=meta.get("publishDate",""),chapters=chapters,links=links)


def extract_refs(d, cfg):
    """Use chapter order only for an unambiguous list, preserving unmatched chapters."""
    entries = d.get("links") or [(s,0) for s in d.get("posts",[])]
    posts, direct, refs = {}, {}, []
    for link, position in entries:
        k = kind(link)
        if k == "post":
            m = X.fullmatch(link.split("?")[0])
            handle, tid, part = m.groups()
            url = f"https://x.com/{handle}/status/{tid}" + (f"/video/{part}" if part else "")
            posts.setdefault((tid,part), (url,position))
        elif k == "reference":
            refs.append(link)
        else:
            direct.setdefault(extract_github_repo(link) or normalize_url(link),(link,position))
    d["references"] = list(dict.fromkeys(refs))
    chapters = d.get("chapters",[])
    mapping = cfg.get("chapter_positions",{}).get(d["videoId"],[])
    if len(mapping) != len(posts) or not all(0 < n <= len(chapters) for n in mapping):
        mapping = range(1,len(posts)+1) if len(posts)==len(chapters) else []
    for i,(url,pos) in enumerate(posts.values()):
        yield url, pos or (mapping[i] if mapping else 0), i+1
    for link,pos in direct.values():
        yield link,pos,0
    if not posts and not direct:
        for ix,(_,title) in enumerate(chapters,1):
            if re.search(r"\b(?:playable|game|racing|simulator|shooter)\b|游戏|试玩", title,re.I):
                yield "",ix,0


def read_post(pair, providers, fetch):
    tid, poster = pair
    for host in providers:
        if host not in PROVIDERS:
            continue
        try:
            resp = json.loads(fetch(f"https://{host}/{poster}/status/{tid}"))
            row = resp.get("tweet") or resp
            if str(row.get("id") or row.get("tweetID") or tid) == tid and (row.get("text") or row.get("media") or row.get("mediaURLs")):
                return row,host
        except (ValueError, AttributeError, TypeError, OSError, requests.RequestException):
            continue
    return {}, ""


def post_links(row):
    entries = list(urls(row.get("text")))
    raw = row.get("raw_text")
    entities = row.get("entities")
    if isinstance(raw, dict):
        entries += [x.get("replacement") for x in raw.get("facets") or []
                    if isinstance(x, dict) and x.get("type")=="url"]
    if isinstance(entities, dict):
        entries += [x.get("expanded_url") for x in entities.get("urls") or [] if isinstance(x, dict)]
    for ext in row.get("external_urls") or []:
        entries.append(ext.get("expanded_url") or ext.get("url") if isinstance(ext,dict) else ext)
    return list(dict.fromkeys(s for x in entries if isinstance(x,str) for s in urls(x)))


def signatures(row):
    return {k for k in [normalize_url(row.get("play_url")), extract_github_repo(row.get("repo_url")),
                         extract_github_repo(row.get("play_url")), extract_tweet_id(row.get("post_url"))] if k}


def catalogs(root):
    data = root/"data"
    known = [{key for row in load_json(data/name,[]) for key in signatures(row)}
             for name in ("games.json","pending.json")]
    seen = load_json(data/"seen.json",{})
    known.append({normalize_url(k) or k for group in ("tweets","repos","urls") for k in seen.get(group,{})})
    return dict(zip(["collected","pending","seen"],known))


def retry_sources(root, todo, budget):
    """Use spare slots for old posts, even when their videos fall out of the feed."""
    if budget <= 0:
        return
    history = load_json(root / "data/showcase_candidates.json", {})
    queued = set()
    for lead in sorted(history.get("candidates", []), key=lambda r: r.get("last_seen", "")):
        if lead.get("metadata") not in {"unavailable", "deferred"} or lead.get("status") != "needs_review":
            continue
        url = lead.get("post_url") or ""
        m = X.fullmatch(url)
        if not m or m[2] in todo:
            continue
        if m[2] not in queued and len(queued) >= budget:
            continue
        src = next((s for s in lead.get("sources", []) if s.get("post_url") == url), None)
        if src and {"chapter", "video_title", "video_id"} <= src.keys():
            queued.add(m[2])
            yield src, m


def collect(videos=(), *, recent=0, root=PROJECT_ROOT, config=None, fetch=None, limit=80, replay=None,
            retry_archive=False):
    """Return {videos, candidates, errors}. fetch(url) -> str is injectable for tests."""
    root = Path(root)
    cfg = config if config is not None else load_json(root/"config/showcase_channels.json",{})
    fetch = fetch or public_get
    report = dict(videos=[],candidates=[],errors=[],discovery={},skipped=[])
    errors = report["errors"]
    posts, units, page_list = {}, [], []
    if replay:
        folder = Path(replay)
        d = load_json(folder/"index.json",{})
        video_id(d["videoId"])
        page_list.append(d)
        for i,link in enumerate(d["posts"],1):
            tid = extract_tweet_id(link)
            row = load_json(folder/f"{i:02}.json",{})
            if str(row.get("id") or row.get("tweetID") or extract_tweet_id(row.get("from"))) == tid:
                posts[tid] = (row,"replay")
    else:
        ids = [video_id(v) for v in videos]
        explicit = set(ids)
        filters = {}
        if recent:
            for channel in cfg.get("channels",[])[:5]:
                cid = channel["id"]
                try:
                    found, how = latest(cid, fetch)
                    report["discovery"][cid] = how
                    selected = found[:min(10,recent)]
                    ids.extend(selected)
                    filters.update({v: channel.get("keywords", []) for v in selected})
                except (ValueError, OSError, requests.RequestException) as e:
                    errors.append({"channel":cid, "error":type(e).__name__})
        for v in list(dict.fromkeys(ids))[:20]:
            try:
                d = video_details(v,fetch(f"{YT}/watch?v={v}"))
                words = filters.get(v, [])
                topics = " ".join([d["title"]] + [c[1] for c in d["chapters"]]).casefold()
                if v not in explicit and words and not any(w.casefold() in topics for w in words):
                    report["skipped"].append({"video_id":v, "title":d["title"], "reason":"topic"})
                    continue
                page_list.append(d)
            except (ValueError, KeyError, TypeError, OSError, requests.RequestException) as e:
                errors.append({"video":v,"error":type(e).__name__})
    todo = {}
    for d in page_list:
        yid = d["videoId"]
        base = f"{YT}/watch?v={yid}"
        for url, pos, number in extract_refs(d,cfg):
            stamp,title = d["chapters"][pos-1] if pos else ("","")
            sec = sum(int(k)*60**i for i,k in enumerate(reversed(stamp.split(":")))) if stamp else None
            m = X.fullmatch(url)
            if m:
                todo.setdefault(m[2],m[1])
            src = dict(video_id=yid,video_title=d["title"],channel=d["channel"],chapter=title,
                       timestamp=stamp,seconds=sec,video_url=base+(f"&t={sec}s" if stamp else ""),
                       position=number,post_url=url if m else "",link=url)
            units.append((src,m))
        report["videos"].append({k:v for k,v in d.items() if k not in ("links","posts")})
    if not replay:
        capacity = max(0, min(120, limit))
        if retry_archive:
            retry = list(retry_sources(root, todo, min(8, capacity - len(todo))))
            units.extend(retry)
            todo.update((m[2], m[1]) for _, m in retry)
        jobs = list(todo.items())[:capacity]
        with ThreadPoolExecutor(max_workers=4) as pool:
            result = pool.map(lambda pair:read_post(pair,cfg.get("providers",PROVIDERS),fetch),jobs)
            for (tid,_), item in zip(jobs,result):
                posts[tid] = item
                if not item[1]:
                    errors.append({"post":tid,"error":"metadata_unavailable"})
    known, unique = catalogs(root), {}
    for src,m in units:
        tid = m[2] if m else ""
        poster = "@"+m[1] if m else ""
        row, via = posts.get(tid,({},""))
        manual = cfg.get("attribution",{}).get(tid,{})
        links = post_links(row) if m else list(urls(src["link"]))
        if manual.get("play_url"):
            links.insert(0,manual["play_url"])
        repo = next((extract_github_repo(s) for s in links if kind(s)=="repo"),"")
        play = next((s for s in links if kind(s)=="link"),"")
        identity = (tid,m[3] or "1") if m else (repo or normalize_url(play) or (src["video_id"], src["timestamp"]))
        if identity in unique:
            unique[identity]["sources"].append(src)
            continue
        author = row.get("author") or {}
        site = author.get("website") if isinstance(author,dict) else ""
        site = site.get("url") if isinstance(site,dict) else site
        quote = row.get("quote") or {}
        if not isinstance(quote, dict):
            quote = {}
        trail = list(urls(site or "")) + list(urls(quote.get("url",""))) + list(urls(quote.get("text","")))
        role = manual.get("role") or ("unconfirmed" if m else "channel")
        if row.get("replying_to_status") and re.fullmatch(r"\d+",str(row["replying_to_status"])):
            trail.append("https://x.com/i/status/"+str(row["replying_to_status"]))
        if not m and not play and not repo:
            trail.extend(next((d["references"] for d in page_list if d["videoId"]==src["video_id"]),[]))
        entry = dict(title=manual.get("title") or src["chapter"] or src["video_title"],
                     author=manual.get("author",poster),poster=poster,role=role,post_url=src["post_url"],
                     text=(row.get("text") or "")[:1500],posted_at=row.get("created_at") or row.get("date"),
                     likes=row.get("likes"),links=links,play_url=play,repo_url=repo,verified=False,
                     via=via,sources=[src],evidence=manual.get("evidence",[]),note=manual.get("note",""),
                     metadata=("resolved" if row else "unavailable" if tid in posts else "deferred") if m else "description",
                     follow_up=list(dict.fromkeys(trail+([f"https://x.com/{poster[1:]}"] if m else []))))
        keys = signatures(entry) | {normalize_url(s) for s in links if kind(s)=="link"}
        status = "needs_review" if repo or play or (m and not row) else "demo_only"
        entry["status"] = next((k for k,v in known.items() if keys & v),status)
        unique[identity] = entry
    report["candidates"] = list(unique.values())
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--video",action="append",default=[])
    cli.add_argument("--references", action="store_true", help="Include the configured reference videos")
    cli.add_argument("--retry-archive", action="store_true", help="Retry unresolved archived posts within the limit")
    cli.add_argument("--recent",type=int,nargs="?",const=2,default=0)
    cli.add_argument("--limit",type=int,default=80,help="Maximum X posts to resolve, 0–120")
    cli.add_argument("--replay",type=Path,help="Local index.json and numbered post JSON folder, no network")
    cli.add_argument("-o","--output",type=Path,default=Path(".tmp/showcase_candidates.json"))
    opts = cli.parse_args()
    if opts.references:
        opts.video.extend(load_json(PROJECT_ROOT/"config/showcase_channels.json",{})["reference_videos"])
    if opts.replay and (opts.video or opts.recent):
        cli.error("--replay cannot be mixed with live discovery")
    if not 0<=opts.recent<=10 or not 0<=opts.limit<=120 or len(opts.video)>20:
        cli.error("At most 10 recent entries per channel, 20 videos, 120 X posts")
    dest = (PROJECT_ROOT/opts.output).resolve()
    if dest.suffix != ".json" or not dest.is_relative_to(PROJECT_ROOT/".tmp"):
        cli.error("Use a .json file under .tmp/")
    if not (opts.video or opts.recent or opts.replay):
        cli.error("Select --video ID, --recent [N] or --replay PATH")
    report = collect(opts.video, recent=opts.recent, limit=opts.limit, replay=opts.replay,
                     retry_archive=opts.retry_archive)
    save_json(dest,report)
    print(f"{len(report['videos'])} videos, {len(report['candidates'])} leads, {len(report['errors'])} errors. {dest}")
    return 0 if report["videos"] or (report["skipped"] and not report["errors"]) else 1


if __name__=="__main__":
    sys.exit(main())
