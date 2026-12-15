"""Static documentation site build and SEO contracts."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

import pytest
import yaml
from PIL import Image

BASE = "https://neiyako.github.io/GeoScience-Visual-Skills"


def _load_builder(root: Path):
    spec = importlib.util.spec_from_file_location(
        "gsvi_build_site", root / "scripts" / "build_site.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def builder(root):
    return _load_builder(root)


@pytest.fixture(scope="session")
def built_site(builder, tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    builder.build(out)
    return out


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.links: dict[str, str] = {}
        self.scripts: list[str] = []
        self.images: list[dict[str, str]] = []
        self.ids: set[str] = set()
        self.refs: list[str] = []
        self._in_json_ld = False
        self._buffer: list[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = {k: (v or "") for k, v in attrs}
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag == "meta":
            key = attributes.get("name") or attributes.get("property")
            if key:
                self.meta[key] = attributes.get("content", "")
        elif tag == "link":
            rel = attributes.get("rel", "")
            if rel:
                self.links[rel] = attributes.get("href", "")
            if attributes.get("href"):
                self.refs.append(attributes["href"])
        elif tag == "script":
            self._in_json_ld = attributes.get("type") == "application/ld+json"
            self._buffer = []
            if attributes.get("src"):
                self.refs.append(attributes["src"])
        elif tag == "img":
            self.images.append(attributes)
            if attributes.get("src"):
                self.refs.append(attributes["src"])
        elif tag == "a" and attributes.get("href"):
            self.refs.append(attributes["href"])

    def handle_data(self, data):
        if self._in_json_ld:
            self._buffer.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._in_json_ld:
            self.scripts.append("".join(self._buffer))
            self._in_json_ld = False


def _parse(path: Path) -> _PageParser:
    parser = _PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def _json_ld(page: _PageParser) -> list[dict]:
    return [json.loads(script) for script in page.scripts]


def test_build_outputs_expected_files(built_site, builder):
    assert (built_site / "index.html").is_file()
    assert (built_site / "404.html").is_file()
    assert (built_site / "robots.txt").is_file()
    assert (built_site / "sitemap.xml").is_file()
    assert (built_site / "llms.txt").is_file()
    assert (built_site / "style.css").is_file()
    assert (built_site / ".nojekyll").is_file()
    assert (built_site / "assets" / "favicon.svg").is_file()
    assert (built_site / "assets" / "hero.jpg").is_file()
    for name in builder.SKILL_ORDER:
        assert (built_site / "skills" / f"{name}.html").is_file()


def test_sitemap_is_valid_xml_with_source_dates_and_images(built_site, builder, root):
    tree = ET.parse(built_site / "sitemap.xml")
    namespaces = {
        "s": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "image": "http://www.google.com/schemas/sitemap-image/1.1",
    }
    urls = tree.getroot().findall("s:url", namespaces)
    assert len(urls) == len(builder.SKILL_ORDER) + 1
    locs = [entry.find("s:loc", namespaces).text for entry in urls]
    assert locs[0] == f"{BASE}/"
    assert set(locs[1:]) == {
        f"{BASE}/skills/{name}.html" for name in builder.SKILL_ORDER
    }
    for entry in urls:
        lastmod = entry.find("s:lastmod", namespaces).text
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod)

    proc = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", "website/index.html"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", proc.stdout.strip()):
        assert urls[0].find("s:lastmod", namespaces).text == proc.stdout.strip()

    images = urls[0].findall("image:image", namespaces)
    assert len(images) == 10
    for entry in images:
        loc = entry.find("image:loc", namespaces).text
        assert loc.startswith(f"{BASE}/assets/")
        assert (built_site / loc[len(BASE) + 1 :]).is_file()
        assert entry.find("image:title", namespaces).text


def test_homepage_seo_metadata_and_cwv_assets(built_site, root):
    text = (built_site / "index.html").read_text(encoding="utf-8")
    assert '<html lang="zh-CN">' in text
    assert "content=\"\"" not in text
    page = _parse(built_site / "index.html")
    assert page.meta["robots"].startswith("index,follow")
    assert page.meta["theme-color"]
    assert page.links["canonical"] == f"{BASE}/"
    assert page.meta["og:type"] == "website"
    assert page.meta["og:site_name"]
    assert page.meta["og:locale"] == "zh_CN"
    assert page.meta["og:title"] and page.meta["og:description"]
    assert page.meta["og:url"] == f"{BASE}/"
    assert page.meta["og:image"] == f"{BASE}/assets/hero.jpg"
    assert page.meta["og:image:width"] == "2290"
    assert page.meta["og:image:height"] == "1790"
    assert page.meta["og:image:alt"]
    assert page.meta["twitter:card"] == "summary_large_image"
    assert page.meta["twitter:title"] and page.meta["twitter:description"]
    assert page.meta["twitter:image"] == f"{BASE}/assets/hero.jpg"
    assert page.meta["twitter:image:alt"]
    assert page.links["preload"] == "assets/hero.jpg"

    objects = {item["@type"]: item for item in _json_ld(page)}
    assert {"SoftwareApplication", "WebSite", "FAQPage"} <= set(objects)
    assert objects["WebSite"]["inLanguage"] == "zh-CN"
    assert objects["FAQPage"]["mainEntity"]
    assert "skip" in text and 'id="main"' in text

    for image in page.images:
        source = root / "docs" / "images" / Path(image["src"]).name
        with Image.open(source) as handle:
            width, height = handle.size
        assert int(image["width"]) == width
        assert int(image["height"]) == height
        assert image["alt"]
    hero = page.images[0]
    assert hero.get("fetchpriority") == "high"
    assert hero.get("loading") == "eager"


def test_skill_pages_have_wellformed_metadata(built_site, builder):
    for name in builder.SKILL_ORDER:
        html_text = (built_site / "skills" / f"{name}.html").read_text(encoding="utf-8")
        assert 'content=""' not in html_text, name
        page = _parse(built_site / "skills" / f"{name}.html")
        url = f"{BASE}/skills/{name}.html"
        description = page.meta["description"]
        assert len(description) > 40, name
        assert not description.startswith(("\"", "'")), name
        assert page.meta["robots"].startswith("index,follow")
        assert page.links["canonical"] == url
        assert page.meta["og:type"] == "article"
        assert page.meta["og:site_name"]
        assert page.meta["og:locale"] == "zh_CN"
        assert page.meta["og:title"] and page.meta["og:description"] == description
        assert page.meta["og:url"] == url
        assert page.meta["og:image"] == f"{BASE}/assets/hero.jpg"
        assert page.meta["og:image:width"] == "2290"
        assert page.meta["og:image:height"] == "1790"
        assert page.meta["og:image:alt"]
        assert page.meta["article:modified_time"]
        assert page.meta["twitter:card"] == "summary_large_image"
        assert page.meta["twitter:title"] and page.meta["twitter:description"]
        assert page.meta["twitter:image"] == f"{BASE}/assets/hero.jpg"
        assert page.meta["twitter:image:alt"]
        assert "skip" in html_text and 'id="main"' in html_text

        objects = _json_ld(page)
        types = {item["@type"] for item in objects}
        assert {"TechArticle", "BreadcrumbList"} <= types
        article = next(item for item in objects if item["@type"] == "TechArticle")
        assert article["headline"]
        assert article["description"] == description
        assert article["url"] == url
        assert article["mainEntityOfPage"]["@id"] == url
        assert article["inLanguage"] == "zh-CN"
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", article["dateModified"])
        breadcrumb = next(item for item in objects if item["@type"] == "BreadcrumbList")
        positions = [item["position"] for item in breadcrumb["itemListElement"]]
        assert positions == [1, 2, 3]
        assert breadcrumb["itemListElement"][-1]["item"] == url


def test_ordered_and_unordered_list_continuations_render_inside_items(built_site, builder):
    markdown = (
        "1. First step\n"
        "   continues here.\n"
        "2. Second step\n"
        "   and more.\n\n"
        "- Bullet one\n"
        "  carries on.\n"
    )
    rendered = builder.render_markdown(markdown)
    assert (
        "<ol><li>First step continues here.</li>"
        "<li>Second step and more.</li></ol>" in rendered
    )
    assert "<ul><li>Bullet one carries on.</li></ul>" in rendered
    assert "<p>" not in rendered

    page = (built_site / "skills" / "color-intelligence.html").read_text(encoding="utf-8")
    assert re.search(
        r"<ol><li><strong>Name the variable.*?reference value, number of classes",
        page,
        re.S,
    )
    assert "</ol>\n<p>censoring" not in page


def test_frontmatter_unquotes_yaml_scalars(builder):
    meta, body = builder.parse_frontmatter(
        "---\n"
        "name: sample\n"
        "description: \"Quoted \\\"title\\\" value\"\n"
        "single: 'it''s fine'\n"
        "---\n"
        "markdown body\n"
    )
    assert meta == {
        "name": "sample",
        "description": 'Quoted "title" value',
        "single": "it's fine",
    }
    assert body == "markdown body\n"


def test_internal_links_resolve(built_site):
    parsed: dict[Path, _PageParser] = {}
    pages = sorted(built_site.rglob("*.html"))
    assert len(pages) == 11

    def parse(path: Path) -> _PageParser:
        if path not in parsed:
            parsed[path] = _parse(path)
        return parsed[path]

    broken = []
    for page_path in pages:
        page = parse(page_path)
        for ref in page.refs:
            if ref.startswith(("mailto:", "javascript:", "data:")):
                continue
            if ref.startswith(BASE):
                rest = ref[len(BASE) :]
                if rest and not rest.startswith("/"):
                    continue
                path_part, _, fragment = rest.partition("#")
                path_part = path_part.lstrip("/")
                if not path_part:
                    target = built_site / "index.html"
                elif path_part.endswith("/"):
                    target = built_site / path_part / "index.html"
                else:
                    target = built_site / path_part
            elif ref.startswith(("http://", "https://")):
                continue
            else:
                path_part, _, fragment = ref.partition("#")
                target = page_path if not path_part else (page_path.parent / path_part)
                target = target.resolve()
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                broken.append((page_path.name, ref, "missing file"))
                continue
            if fragment and target.suffix == ".html" and fragment not in parse(target).ids:
                broken.append((page_path.name, ref, "missing anchor"))
    assert not broken, broken


def test_robots_404_and_nojekyll(built_site):
    robots = (built_site / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: *" in robots
    assert "Allow: /" in robots
    assert f"Sitemap: {BASE}/sitemap.xml" in robots
    assert (built_site / ".nojekyll").read_text(encoding="utf-8") == ""

    text = (built_site / "404.html").read_text(encoding="utf-8")
    page = _parse(built_site / "404.html")
    assert page.meta["robots"] == "noindex,follow"
    assert "canonical" not in page.links
    assert 'href="https://neiyako.github.io/GeoScience-Visual-Skills/"' in text


def test_homepage_counts_match_repository_facts(built_site, root, builder):
    catalog = yaml.safe_load(
        (root / "palettes" / "catalog.yaml").read_text(encoding="utf-8")
    )
    palette_count = len(catalog["palettes"])
    examples = [
        path
        for path in (root / "examples").glob("*/*.py")
        if not path.name.startswith("_")
    ]
    manifest = yaml.safe_load(
        (root / "design-presets" / "manifest.yaml").read_text(encoding="utf-8")
    )
    preset_count = len(manifest["presets"])
    readme = (root / "README.md").read_text(encoding="utf-8")
    total_claims = {int(value) for value in re.findall(r"(\d+)\s*项测试", readme)}
    assert len(total_claims) == 1
    total_tests = total_claims.pop()
    baseline = re.search(r"(\d+) passed, (\d+) skipped", readme)
    assert baseline, "README has no pytest baseline"
    passed, skipped = int(baseline.group(1)), int(baseline.group(2))
    assert passed + skipped == total_tests

    index = (built_site / "index.html").read_text(encoding="utf-8")
    numbers = {
        key.strip(): int(value)
        for value, key in re.findall(
            r'<div class="v">(\d+)</div><div class="k">([^<]+)</div>', index
        )
    }
    assert numbers["Claude Code Skills"] == len(builder.SKILL_ORDER)
    assert numbers["可执行设计预设"] == preset_count
    assert numbers["语义色板"] == palette_count
    assert numbers["pytest 用例"] == total_tests
    assert f"# {passed} passed, {skipped} skipped" in index
    page = _parse(built_site / "index.html")
    assert f"{palette_count} 个语义色板" in page.meta["description"]
    assert f"{len(examples)} 个可运行示例" in page.meta["description"]

    llms = (built_site / "llms.txt").read_text(encoding="utf-8")
    assert f"{palette_count} semantic palettes" in llms
    assert f"{len(examples)} runnable examples" in llms
    assert f"{total_tests} tests" in llms
