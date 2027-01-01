"""Generate portable, offline HTML exercises from trusted local canvas scripts."""
import json
from html import escape as esc
from pathlib import Path


def render_demo(it, en, src_folder):
    lab = it["guide"]["lab"]
    lang = 0 if en else 1
    choose = lambda a,b: a if en else b
    content = Path(__file__).with_name("lesson.html").read_text("utf-8")
    code = (src_folder / (it["game_id"] + ".js")).read_text("utf-8")
    if "</script" in code.lower():
        raise ValueError("Invalid script in tutorial")
    config = dict(
        labels=[s["title"][lang] for s in lab["steps"]],
        checks=[s["test"][lang] for s in lab["steps"]],
        enabled=lab["enable"], hint=lab["hint"][lang],
        play=choose("Try it", "自己操作"), watch=choose("Watch", "自动演示"),
        restart=choose("Restart", "重新开始"), tap=choose("Tapped at", "已在此时点击"),
    )
    return (content.replace("@@LANG@@",choose("en","zh-CN"))
            .replace("@@TITLE@@",esc(lab["name"][lang]))
            .replace("@@CONFIG@@",json.dumps(config,ensure_ascii=False).replace("<", "\\u003c"))
            .replace("@@DRAW@@",code.strip()))


def lesson(it, en):
    playable = it["guide"].get("lab")
    lab = playable or it["guide"].get("workshop")
    if not lab:
        return ""
    lang = 0 if en else 1
    def tr(a,b):
        return a if en else b
    demo="./labs/"+it["guide_file"]
    title=tr("Editor’s exercise", "本站编辑练习")
    start=tr(
        "Use a new chat for each exercise. Copy the first prompt into a coding assistant. Copy the returned code into a plain text editor without the backticks. Save as index.html, select All files, and double-click to open it in your browser.",
        "每个练习单独开一个 AI 对话。复制第一条提示词发给编程助手，只把返回的代码复制到记事本，不要复制代码块外的反引号。另存为 index.html，文件类型选「所有文件」，双击用浏览器打开。",
    )
    repeat=tr(
        "Continue in that chat, one prompt at a time. Keep a copy of each working file. Replace the contents, save and refresh. Run the check after each step. Our editors wrote these prompts for a separate, smaller game.",
        "后续提示词逐条发在同一对话。每步先备份能运行的文件，再替换全部代码，保存并刷新，逐步核对结果。以下提示词由本站编辑编写，用来制作独立的小游戏。",
    )
    buttons = tr("Copy prompt", "复制提示词")
    done = tr("Copied", "已复制")
    parts = []
    for i,s in enumerate(lab["steps"],1):
        run = (f'<a class="btn" href="{demo}#{i}" target="_blank" rel="noopener">{tr("Run step","运行第")} {i}{tr("", " 步")} ↗</a>' if playable else "")
        parts.append(f"""
        <section class="guide-quickstart" id="step-{i}" style="scroll-margin-top:96px">
          <h3>{i:02d} · {esc(s['title'][lang])}</h3>
          <div class="code-copy-wrap">
            <button type="button" class="copy-code-btn" data-done-label="{done}">{buttons}</button>
            <pre style="font:inherit;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere;padding:52px 16px 16px">{esc(s['full'][lang])}</pre>
          </div>
          <p><strong style="color:var(--mint)">{tr('Check', '检查结果')}　</strong>{esc(s['test'][lang])}</p>
          {run}
        </section>""")
    links = f"""<div class="doc-actions">
        <a class="btn btn-os" href="{demo}#{len(parts)}" target="_blank" rel="noopener">{tr("Run the finished exercise","运行完成版")} ↗</a>
        <a class="btn" href="{demo}" download="{it['game_id']}.html">{tr("Download single-file source","下载单文件源码")} ↓</a>
      </div>""" if playable else ""
    return f"""<section id="practice" style="scroll-margin-top:94px">
      <h2>{title} · {esc(lab['name'][lang])}</h2>
      <p>{start}</p><p>{repeat}</p>
      {links}
      {''.join(parts).strip()}
      <h2>{tr("If it goes wrong","没做对怎么改")}</h2>
      <div class="doc-lead">{esc(lab['fix'][lang])}</div>
      <p>{tr("Tell the assistant what you expected, what actually happened and which step failed. Ask for one correction at a time.","把你所在的步骤、预期现象和实际结果一起发回原对话，每次只修一个问题。")}</p>
    </section>"""
