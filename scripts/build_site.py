#!/usr/bin/env python3
"""Build the static GitHub Pages site into site/.

Sources: website/index.html, website/style.css, skills/*/SKILL.md,
docs/images/*.jpg. Stdlib only; run with any Python 3.10+.
"""

from __future__ import annotations

import html
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
BASE = "https://neiyako.github.io/GeoScience-Visual-Skills"
REPO = "https://github.com/Neiyako/GeoScience-Visual-Skills"

SKILL_ORDER = [
    "visual-director",
    "statistical-charts",
    "scientific-cartography",
    "terrain-relief",
    "multidimensional-visualization",
    "scientific-layout",
    "color-intelligence",
    "typography",
    "rendering-qa",
]

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="16" fill="#fdf8ec"/>
<rect x="4" y="4" width="56" height="56" rx="13" fill="none" stroke="#2a2522" stroke-width="3"/>
<text x="32" y="45" font-family="Comic Sans MS, cursive" font-size="34" font-weight="700" text-anchor="middle" fill="#c8492f">G</text>
</svg>
"""


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw = text[4:end]
    body = text[end + 5 :]
    meta: dict[str, str] = {}
    key = None
    for line in raw.splitlines():
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if m:
            key = m.group(1)
            meta[key] = m.group(2).strip()
        elif key and line.startswith("  "):
            meta[key] = (meta[key] + " " + line.strip()).strip()
    return meta, body


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    codes: list[str] = []

    def stash(m: re.Match[str]) -> str:
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", text)
    return text


def link(m: re.Match[str]) -> str:
    label, href = m.group(1), m.group(2)
    href = rewrite_href(href, label)
    return f'<a href="{href}">{label}</a>'


CURRENT_SKILL = ""


def rewrite_href(href: str, label: str) -> str:
    if href.startswith(("http://", "https://", "#", "mailto:")):
        return href
    slug = re.sub(r"\.md$", "", href.rstrip("/").split("/")[-1])
    if "SKILL.md" in href and slug in SKILL_ORDER:
        return f"{slug}.html"
    if href.endswith(".md"):
        if href.startswith("references/") and CURRENT_SKILL:
            clean = f"skills/{CURRENT_SKILL}/{href}"
        else:
            clean = href.lstrip("./").split("/", 2)[-1] if href.startswith("../../") else href
        return f"{REPO}/blob/main/{clean}"
    return href


def split_row(line: str) -> list[str]:
    cells = line.strip().strip("|").split("|")
    return [c.strip() for c in cells]


def render_markdown(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            lang = line[3:].strip()
            i += 1
            block: list[str] = []
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{lang}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(block))}</code></pre>")
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            head = split_row(line)
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            th = "".join(f"<th>{inline(c)}</th>" for c in head)
            body = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows
            )
            out.append(f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            i += 1
            continue
        if line.startswith(">"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i].lstrip(">").strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(block))}</p></blockquote>")
            continue
        if re.match(r"^[-*]\s+", line):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i]):
                items.append(re.sub(r"^[-*]\s+", "", lines[i]))
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not re.match(r"^[-*]\s+", lines[i].strip()):
                    items[-1] += " " + lines[i].strip()
                    i += 1
            lis = "".join(f"<li>{inline(x)}</li>" for x in items)
            out.append(f"<ul>{lis}</ul>")
            continue
        if re.match(r"^\d+\.\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i]))
                i += 1
            lis = "".join(f"<li>{inline(x)}</li>" for x in items)
            out.append(f"<ol>{lis}</ol>")
            continue
        if line.strip() in {"---", "***"}:
            out.append("<hr>")
            i += 1
            continue
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
            r"^(#{1,4}\s|[-*]\s|\d+\.\s|>|\||```|---)", lines[i]
        ):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


def meta_description(desc: str) -> str:
    desc = re.sub(r"\s+", " ", desc).strip()
    if len(desc) <= 158:
        return desc
    cut = desc[:158]
    return cut[: cut.rfind(" ")] + " …" if " " in cut else cut + "…"


def nav(prefix: str) -> str:
    return f"""<nav class="nav" aria-label="主导航">
  <div class="nav-inner">
    <a class="brand" href="{prefix}index.html">GSVI<span>.</span></a>
    <a class="link" href="{prefix}index.html#why">为什么</a>
    <a class="link" href="{prefix}index.html#gallery">真实示例</a>
    <a class="link" href="{prefix}index.html#skills">Skills</a>
    <a class="link" href="{prefix}index.html#start">安装</a>
    <a class="link" href="{prefix}index.html#faq">问答</a>
    <a class="gh" href="{REPO}">GitHub</a>
  </div>
</nav>"""


FOOTER = f"""<footer>
  <div class="wrap footer-grid">
    <div>
      <div class="display" style="font-size:1.1rem;color:var(--ink)">GSVI<span style="color:var(--accent)">.</span></div>
      <p style="font-size:0.86rem;margin:4px 0 0">GeoScience Visual Skills，MIT 许可。</p>
    </div>
    <div style="display:flex;gap:22px;flex-wrap:wrap">
      <a href="{REPO}">GitHub</a>
      <a href="{REPO}/blob/main/README.md">中文 README</a>
      <a href="{REPO}/blob/main/README.en.md">English README</a>
      <a href="../llms.txt">llms.txt</a>
      <a href="{REPO}/blob/main/LICENSE">License</a>
    </div>
  </div>
</footer>"""


def skill_page(name: str, meta: dict[str, str], body_html: str, idx: int) -> str:
    desc = meta_description(meta.get("description", ""))
    title = name.replace("-", " ").title()
    prev = SKILL_ORDER[idx - 1] if idx > 0 else None
    nxt = SKILL_ORDER[idx + 1] if idx + 1 < len(SKILL_ORDER) else None
    pager = '<div class="pager">'
    pager += f'<a href="{prev}.html">&larr; {prev.replace("-", " ")}</a>' if prev else "<span></span>"
    pager += f'<a href="{nxt}.html">{nxt.replace("-", " ")} &rarr;</a>' if nxt else "<span></span>"
    pager += "</div>"
    ld = (
        '{"@context":"https://schema.org","@type":"TechArticle",'
        f'"headline":"{name}","description":"{desc.replace(chr(34), chr(39))}",'
        f'"url":"{BASE}/skills/{name}.html","author":{{"@type":"Person","name":"Neiyako"}},'
        f'"isPartOf":{{"@type":"SoftwareApplication","name":"GeoScience Visual Skills (GSVI)"}},'
        f'"license":"https://opensource.org/licenses/MIT"}}'
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} | GSVI 科研绘图 Skills</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{BASE}/skills/{name}.html">
<meta property="og:type" content="article">
<meta property="og:title" content="{name} | GSVI">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{BASE}/skills/{name}.html">
<meta property="og:image" content="{BASE}/assets/hero.jpg">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../style.css">
<script type="application/ld+json">{ld}</script>
</head>
<body>
{nav("../")}
<main class="doc wrap">
  <div class="crumbs"><a href="../index.html">GSVI</a> / <a href="../index.html#skills">Skills</a> / {name}</div>
  <article>
{body_html}
  </article>
  {pager}
</main>
{FOOTER}
</body>
</html>
"""


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "skills").mkdir(parents=True)
    assets = OUT / "assets"
    assets.mkdir()

    shutil.copy2(ROOT / "website" / "style.css", OUT / "style.css")
    shutil.copy2(ROOT / "website" / "index.html", OUT / "index.html")
    shutil.copy2(ROOT / "llms.txt", OUT / "llms.txt")
    (assets / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    for img in sorted((ROOT / "docs" / "images").glob("*.jpg")):
        shutil.copy2(img, assets / img.name)

    for idx, name in enumerate(SKILL_ORDER):
        global CURRENT_SKILL
        CURRENT_SKILL = name
        path = ROOT / "skills" / name / "SKILL.md"
        meta, md = parse_frontmatter(path.read_text(encoding="utf-8"))
        body_html = render_markdown(md)
        (OUT / "skills" / f"{name}.html").write_text(
            skill_page(name, meta, body_html, idx), encoding="utf-8"
        )

    today = date.today().isoformat()
    urls = [f"{BASE}/"] + [f"{BASE}/skills/{n}.html" for n in SKILL_ORDER]
    entries = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls
    )
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>\n",
        encoding="utf-8",
    )
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8"
    )
    print(f"built {len(urls)} pages into {OUT}")


if __name__ == "__main__":
    main()
