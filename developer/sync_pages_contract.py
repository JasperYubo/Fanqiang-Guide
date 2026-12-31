"""Render or check the Pages entry from the same facts used by the main site.

Edit apps/pages-template/index.html for page layout and copy, then run --write.
The generated apps/pages/index.html is checked into Git for direct review.
"""
from __future__ import annotations
import argparse
import html
import hashlib
import importlib.util
from pathlib import Path
from html.parser import HTMLParser
import json
from urllib.parse import urljoin
import re

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "apps/pages-template/index.html"
OUTPUT = ROOT / "apps/pages/index.html"
REQUIRED_TOKENS = {
    "SITE_URL", "PAGES_URL", "SERVER_ENTRY_URL", "INSTALLER_URL", "INSTALL_COMMAND",
    "API_URL", "MCP_URL", "PRICE_SENTENCE", "OS_LABEL", "RUNTIME", "RUNTIME_VERSION",
    "MODEL", "KNOWLEDGE_SENTENCE", "NETWORK_SENTENCE", "ASSISTED_RECOVERY_SENTENCE", "CONFIRM_IP_COMMAND", "NETWORK_PROXY_SENTENCE", "EGRESS_SENTENCE", "AUTOMATIC_UPDATE_SENTENCE", "SERVER_TOOL", "SERVER_PROMPT", "SERVER_RESOURCE", "BOOK_COUNT", "BOOK_CARDS", "FIELD_GUIDES", "CATALOG_COUNT",
}
BOOK_DESCRIPTIONS = {
    "autosetup": "手机与电脑配置、手机共享、路由器流程入口",
    "merlin": "兼容固件、fancyss 选包、安装检查与恢复流程",
    "server": "固定域名、TLS、VPS 官方 API 自动发现与对接、链式出口及中文排错",
    "troubleshooting": "华润 MCP 优先、资料不足再搜索、分层排障与修复复查",
}


def provider():
    spec = importlib.util.spec_from_file_location("fanqiang_product_contract", ROOT / "apps/site/product_contract.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def facts() -> dict:
    return provider().product_facts()


def book_cards(books: list[dict]) -> str:
    cards = []
    escape = html.escape
    for book in books:
        title = book["display_title"]
        description = BOOK_DESCRIPTIONS.get(book["book_id"], "完整工程书与验证范围")
        cards.append('<a class="book-link" href="' + escape(book["download_url"], quote=True) + '"><div><h4>' +
            escape(title) + ' <span>v' + escape(book["version"]) + '</span></h4><p>' + escape(description) +
            '</p></div><span class="book-action">打开原文 <span aria-hidden="true">↗</span></span></a>')
    return "\n            ".join(cards)


def field_guide_cards(product):
    """Keep all source links and checks readable in the standalone Pages entry."""
    def clean(val):
        return str(val).replace("「", "“").replace("」", "”").replace("！", "。").replace("——", "，")
    escape = lambda val, quote=False: html.escape(clean(val), quote=quote)
    def ext_attr(u):
        if not u.startswith(("https://", "http://")) or u.startswith(product["pages_url"]):
            return ""
        if "bandwagonhost.cloud" in u:
            return ' target="_blank" rel="sponsored noopener noreferrer"'
        if u.startswith(product["site_url"]):
            return ' target="_blank" rel="noopener"'
        return ' target="_blank" rel="noopener noreferrer"'
    cards = []
    for guide in product["field_guides"]:
        sections = []
        for section in guide["sections"]:
            parts = ["<h3>" + escape(section["heading"]) + "</h3>"]
            parts.extend("<p>" + escape(p) + "</p>" for p in section["paragraphs"])
            if "table" in section:
                parts.append(clean(provider().render_checklist(section["table"])))
            if section.get("bullets"):
                parts.append("<ul>" + "".join("<li>" + escape(b) + "</li>" for b in section["bullets"]) + "</ul>")
            parts.append("<p>" + " · ".join('<a href="' + escape(s["url"], quote=True) + '"' + ext_attr(s["url"]) + '>' +
                         escape(s["label"]) + '</a>' for s in section["sources"]) + "</p>")
            sections.extend(parts)
        url = product["site_url"] + "guides/" + guide["slug"] + ".html"
        cards.append('<details id="' + escape(guide["slug"]) + '"><summary>' + escape(guide["short_title"]) +
                     '</summary><p>' + escape(guide["summary"]) + '</p>' + "".join(sections) +
                     '<p><a href="' + escape(url, quote=True) + '">阅读《' + escape(guide["short_title"]) + '》完整指南 ↗</a></p></details>')
    return "\n".join(cards)


def render(template: str, product: dict | None = None) -> str:
    product = product or facts()
    server, assistant = product["server"], product["server"]["assistant"]
    values = {
        "SITE_URL": product["site_url"], "PAGES_URL": product["pages_url"],
        "SERVER_ENTRY_URL": server["entry_url"], "INSTALLER_URL": server["installer_url"],
        "INSTALL_COMMAND": server["install_command"], "API_URL": server["api_url"],
        "MCP_URL": product["mcp_url"], "BOOKS_URL": product["books_url"],
        "PRICE_SENTENCE": product["price_sentence"], "PRICE_AMOUNT": server["recommended_api_balance"]["amount"],
        "OS_LABEL": product["os_label"], "RUNTIME": assistant["runtime"],
        "RUNTIME_VERSION": assistant["runtime_version"], "PROVIDER": assistant["provider"],
        "MODEL": assistant["model"], "KNOWLEDGE_SENTENCE": product["knowledge_sentence"],
        "NETWORK_SENTENCE": product["network_sentence"], "ASSISTED_RECOVERY_SENTENCE": product["assisted_recovery_sentence"], "CONFIRM_IP_COMMAND": product["confirm_ip_command"], "NETWORK_PROXY_SENTENCE": product["network_proxy_sentence"], "EGRESS_SENTENCE": product["egress_sentence"],
        "AUTOMATIC_UPDATE_SENTENCE": product["automatic_update_sentence"], "CHAT_COMMAND": assistant["command"],
        "SERVER_TOOL": server["tool"], "SERVER_PROMPT": server["prompt"],
        "SERVER_RESOURCE": server["resource_uri"], "SERVER_BOOK_URL": server["download_url"],
        "BOOK_COUNT": product["book_count"], "CATALOG_COUNT": product["catalog_count"],
        "CSS_VERSION": hashlib.sha256((ROOT / "apps/pages/style.css").read_bytes()).hexdigest()[:12],
        "SCRIPT_VERSION": hashlib.sha256((ROOT / "apps/pages/script.js").read_bytes()).hexdigest()[:12],
    }
    supplied = set(re.findall(r"\{\{([A-Z_]+)\}\}", template))
    missing = REQUIRED_TOKENS - supplied
    unknown = supplied - set(values) - {"BOOK_CARDS", "FIELD_GUIDES"}
    if missing or unknown:
        raise ValueError("Pages template contract tokens: missing=" + str(sorted(missing)) + "; unknown=" + str(sorted(unknown)))
    def replace(match):
        name = match[1]
        if name == "FIELD_GUIDES":
            return field_guide_cards(product)
        return book_cards(product["books"]) if name == "BOOK_CARDS" else html.escape(str(values[name]), quote=True)
    rendered = re.sub(r"\{\{([A-Z_]+)\}\}", replace, template)
    if "{{" in rendered or "}}" in rendered:
        raise ValueError("Unexpanded Pages template token")
    tag_re = re.compile(r"<a\b([^>]*?)>", re.I)
    href_re = re.compile(r'\bhref="([^"]*)"', re.I)
    strip_re = re.compile(r'\s+\b(?:target|rel)="[^"]*"', re.I)
    def fix_home_tag(m):
        attrs = m.group(1)
        hm = href_re.search(attrs)
        if not hm:
            return m.group(0)
        href = hm.group(1)
        if not href.startswith(("https://", "http://")) or href.startswith(product["pages_url"]):
            return m.group(0)
        cleaned = strip_re.sub("", attrs)
        if "bandwagonhost.cloud" in href:
            return f'<a{cleaned} target="_blank" rel="sponsored noopener noreferrer">'
        if href.startswith(product["site_url"]):
            return f'<a{cleaned} target="_blank" rel="noopener">'
        return f'<a{cleaned} target="_blank" rel="noopener noreferrer">'
    parts = re.split(r"(<script\b[^>]*>.*?</script>)", rendered, flags=re.I | re.S)
    for idx in range(0, len(parts), 2):
        parts[idx] = tag_re.sub(fix_home_tag, parts[idx])
    return "".join(parts)


class Links(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.anchors = []
        self.current = None
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.current = [dict(attrs).get("href", ""), ""]

    def handle_data(self, text):
        if self.current is not None:
            self.current[1] += text

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            self.anchors.append(tuple(self.current))
            self.current = None


def validate_main_site(public: Path) -> list[str]:
    """Verify rendered facts and reciprocal entry links, without requiring identical copy."""
    product = facts()
    server = product["server"]
    failures = []
    try:
        raw = (public / "server/index.html").read_text(encoding="utf-8")
        readable = html.unescape(raw)
        required = [server["install_command"], server["upgrade_command"], product["automatic_update_sentence"], product["knowledge_sentence"], product["network_sentence"], product["assisted_recovery_sentence"], product["confirm_ip_command"], product["network_proxy_sentence"], product["egress_sentence"], product["price_sentence"], product["os_label"],
                    product["mcp_url"], server["api_url"], server["tool"], server["prompt"], server["resource_uri"],
                    *[server["assistant"][key] for key in ("runtime", "runtime_version", "model", "command")]]
        for value in required:
            if value not in readable:
                failures.append("site/server/index.html:shared_fact_missing:" + value)
        markdown = (public / "server/index.md").read_text(encoding="utf-8")
        for value in (server["install_command"], product["price_sentence"]):
            if value not in markdown:
                failures.append("site/server/index.md:shared_fact_missing:" + value)
        home = Links((public / "index.html").read_text(encoding="utf-8"))
        if product["pages_url"] not in {urljoin(product["site_url"], href) for href, _ in home.anchors}:
            failures.append("site/index.html:pages_entry_missing")
        ai = Links((public / "ai/index.html").read_text(encoding="utf-8"))
        for book in product["books"]:
            matches = [text for href, text in ai.anchors if urljoin(product["site_url"], href) == book["download_url"]]
            if not matches or not any(book["version"] in text for text in matches):
                failures.append("site/ai/index.html:book_version_or_link_missing:" + book["book_id"])
        published = json.loads((public / "data/product-contract.json").read_text(encoding="utf-8"))
        if published != provider().public_contract():
            failures.append("site/data/product-contract.json:shared_facts_mismatch")
    except (OSError, ValueError, KeyError, TypeError) as error:
        failures.append("site:product_contract_unreadable:" + type(error).__name__)
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = render(TEMPLATE.read_text(encoding="utf-8"))
    data_files = {
        "field-guides.json": ROOT / "apps/lookup/runtime/field-guides.json",
        "library.json": ROOT / "apps/site/public/data/library.json",
        "merlin-models.json": ROOT / "apps/site/public/data/merlin-models.json",
        "router-compatibility.json": ROOT / "data/router-compatibility.json",
        "source-freshness.json": ROOT / "data/source-freshness.json",
    }
    for name, source in data_files.items():
        target = OUTPUT.parent / "data" / name
        if args.write:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        elif not target.is_file() or target.read_bytes() != source.read_bytes():
            raise SystemExit("Pages data is stale: " + name)
    spec_sub = importlib.util.spec_from_file_location("pages_parasite_builder", ROOT / "developer/pages_parasite_builder.py")
    sub_mod = importlib.util.module_from_spec(spec_sub)
    spec_sub.loader.exec_module(sub_mod)
    if args.write:
        OUTPUT.write_text(expected, encoding="utf-8", newline="\n")
        sub_count = sub_mod.sync_subpages(write_mode=True)
        (ROOT / "llms.txt").write_bytes((ROOT / "apps/pages/llms.txt").read_bytes())
        print(f"Pages entry and {sub_count} subpages/sitemap generated from the shared product contract")
    elif not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != expected:
        raise SystemExit("Pages entry is stale; run python developer/sync_pages_contract.py --write and commit the generated index.html")
    else:
        sub_mod.sync_subpages(write_mode=False)
        if not (ROOT / "llms.txt").is_file() or (ROOT / "llms.txt").read_bytes() != (ROOT / "apps/pages/llms.txt").read_bytes():
            raise SystemExit("Root llms.txt is missing or stale; run python developer/sync_pages_contract.py --write")
        print("Pages entry and all subpages match the shared product contract")


if __name__ == "__main__":
    main()
