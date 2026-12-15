"""Build the static GitHub Pages site into site/.

Sources: website/index.html, website/style.css, skills/*/SKILL.md,
docs/images/*.jpg. Stdlib only; run with any Python 3.10+.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
from collections.abc import Sequence
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
BASE = "https://neiyako.github.io/GeoScience-Visual-Skills"
REPO = "https://github.com/Neiyako/GeoScience-Visual-Skills"
HERO_IMAGE = f"{BASE}/assets/hero.jpg"
HERO_WIDTH = 2290
HERO_HEIGHT = 1790
HERO_ALT = "可爱风真实数据示例：华东 2024 年均气温地图与多面板气候图"
SITE_NAME = "GeoScience Visual Skills (GSVI)"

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


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        quote = value[0]
        inner = value[1:-1]
        if quote == '"':
            return inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner.replace("''", "'")
    return value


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
    return {k: _unquote(v) for k, v in meta.items()}, body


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
    return f'<a href="{html.escape(href, quote=True)}">{label}</a>'


CURRENT_SKILL = ""


def rewrite_href(href: str, label: str) -> str:
    if href.startswith(("http://", "https://", "#", "mailto:")):
        return href
    slug = re.sub(r"\.md$", "", href.rstrip("/").split("/")[-1])
    if "SKILL.md" in href and slug in SKILL_ORDER:
        return f"{slug}.html"
    is_dir = href.endswith("/")
    if href.startswith("references/") and CURRENT_SKILL:
        clean = f"skills/{CURRENT_SKILL}/{href}"
    elif href.startswith("../../"):
        clean = href[6:]
    elif href.startswith(("./", "../")):
        clean = href.lstrip("./")
    elif href.endswith(".md"):
        clean = href
    else:
        return href
    action = "tree" if is_dir else "blob"
    return f"{REPO}/{action}/main/{clean}"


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
                while (i < len(lines) and lines[i].startswith("  ")
                       and lines[i].strip()
                       and not re.match(r"^([-*]|\d+\.)\s+", lines[i].strip())):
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
                while (i < len(lines) and lines[i].startswith("  ")
                       and lines[i].strip()
                       and not re.match(r"^([-*]|\d+\.)\s+", lines[i].strip())):
                    items[-1] += " " + lines[i].strip()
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


def first_heading(body_html: str) -> str:
    match = re.search(r"<h1>(.*?)</h1>", body_html, re.S)
    if not match:
        return ""
    text = re.sub(r"<[^>]+>", "", match.group(1))
    return html.unescape(text).strip()


def json_ld(payload: dict) -> str:
    rendered = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return rendered.replace("</", "<\\/")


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


def skill_page(
    name: str, meta: dict[str, str], body_html: str, idx: int, lastmod: str = ""
) -> str:
    desc = meta_description(meta.get("description", ""))
    url = f"{BASE}/skills/{name}.html"
    heading = first_heading(body_html) or name.replace("-", " ").title()
    page_title = f"{heading} | GSVI 科研绘图 Skills"
    modified = lastmod or date.today().isoformat()
    prev = SKILL_ORDER[idx - 1] if idx > 0 else None
    nxt = SKILL_ORDER[idx + 1] if idx + 1 < len(SKILL_ORDER) else None
    pager = '<div class="pager">'
    pager += f'<a href="{prev}.html">&larr; {prev.replace("-", " ")}</a>' if prev else "<span></span>"
    pager += f'<a href="{nxt}.html">{nxt.replace("-", " ")} &rarr;</a>' if nxt else "<span></span>"
    pager += "</div>"

    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": heading,
        "name": heading,
        "description": desc,
        "url": url,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "inLanguage": "zh-CN",
        "dateModified": modified,
        "author": {"@type": "Person", "name": "Neiyako"},
        "publisher": {"@type": "Organization", "name": SITE_NAME, "url": f"{BASE}/"},
        "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": f"{BASE}/"},
        "license": "https://opensource.org/licenses/MIT",
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GSVI", "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": "Skills", "item": f"{BASE}/#skills"},
            {"@type": "ListItem", "position": 3, "name": heading, "item": url},
        ],
    }
    esc_title = html.escape(page_title, quote=True)
    esc_desc = html.escape(desc, quote=True)
    esc_alt = html.escape(HERO_ALT, quote=True)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc_title}</title>
<meta name="description" content="{esc_desc}">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<meta name="author" content="Neiyako">
<meta name="theme-color" content="#fdf8ec">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="{esc_title}">
<meta property="og:description" content="{esc_desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{HERO_IMAGE}">
<meta property="og:image:width" content="{HERO_WIDTH}">
<meta property="og:image:height" content="{HERO_HEIGHT}">
<meta property="og:image:alt" content="{esc_alt}">
<meta property="article:modified_time" content="{modified}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc_title}">
<meta name="twitter:description" content="{esc_desc}">
<meta name="twitter:image" content="{HERO_IMAGE}">
<meta name="twitter:image:alt" content="{esc_alt}">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="../style.css">
<script type="application/ld+json">{json_ld(article_ld)}</script>
<script type="application/ld+json">{json_ld(breadcrumb_ld)}</script>
</head>
<body>
<a class="skip" href="#main">跳到正文</a>
{nav("../")}
<main id="main" class="doc wrap">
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


def not_found_page() -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>404 页面未找到 | GSVI 科研绘图 Skills</title>
<meta name="robots" content="noindex,follow">
<meta name="theme-color" content="#fdf8ec">
<link rel="icon" href="{BASE}/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{BASE}/style.css">
</head>
<body>
<a class="skip" href="#main">跳到正文</a>
<nav class="nav" aria-label="主导航">
  <div class="nav-inner">
    <a class="brand" href="{BASE}/">GSVI<span>.</span></a>
    <a class="link" href="{BASE}/#why">为什么</a>
    <a class="link" href="{BASE}/#gallery">真实示例</a>
    <a class="link" href="{BASE}/#skills">Skills</a>
    <a class="link" href="{BASE}/#start">安装</a>
    <a class="link" href="{BASE}/#faq">问答</a>
    <a class="gh" href="{REPO}">GitHub</a>
  </div>
</nav>
<main id="main" class="doc wrap">
  <div class="crumbs"><a href="{BASE}/">GSVI</a> / 404</div>
  <article>
    <h1>404 · 页面未找到</h1>
    <p>这个地址没有对应的文档。可以回到 <a href="{BASE}/">首页</a>，或从
    <a href="{BASE}/#skills">Skills 列表</a> 重新进入。</p>
  </article>
</main>
<footer>
  <div class="wrap footer-grid">
    <div>
      <div class="display" style="font-size:1.1rem;color:var(--ink)">GSVI<span style="color:var(--accent)">.</span></div>
      <p style="font-size:0.86rem;margin:4px 0 0">GeoScience Visual Skills，MIT 许可。</p>
    </div>
    <div style="display:flex;gap:22px;flex-wrap:wrap">
      <a href="{REPO}">GitHub</a>
      <a href="{BASE}/">首页</a>
      <a href="{BASE}/llms.txt">llms.txt</a>
      <a href="{REPO}/blob/main/LICENSE">License</a>
    </div>
  </div>
</footer>
</body>
</html>
"""


class _ImageAltParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.images: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "img":
            return
        attributes = dict(attrs)
        src = attributes.get("src") or ""
        alt = attributes.get("alt") or ""
        if src.startswith("assets/") and all(src != seen for seen, _ in self.images):
            self.images.append((src, alt))


def homepage_images(index_html: str) -> list[tuple[str, str]]:
    parser = _ImageAltParser()
    parser.feed(index_html)
    return parser.images


def source_date(path: Path) -> str:
    fallback = date.today().isoformat()
    try:
        rel = path.resolve().relative_to(ROOT).as_posix()
        proc = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", rel],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError, ValueError):
        return fallback
    value = proc.stdout.strip()
    if proc.returncode == 0 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value
    return fallback


def sitemap_xml(
    home_date: str, skill_dates: dict[str, str], images: list[tuple[str, str]]
) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
        "  <url>",
        f"    <loc>{BASE}/</loc>",
        f"    <lastmod>{home_date}</lastmod>",
    ]
    for src, alt in images:
        lines.append("    <image:image>")
        lines.append(f"      <image:loc>{xml_escape(BASE + '/' + src)}</image:loc>")
        if alt:
            lines.append(f"      <image:title>{xml_escape(alt)}</image:title>")
        lines.append("    </image:image>")
    lines.append("  </url>")
    for name in SKILL_ORDER:
        lines.extend([
            "  <url>",
            f"    <loc>{BASE}/skills/{name}.html</loc>",
            f"    <lastmod>{skill_dates[name]}</lastmod>",
            "  </url>",
        ])
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def build(out: Path = OUT) -> list[str]:
    out = Path(out).resolve()
    if out == ROOT.resolve() or out == Path(out.anchor):
        raise SystemExit(f"refusing to replace unsafe output directory: {out}")
    if out.exists():
        shutil.rmtree(out)
    (out / "skills").mkdir(parents=True)
    assets = out / "assets"
    assets.mkdir()

    index_source = ROOT / "website" / "index.html"
    index_html = index_source.read_text(encoding="utf-8")
    shutil.copy2(ROOT / "website" / "style.css", out / "style.css")
    (out / "index.html").write_text(index_html, encoding="utf-8")
    shutil.copy2(ROOT / "llms.txt", out / "llms.txt")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    (assets / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    for img in sorted((ROOT / "docs" / "images").glob("*.jpg")):
        shutil.copy2(img, assets / img.name)

    skill_dates: dict[str, str] = {}
    for idx, name in enumerate(SKILL_ORDER):
        global CURRENT_SKILL
        CURRENT_SKILL = name
        path = ROOT / "skills" / name / "SKILL.md"
        meta, md = parse_frontmatter(path.read_text(encoding="utf-8"))
        lastmod = source_date(path)
        skill_dates[name] = lastmod
        body_html = render_markdown(md)
        (out / "skills" / f"{name}.html").write_text(
            skill_page(name, meta, body_html, idx, lastmod), encoding="utf-8"
        )
    CURRENT_SKILL = ""

    home_date = source_date(index_source)
    (out / "sitemap.xml").write_text(
        sitemap_xml(home_date, skill_dates, homepage_images(index_html)),
        encoding="utf-8",
    )
    (out / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8"
    )
    (out / "404.html").write_text(not_found_page(), encoding="utf-8")
    return [f"{BASE}/"] + [f"{BASE}/skills/{n}.html" for n in SKILL_ORDER]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the GSVI static site.")
    parser.add_argument(
        "--out", type=Path, default=OUT, help="output directory (default: site/)"
    )
    args = parser.parse_args(argv)
    urls = build(args.out)
    print(f"built {len(urls)} pages into {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
