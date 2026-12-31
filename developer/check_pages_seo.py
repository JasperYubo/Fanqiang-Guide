"""Validate all published Pages HTML artifacts, internal links, and multi-URL sitemap offline."""
from collections import Counter
from html.parser import HTMLParser
import datetime
import hashlib
import json
from pathlib import Path
import struct
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "apps/pages"
BASE_URL = "https://jasperyubo.github.io/Fanqiang-Guide/"
ALLOWED_EXTERNAL_SCRIPTS = {"https://www.googletagmanager.com/gtag/js?id=G-V0RLGGS7FB"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.links = []
        self.assets = []
        self.ids = []
        self.anchors = []
        self.structured = []
        self.current = None
        self.buffer = []
        self.title = ""
        self.headings = []
        self.lang = ""

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "html":
            self.lang = d.get("lang", "")
        if "id" in d:
            self.ids.append(d["id"])
        if tag == "meta":
            key = d.get("name", d.get("property"))
            if key:
                assert key not in self.meta, f"Duplicate metadata: {key}"
                self.meta[key] = d.get("content", "")
        if tag == "link":
            self.links.append(d)
            if d.get("rel") in ("stylesheet", "icon"):
                self.assets.append(d["href"])
        if tag == "a":
            self.anchors.append(d.get("href", ""))
            self._a_href = d.get("href", "")
            self._a_buf = []
        if tag in ("img", "script") and "src" in d:
            self.assets.append(d["src"])
        if tag in ("title", "h1") or (tag == "script" and d.get("type") == "application/ld+json"):
            assert self.current is None
            self.current, self.buffer = tag, []

    def handle_data(self, data):
        if self.current:
            self.buffer.append(data)
        if getattr(self, "_a_href", None) is not None:
            self._a_buf.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and getattr(self, "_a_href", None) is not None:
            if not hasattr(self, "anchor_texts"):
                self.anchor_texts = []
            self.anchor_texts.append((self._a_href, " ".join("".join(self._a_buf).split())))
            self._a_href, self._a_buf = None, []
        if self.current == tag:
            value = "".join(self.buffer).strip()
            if tag == "title":
                assert not self.title, "Duplicate title"
                self.title = value
            elif tag == "h1":
                self.headings.append(value)
            else:
                self.structured.append(json.loads(value))
            self.current, self.buffer = None, []


def require(value, message):
    if not value:
        raise SystemExit(message)


def local_path(url, page_canonical):
    full = urljoin(page_canonical, url)
    target = urlsplit(full)
    base = urlsplit(BASE_URL)
    require(
        target.scheme == "https" and target.netloc == base.netloc and target.path.startswith(base.path),
        "Asset/link leaves project URL: " + url + " (from " + page_canonical + ")",
    )
    rel = unquote(target.path[len(base.path) :])
    path = (PUBLIC / rel).resolve()
    require(path.is_relative_to(PUBLIC.resolve()), "Path traversal: " + url)
    if path.is_dir():
        path = path / "index.html"
    require(path.is_file(), "Missing local target: " + str(path) + " (href=" + url + ")")
    return path


def png_dimensions(path):
    data = path.read_bytes()
    require(data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", "Invalid PNG header: " + str(path))
    return struct.unpack(">II", data[16:24])


def expected_canonical_for(html_file: Path) -> str:
    rel = html_file.relative_to(PUBLIC).as_posix()
    if rel == "index.html":
        return BASE_URL
    return BASE_URL + rel


def validate_one_html(html_file: Path) -> dict:
    p = Page()
    p.feed(html_file.read_text(encoding="utf-8"))
    rel = html_file.relative_to(PUBLIC).as_posix()
    expected_can = expected_canonical_for(html_file)

    require(p.lang == "zh-CN", f"{rel}: Missing Chinese document language")
    require(10 <= len(p.title) <= 90 and "Fanqiang Guide" in p.title, f"{rel}: Invalid title ({len(p.title)}): {p.title}")
    require(len(p.headings) == 1 and bool(p.headings[0]), f"{rel}: Page needs exactly one H1")
    if rel == "index.html":
        require("翻墙" in p.headings[0], "index.html: Root H1 must contain 翻墙")
    desc = p.meta.get("description", "")
    require(40 <= len(desc) <= 200, f"{rel}: Description length ({len(desc)}) outside 40..200")
    dups = [i for i, n in Counter(p.ids).items() if n > 1]
    require(not dups, f"{rel}: Duplicate element IDs: {dups}")
    broken_frag = [h for h in p.anchors if h.startswith("#") and h[1:] not in p.ids]
    require(not broken_frag, f"{rel}: Broken in-page anchor: {broken_frag}")

    canonicals = [x["href"] for x in p.links if x.get("rel") == "canonical"]
    require(canonicals == [expected_can], f"{rel}: Canonical {canonicals} != {expected_can}")
    require(p.meta.get("og:url") == expected_can, f"{rel}: Canonical and og:url disagree")
    require(p.meta.get("og:title") == p.title == p.meta.get("twitter:title"), f"{rel}: Search/social titles disagree")
    require(desc == p.meta.get("og:description") == p.meta.get("twitter:description"), f"{rel}: Search/social descriptions disagree")
    require(p.meta.get("twitter:card") == "summary_large_image", f"{rel}: Missing large share card")
    require(bool(p.meta.get("google-site-verification")), f"{rel}: Google ownership verification tag missing")
    robots = p.meta.get("robots", "").lower()
    require("noindex" not in robots and "nofollow" not in robots and "none" not in robots, f"{rel}: Indexing blocked")
    require("max-image-preview:large" in robots, f"{rel}: Large image previews not enabled")

    for asset in p.assets:
        if asset in ALLOWED_EXTERNAL_SCRIPTS:
            continue
        path = local_path(asset, expected_can)
        if path.suffix == ".css":
            require(urlsplit(asset).query == "v=" + hashlib.sha256(path.read_bytes()).hexdigest()[:12], f"{rel}: Stale CSS fingerprint")
    for href in p.anchors:
        if href and not href.startswith(("#", "https://", "http://", "mailto:")):
            local_path(href, expected_can)

    image = p.meta.get("og:image", "")
    require(image == p.meta.get("twitter:image") and bool(p.meta.get("og:image:alt")) and bool(p.meta.get("twitter:image:alt")), f"{rel}: Incomplete share image metadata")
    dimensions = png_dimensions(local_path(image, expected_can))
    require(dimensions == (int(p.meta.get("og:image:width", "0")), int(p.meta.get("og:image:height", "0"))), f"{rel}: Share image dimensions mismatch")
    require(dimensions[0] >= 1200 and dimensions[1] >= 630, f"{rel}: Share image undersized")
    require(local_path(image, expected_can).stat().st_size < 5_000_000, f"{rel}: Share image exceeds 5 MB")

    icons = [x for x in p.links if x.get("rel") == "icon"]
    require(len(icons) == 1, f"{rel}: Expected one crawlable icon")
    iw, ih = png_dimensions(local_path(icons[0]["href"], expected_can))
    require(iw == ih and iw >= 48, f"{rel}: Icon must be square and >= 48px")

    require(len(p.structured) == 1, f"{rel}: Expected one JSON-LD root object")
    data = p.structured[0]
    require(data.get("@context") == "https://schema.org" and data.get("@type") in ("WebPage", "CollectionPage"), f"{rel}: Unexpected root schema")
    require(data.get("url") == expected_can and data.get("name") == p.title and data.get("description") == desc and data.get("inLanguage") == p.lang, f"{rel}: JSON-LD disagrees with visible metadata")
    resolved_anchors = {urljoin(expected_can, a) for a in p.anchors if a}
    require(set(data.get("relatedLink", [])) <= resolved_anchors, f"{rel}: Structured relatedLink missing from page anchors")
    require(data.get("image", {}).get("url") == image, f"{rel}: Structured image differs from share image")
    require(any(x.get("rel") == "sitemap" for x in p.links), f"{rel}: Missing rel=sitemap link")
    return {"rel": rel, "canonical": expected_can, "title": p.title, "description": desc, "links": len(p.anchors), "anchor_texts": getattr(p, "anchor_texts", []), "share_image": dimensions, "favicon": [iw, ih], "jsonld": data["@type"]}


def main():
    require(not (PUBLIC / "robots.txt").exists(), "A project-subdirectory robots.txt cannot control this host")
    p404_file = PUBLIC / "404.html"
    require(p404_file.is_file(), "Missing custom Pages 404.html")
    p404 = Page()
    p404.feed(p404_file.read_text(encoding="utf-8"))
    require("noindex" in p404.meta.get("robots", "").lower() and len(p404.headings) == 1, "404.html must carry noindex and one H1")
    llms_file = PUBLIC / "llms.txt"
    require(llms_file.is_file() and llms_file.read_text(encoding="utf-8").startswith("# Fanqiang Guide"), "Missing or invalid Pages llms.txt")
    require(not (PUBLIC / "guides").exists(), "GitHub Pages must not duplicate main-site /guides/ pages")
    html_files = [f for f in sorted(PUBLIC.rglob("*.html")) if f.relative_to(PUBLIC).as_posix() != "404.html"]
    require(10 <= len(html_files) <= 20, f"Expected focused zero-duplication Pages hub (10..20 pages), found {len(html_files)} HTML files")

    results = [validate_one_html(f) for f in html_files]
    titles = [r["title"] for r in results]
    descs = [r["description"] for r in results]
    require(len(titles) == len(set(titles)), f"Duplicate <title> across Pages hub: {[k for k, v in Counter(titles).items() if v > 1]}")
    require(len(descs) == len(set(descs)), f"Duplicate <meta description> across Pages hub: {[k for k, v in Counter(descs).items() if v > 1]}")
    main_anchors = Counter(txt for r in results for href, txt in r.get("anchor_texts", []) if href.startswith("https://fanqiang.guide") and txt)
    spammed = [(k, v) for k, v in main_anchors.items() if v > 15]
    require(not spammed, f"Over-repeated anchor text to fanqiang.guide: {spammed}")

    sitemap = ET.parse(PUBLIC / "sitemap.xml").getroot()
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = sitemap.findall("s:url", ns)
    sm_locs = [u.findtext("s:loc", namespaces=ns) for u in urls]
    expected_locs = sorted({r["canonical"] for r in results}, key=lambda u: (0 if u == BASE_URL else 1, u))
    require(sm_locs == expected_locs, f"Sitemap URLs ({len(sm_locs)}) do not match HTML pages ({len(expected_locs)})")
    for item in urls:
        date = item.findtext("s:lastmod", namespaces=ns)
        require(bool(date), "Sitemap entry missing lastmod")
        datetime.date.fromisoformat(date)

    root_res = next(r for r in results if r["rel"] == "index.html")
    print(
        json.dumps(
            {
                "result": "pass",
                "html_pages": len(results),
                "title": root_res["title"],
                "canonical": root_res["canonical"],
                "root_links": root_res["links"],
                "total_links": sum(r["links"] for r in results),
                "sitemap_urls": len(sm_locs),
                "share_image": root_res["share_image"],
                "favicon": root_res["favicon"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
