"""Presentation facts shared by the main site and the independent Pages entry.

Server and book facts come from the pinned public MCP registry. This module
adds only the companion entry URL and human-facing labels; it does not change
the MCP protocol, books, installer or user authorization.
"""
from __future__ import annotations

from pathlib import Path
import runpy
import hashlib
import html
import json
from urllib.parse import urlsplit

PAGES_URL = "https://jasperyubo.github.io/Fanqiang-Guide/"
BOOK_DISPLAY_TITLES = {"autosetup": "设备配置", "merlin": "梅林路由器", "server": "服务器助手", "troubleshooting": "服务器排障"}


def render_checklist(table):
    cells = "".join("<th scope=\"col\">" + html.escape(cell) + "</th>" for cell in table["columns"])
    rows = "".join("<tr>" + "".join("<td>" + html.escape(value) + "</td>" for value in row) + "</tr>" for row in table["rows"])
    return '<div class="table-wrap"><table><thead><tr>' + cells + '</tr></thead><tbody>' + rows + '</tbody></table></div>'


def markdown_checklist(table):
    return "\n".join("| " + " | ".join(row) + " |" for row in
                     [table["columns"], ["---"] * len(table["columns"]), *table["rows"]])


def product_facts() -> dict:
    root = Path(__file__).resolve().parents[2]
    registry = runpy.run_path(str(root / "apps/lookup/runtime/setup_book.py"))
    guide_bytes = (root / "apps/lookup/runtime/field-guides.json").read_bytes()
    field_guides = json.loads(guide_bytes)["guides"]
    catalog_bytes = (root / "apps/lookup/runtime/library.json").read_bytes()
    canonical_books = registry["book_catalog"]()["books"]
    server = next(book for book in canonical_books if book["book_id"] == "server")
    books = [{**book, "display_title": BOOK_DISPLAY_TITLES.get(book["book_id"], book["title"])}
             for book in canonical_books]
    origin = urlsplit(server["entry_url"])
    site_url = origin.scheme + "://" + origin.netloc + "/"
    amount = server["recommended_api_balance"]["amount"]
    if server["recommended_api_balance"]["currency"] != "CNY":
        raise ValueError("The Chinese price sentence needs an explicit currency update")
    os_name = server["recommended_os"]
    if not os_name.startswith("fresh "):
        raise ValueError("The OS label needs an explicit recommendation update")
    os_label = "全新的 " + os_name.removeprefix("fresh ").replace("x86_64", "x64") + " VPS"
    return {
        "catalog_count": len(json.loads(catalog_bytes)),
        "catalog_sha256": hashlib.sha256(catalog_bytes).hexdigest(),
        "field_guides": field_guides,
        "field_guides_sha256": hashlib.sha256(guide_bytes).hexdigest(),
        "vps_checklist": next(g["sections"][0]["table"] for g in field_guides if g["slug"] == "vps-selection"),
        "site_url": site_url,
        "pages_url": PAGES_URL,
        "server": server,
        "mcp_url": site_url + "mcp",
        "books_url": site_url + "api/agent/books",
        "books": books,
        "book_count": len(books),
        "knowledge_sentence": server["knowledge_policy"]["summary"],
        "network_sentence": server["network_maintenance"]["summary"],
        "assisted_recovery_sentence": server["network_maintenance"]["assisted_ip_recovery"]["summary"],
        "confirm_ip_command": server["network_maintenance"]["assisted_ip_recovery"]["confirm_ip_command"],
        "network_proxy_sentence": server["network_maintenance"]["proxy_policy"]["summary"],
        "egress_sentence": server["chain_egress"]["summary"],
        "automatic_update_sentence": server["automatic_updates"]["summary"] + "每次更新先通过 Linux 新安装和旧版升级验收，再进入自动更新渠道。",
        "price_sentence": f"充值 {amount} 元，即可开始使用 AI 维护。VPS 自备，费用另计。",
        "os_label": os_label,
    }


def public_contract() -> dict:
    """Small, stable deployment contract: only facts the two public sites share."""
    product = product_facts()
    server = product["server"]
    server_fields = ("entry_url", "installer_url", "install_command", "upgrade_command", "upgrade_scope", "api_url", "recommended_os",
                     "recommended_api_balance", "assistant", "knowledge_policy", "automatic_updates", "network_maintenance", "chain_egress", "tool", "prompt", "resource_uri", "download_url")
    book_fields = ("book_id", "display_title", "version", "sha256", "download_url", "resource_uri")
    return {
        "schema_version": 1,
        "catalog_count": product["catalog_count"],
        "catalog_sha256": product["catalog_sha256"],
        "field_guides_sha256": product["field_guides_sha256"],
        "site_url": product["site_url"],
        "pages_url": product["pages_url"],
        "mcp_url": product["mcp_url"],
        "books_url": product["books_url"],
        "price_sentence": product["price_sentence"],
        "knowledge_sentence": product["knowledge_sentence"],
        "network_sentence": product["network_sentence"],
        "assisted_recovery_sentence": product["assisted_recovery_sentence"],
        "confirm_ip_command": product["confirm_ip_command"],
        "network_proxy_sentence": product["network_proxy_sentence"],
        "egress_sentence": product["egress_sentence"],
        "automatic_update_sentence": product["automatic_update_sentence"],
        "os_label": product["os_label"],
        "book_count": product["book_count"],
        "server": {key: server[key] for key in server_fields},
        "books": [{key: book[key] for key in book_fields} for book in product["books"]],
    }
