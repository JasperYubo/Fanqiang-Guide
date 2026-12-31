"""Render reviewed public answers through the site's existing page template."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import gzip
import hashlib
import html
import json
from pathlib import Path
import re
import runpy
import sys
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

# The release validator loads this file directly from outside the checkout.
normalize_sitemaps = runpy.run_path(
    str(Path(__file__).resolve().with_name("sitemap_dates.py"))
)["normalize_sitemaps"]

_autosetup = runpy.run_path(str(Path(__file__).resolve().with_name("autosetup_discovery.py")))
setup_context = _autosetup["setup_context"]
render_autosetup_callout = _autosetup["render_autosetup_callout"]
autosetup_markdown = _autosetup["autosetup_markdown"]

SITE = "https://fanqiang.guide"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
ID = re.compile(r"faq-[a-z0-9-]+\Z")
HASH_FAQ_ID = re.compile(r"faq-[0-9a-f]{24}\Z")
HASH_FAQ_ROUTE = re.compile(r"/answers/faq-[0-9a-f]{24}/\Z")
ENTITY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
FACETS = dict(zip(
    "ai_access apple_device_unknown blocked_address bypass_router chain_proxy computer_device config_generator config_template firmware_branch firmware_flash format game_acceleration installation ip_check ipv6 language_translation phone_device proxy_node proxy_service qr_code return_to_china scripts_modules server_build sharing speed_test streaming_device subscription_address subscription_import subscription_management subscription_merge subscription_parse target_wechat".split(),
    "AI访问 苹果设备 地址被阻断 旁路由 链式代理 电脑 配置生成 配置模板 固件分支 刷写固件 配置格式 游戏加速 安装 IP检查 IPv6 中文界面 手机 代理节点 节点服务 二维码 回国访问 脚本与模块 服务端搭建 分享 测速 电视设备 订阅地址 订阅导入 订阅管理 订阅合并 订阅解析 微信".split()))
GENERIC_NAMES = {"network-access": "翻墙与科学上网", "subscription": "节点与订阅", "proxy": "代理", "router": "路由器", "vpn": "VPN", "general": "综合问题"}


def text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Invalid " + name)
    return value.strip()


def checked_date(value):
    stamp = datetime.fromisoformat(text(value, "checked date").replace("Z", "+00:00"))
    if stamp.tzinfo is None or stamp > datetime.now(timezone.utc):
        raise ValueError("Invalid checked date")
    return value


def public_url(value):
    parsed = urlsplit(text(value, "source URL"))
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or "." not in parsed.hostname or parsed.hostname.endswith((".local", ".internal", ".localhost")) or re.fullmatch(r"[0-9.]+", parsed.hostname):
        raise ValueError("Invalid public HTTPS source")
    return value


def load_answers(source):
    data = json.loads(Path(source).read_text(encoding="utf-8-sig"))
    if data.get("schema_version") != 1 or not isinstance(data.get("entries"), list):
        raise ValueError("Invalid public FAQ envelope")
    manifest = {s["source_id"]: s for s in data.get("sources", [])}
    entries, seen = [], set()
    for raw in data["entries"]:
        if raw.get("review_state") != "approved" or raw.get("cache_eligible") is not True or raw.get("origin_kind") != "google_autocomplete_editorial_faq":
            raise ValueError("Only approved public answers may be rendered")
        ident = text(raw.get("faq_id"), "FAQ id")
        if not ID.fullmatch(ident) or ident in seen:
            raise ValueError("Invalid or duplicate FAQ id")
        seen.add(ident)
        entry = {key: raw.get(key, []) for key in ("entities", "platforms", "facets", "aliases", "required_slots", "version_constraints", "hardware_constraints", "forbidden_mismatch", "source_ids")}
        if any(not isinstance(entry[key], list) for key in entry):
            raise ValueError("Invalid FAQ scope")
        if any(not isinstance(e, str) or not ENTITY.fullmatch(e) for e in entry["entities"]):
            raise ValueError("Invalid entity id")
        entry.update(faq_id=ident, canonical_question=text(raw.get("canonical_question"), "question"), intent=text(raw.get("intent"), "intent"), short_answer=text(raw.get("short_answer"), "answer"), checked_at_utc=checked_date(raw.get("checked_at_utc")), sections=[], sources=[])
        for section in raw.get("answer_sections", []):
            if isinstance(section, str):
                entry["sections"].append({"title": "", "content": text(section, "section")})
            elif isinstance(section, dict):
                entry["sections"].append({"title": section.get("title", ""), "content": text(section.get("content"), "section")})
            else:
                raise ValueError("Invalid answer section")
        for ident_source in raw.get("source_ids", []):
            item = manifest.get(ident_source)
            if not item or item.get("verification_status") != "verified":
                raise ValueError("Unverified source")
            entry["sources"].append({"title": text(item.get("title"), "source title"), "url": public_url(item.get("url")), "checked_at": checked_date(item.get("checked_at_utc"))})
        if not entry["sources"]:
            raise ValueError("Missing sources")
        entries.append(entry)
    return sorted(entries, key=lambda e: e["faq_id"]), data.get("entity_aliases", {})


def route(entry):
    return "/answers/" + entry["faq_id"] + "/"


def equivalent_key(entry):
    keys = ("short_answer", "sections", "entities", "platforms", "intent", "source_ids", "version_constraints", "hardware_constraints")
    return json.dumps({key: entry[key] for key in keys}, ensure_ascii=False, sort_keys=True)


def _clean_heading(value):
    value = value.replace("苹果设备，类型未指定", "iPhone、iPad 与 Mac")
    value = value.replace("电脑设备，系统未指定", "桌面电脑")
    value = value.replace("手机设备，系统未指定", "手机端")
    value = value.replace("DNS 与 TUN中DNS与TUN", "DNS 与 TUN")
    value = value.replace("DNS 与 TUN中", "DNS 与 TUN ")
    value = value.replace("翻墙与科学上网中", "科学上网")
    value = re.sub(r"翻墙与科学上网与", "翻墙、科学上网与", value)
    value = re.sub(r"代理节点与订阅与", "代理节点、订阅与", value)
    value = re.sub(r"DNS 与 TUN与", "DNS、TUN 与 ", value)
    value = re.sub(r"Clash 相关项目与DNS 与 TUN", "Clash 相关项目与 DNS/TUN", value)
    value = re.sub(r" {2,}", " ", value)
    return value.strip()


def title(entry):
    if entry.get("display_title"):
        return _clean_heading(entry["display_title"])
    value = entry["canonical_question"]
    labels = re.search(r"[（(]([^()（）]+)[）)](?=[？?]?$)", value)
    scope = labels[1] if labels else "、".join(FACETS.get(f, f) for f in entry["facets"] if FACETS.get(f, f) not in value)
    if not scope:
        return _clean_heading(value)
    scope = scope.replace("服务端资料", "服务端").replace("代理节点", "节点").replace("代理服务", "节点服务").replace("订阅地址", "订阅格式")
    base = value[:labels.start()] + value[labels.end():] if labels else value
    patterns = [
        (r"^使用(.+?)前应确认哪些信息", lambda m: m[1] + "：" + scope + "资料怎么核对？"),
        (r"^(.+?)出现(.+?)问题时", lambda m: m[1] + m[2] + "问题：" + scope + "相关资料怎么核对？"),
        (r"^如何按设备和需求选择(.+?)[？?]?$", lambda m: m[1].rstrip("？?") + "怎么选：" + scope + "需要核对什么？"),
        (r"^(.+?)是什么，主要用于什么", lambda m: m[1] + "是什么？" + scope + "相关概念"),
        (r"^(.+?)(?:应该|应当|可以|要|该)?从哪里下载", lambda m: m[1] + "下载：" + scope + "官方资料在哪里？"),
        (r"^(.+?)的官方项目和资料入口在哪里", lambda m: m[1] + "官方资料：" + scope + "入口在哪里？"),
    ]
    for pattern, render in patterns:
        match = re.search(pattern, base)
        if match:
            return _clean_heading(render(match))
    return _clean_heading("关于" + scope + "，" + base)


def mdtext(value):
    return html.escape(value, quote=False).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def write(public, relative, content):
    target = public / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")
    if relative != "sitemap.xml":
        target.with_name(target.name + ".gz").write_bytes(gzip.compress(target.read_bytes(), mtime=0))
    return target


def structured_html(rendered):
    return re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', lambda m: m[1] + m[2].replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026") + m[3], rendered, flags=re.S)


def related(entry, entries):
    candidates = [e for e in canonical_entries(entries) if e["faq_id"] != entry["faq_id"] and set(e["entities"]) & set(entry["entities"]) and e["representative"] != entry["representative"]]
    candidates.sort(key=lambda e: (e["intent"] != entry["intent"], -len(set(e["facets"]) & set(entry["facets"])), e["faq_id"]))
    result, seen = [], set()
    for candidate in candidates:
        if candidate["representative"] not in seen:
            result.append(candidate); seen.add(candidate["representative"])
        if len(result) == 6:
            break
    return result


def _answer_context(entry, context_lookup):
    if not context_lookup:
        return "", ""
    esc = html.escape
    lib_by_id, guides_by_slug = context_lookup
    html_items, md_items = [], []
    for eid in entry.get("entities", []):
        item = lib_by_id.get(eid)
        if not item:
            continue
        name = str(item.get("name", "")).strip()
        summary = str(item.get("summary", "")).strip()
        if not name or not summary or "model" in (name + summary).lower():
            continue
        plats = [str(p) for p in item.get("platforms", []) if str(p) and "model" not in str(p).lower()]
        plat_note = f"（适用平台：{'、'.join(plats)}）" if plats else ""
        html_items.append(f"<li><strong>{esc(name)}</strong>{esc(plat_note)}：{esc(summary)}</li>")
        md_items.append(f"- **{mdtext(name)}**{mdtext(plat_note)}：{mdtext(summary)}")
    seen_slugs = set()
    for slug, ents in GUIDE_ENTITIES.items():
        if "model" in slug or slug in seen_slugs or not (set(entry.get("entities", [])) & set(ents)):
            continue
        g = guides_by_slug.get(slug)
        if not g:
            continue
        st = str(g.get("short_title", "")).strip()
        sm = str(g.get("summary", "")).strip()
        if not st or not sm or "model" in (st + sm).lower():
            continue
        seen_slugs.add(slug)
        html_items.append(f'<li>延伸专题：<a href="/guides/{esc(slug, quote=True)}.html">{esc(st)}</a>，{esc(sm)}</li>')
        md_items.append(f"- 延伸专题：[{mdtext(st)}]({SITE}/guides/{slug}.html)，{mdtext(sm)}")
        if len(seen_slugs) == 3:
            break
    if not html_items:
        return "", ""
    return (
        "<section><h2>工具定位与延伸专题</h2><ul>" + "".join(html_items) + "</ul></section>",
        "\n\n## 工具定位与延伸专题\n\n" + "\n".join(md_items) + "\n",
    )


def render_answer(entry, entries, page, context_lookup=None):
    esc = html.escape
    path, canonical = route(entry), SITE + "/answers/" + entry["representative"] + "/"
    heading = title(entry)
    autosetup_context = setup_context(entry)
    autosetup_html = render_autosetup_callout(autosetup_context) if autosetup_context else ""
    context_html, context_md = _answer_context(entry, context_lookup)
    sources = "<ul>" + "".join(f'<li><a href="{esc(s["url"], quote=True)}">{esc(s["title"])}</a> · 核对：{esc(s["checked_at"][:10])}</li>' for s in entry["sources"]) + "</ul>"
    sections = "".join(("<h2>" + esc(s["title"]) + "</h2>" if s["title"] else "") + '<p style="white-space:pre-wrap">' + esc(s["content"]) + "</p>" for s in entry["sections"])
    related_entries = related(entry, entries)
    links = "<ul>" + "".join(f'<li><a href="{canonical_route(e)}">{esc(title(e))}</a></li>' for e in related_entries) + "</ul>"
    body = f'<main id="main" class="wrap guide-main"><nav class="breadcrumbs" aria-label="面包屑"><a href="/">翻墙指南</a><span>/</span><a href="/answers/">常见问题</a></nav><article><header class="guide-header"><h1>{esc(heading)}</h1><p class="guide-meta">资料核对：<time datetime="{esc(entry["checked_at_utc"], quote=True)}">{esc(entry["checked_at_utc"][:10])}</time> · <a href="{path}index.md">Markdown</a></p></header><div class="guide-body"><p style="white-space:pre-wrap">{esc(entry["short_answer"])}</p>{sections}{context_html}{autosetup_html}<section><h2>来源与核对日期</h2>{sources}</section>' + (f'<section><h2>相关问题</h2>{links}</section>' if related_entries else "") + '<p>需要继续配置自己的设备？<a href="/ai/#device-setup">让自己的 AI 获取工程书</a>，完成安装、排错与验证。</p><p><a href="/answers/">浏览全部常见问题</a></p></div></article></main>'
    schemas = [{"@type": "Article", "@id": canonical + "#article", "url": canonical, "headline": heading, "description": entry["short_answer"], "inLanguage": "zh-CN", "dateModified": entry["checked_at_utc"], "mainEntityOfPage": canonical, "author": {"@type": "Organization", "name": "Fanqiang Guide", "url": SITE + "/"}, "citation": [s["url"] for s in entry["sources"]]}, {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "翻墙指南", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": "常见问题", "item": SITE + "/answers/"}, {"@type": "ListItem", "position": 3, "name": heading, "item": canonical}]}]
    meta_desc = entry["short_answer"]
    if len(meta_desc) < 65:
        src_titles = "、".join(s["title"] for s in entry["sources"][:2] if "model" not in s["title"].lower())
        if src_titles:
            meta_desc = meta_desc.rstrip("。；") + f"。附 {src_titles} 一手核对来源与适用条件。"
    rendered = page(heading + " | Fanqiang Guide", meta_desc, canonical[len(SITE):], body, schemas, path + "index.md").replace('content="website"', 'content="article"', 1)
    if HASH_FAQ_ID.fullmatch(entry["faq_id"]):
        rendered = rendered.replace('<meta name="robots" content="index,follow,max-image-preview:large">', '<meta name="robots" content="noindex,follow">', 1)
    markdown = "# " + mdtext(heading) + "\n\n" + mdtext(entry["short_answer"]) + "\n\n资料核对：" + entry["checked_at_utc"][:10] + "\n"
    for section in entry["sections"]:
        markdown += ("\n## " + mdtext(section["title"]) + "\n" if section["title"] else "") + "\n" + mdtext(section["content"]) + "\n"
    if context_md:
        markdown += context_md
    if autosetup_context:
        markdown += autosetup_markdown(autosetup_context)
    markdown += "\n## 来源与核对日期\n\n" + "\n".join(f'- [{mdtext(s["title"])}]({s["url"]}) · 核对：{s["checked_at"][:10]}' for s in entry["sources"])
    if related_entries:
        markdown += "\n\n## 相关问题\n\n" + "\n".join(f'- [{mdtext(title(e))}]({SITE}{canonical_route(e)})' for e in related_entries)
    markdown += "\n\n需要继续配置自己的设备？[让自己的 AI 获取工程书](" + SITE + "/ai/#device-setup)，完成安装、排错与验证。\n\n[浏览全部常见问题](" + SITE + "/answers/)\n"
    return structured_html(rendered), markdown


# These routes are reader-facing links; artifact filenames keep their stable IDs.
def canonical_route(entry):
    return "/answers/" + entry.get("representative", entry["faq_id"]) + "/"


def canonical_entries(entries):
    by_id = {entry["faq_id"]: entry for entry in entries}
    result, seen = [], set()
    for entry in entries:
        ident = entry.get("representative", entry["faq_id"])
        if ident not in seen:
            result.append(by_id.get(ident, entry))
            seen.add(ident)
    return result


def source_links(entry):
    return "<ul>" + "".join(
        f'<li><a href="{html.escape(s["url"], quote=True)}">{html.escape(s["title"])}</a>'
        f' · 核对：{html.escape(s["checked_at"][:10])}</li>'
        for s in entry["sources"]
    ) + "</ul>"


def category_answer(entry):
    sections = "".join(
        ("<h3>" + html.escape(section["title"]) + "</h3>" if section["title"] else "")
        + '<p style="white-space:pre-wrap">' + html.escape(section["content"]) + "</p>"
        for section in entry["sections"]
    )
    return (
        f'<section id="{entry["representative"]}"><h2>'
        f'<a href="{canonical_route(entry)}">{html.escape(title(entry))}</a></h2>'
        f'<p style="white-space:pre-wrap">{html.escape(entry["short_answer"])}</p>{sections}'
        f'<p class="guide-meta">资料核对：<time datetime="{html.escape(entry["checked_at_utc"], quote=True)}">'
        f'{html.escape(entry["checked_at_utc"][:10])}</time></p>'
        '<h3>来源与核对日期</h3>' + source_links(entry) + "</section>"
    )


def category_markdown(entry):
    result = f'## [{mdtext(title(entry))}]({SITE}{canonical_route(entry)})\n\n'
    result += mdtext(entry["short_answer"]) + "\n"
    for section in entry["sections"]:
        if section["title"]:
            result += "\n### " + mdtext(section["title"]) + "\n"
        result += "\n" + mdtext(section["content"]) + "\n"
    result += "\n资料核对：" + entry["checked_at_utc"][:10] + "\n\n"
    result += "\n".join(
        f'- [{mdtext(s["title"])}]({s["url"]}) · 核对：{s["checked_at"][:10]}'
        for s in entry["sources"]
    )
    return result


def update_discovery_html(public, relative, key, fragment, after_heading=False):
    target = public / relative
    if not target.is_file():
        return
    raw = target.read_text(encoding="utf-8")
    start, end = f"<!-- {key}:start -->", f"<!-- {key}:end -->"
    if not fragment and start not in raw:
        return
    block = start + fragment + end if fragment else ""
    pattern = re.escape(start) + r".*?" + re.escape(end)
    if start in raw:
        rendered, count = re.subn(pattern, lambda match: block, raw, flags=re.S)
        if count != 1:
            raise ValueError("Invalid discovery marker in " + relative)
    elif key == "faq-home-discovery" and 'id="faq-discovery"' in raw:
        rendered, count = re.subn(r'<section\b[^>]*\bid="faq-discovery"[^>]*>.*?</section>',
                                  lambda match: block, raw, count=1, flags=re.S)
        if count != 1:
            raise ValueError("Missing home discovery section")
    elif after_heading:
        rendered, count = re.subn(r"</h1>", lambda match: match[0] + block, raw, count=1)
        if not count:
            raise ValueError("Missing page heading in " + relative)
    else:
        if "</main>" not in raw:
            raise ValueError("Missing page main in " + relative)
        rendered = raw.replace("</main>", block + "</main>", 1)
    write(public, relative, rendered)


def update_discovery_markdown(public, relative, key, content):
    target = public / relative
    if not target.is_file():
        return
    raw = target.read_text(encoding="utf-8")
    start, end = f"<!-- {key}:start -->", f"<!-- {key}:end -->"
    if not content and start not in raw:
        return
    block = start + "\n" + content.rstrip() + "\n" + end if content else ""
    if start in raw:
        raw, count = re.subn(re.escape(start) + r".*?" + re.escape(end),
                            lambda match: block, raw, flags=re.S)
        if count != 1:
            raise ValueError("Invalid Markdown discovery marker in " + relative)
    else:
        raw = raw.rstrip() + "\n\n" + block
    write(public, relative, raw)


GUIDE_ENTITIES = {
    "client-downloads": ("v2rayn", "v2rayng", "shadowrocket", "clash-verge-rev", "hiddify", "shadowsocks-android", "flclash", "karing"),
    "ladder-vpn-proxy": ("network-access", "vpn", "proxy"),
    "airport-subscription-nodes": ("subscription", "proxy"),
    "free-nodes": ("subscription",),
    "subscription-conversion": ("subconverter", "sub-store", "subscription"),
    "shadowrocket-platforms": ("shadowrocket",),
    "shadowrocket-qr": ("shadowrocket",),
    "router-guide": ("router", "openwrt", "asuswrt", "asuswrt-merlin", "fancyss", "merlinclash"),
    "openwrt-tools": ("openwrt", "openclash", "passwall", "passwall2"),
    "asus-merlin": ("asuswrt", "asuswrt-merlin", "asuswrt-merlin-gnuton", "koolcenter-merlin-mod", "koolcenter-asuswrt-mod", "fancyss", "merlinclash", "amtm", "entware"),
    "v2rayn-guide": ("v2rayn",),
    "proxy-cores": ("mihomo", "xray-core", "sing-box", "v2ray-core"),
    "clash-projects": ("clash", "clash-verge-rev", "clash-meta"),
    "merlin-models": ("asuswrt", "asuswrt-merlin", "asuswrt-merlin-gnuton"),
    "ip-purity-dns-webrtc-check": ("sing-box", "mihomo", "clash-verge-rev"),
    "ios-clients-comparison": ("shadowrocket", "surge", "loon", "stash", "quantumult-x"),
    "us-apple-id-shadowrocket": ("shadowrocket",),
    "flclash-karing-singbox-clients": ("flclash", "karing", "sing-box"),
    "clash-for-android-alternatives": ("v2rayng", "flclash", "hiddify", "shadowsocks-android"),
    "proxy-no-internet-fix": ("clash-verge-rev", "v2rayn"),
    "vps-3xui-reality-vs-assistant": ("hiddify-manager", "3x-ui", "xray-core"),
    "openwrt-nikki-openclash-passwall": ("openwrt", "openclash", "passwall2"),
}

ENTITY_KIND_LABELS = {
    "client": "代理客户端",
    "core": "代理核心",
    "protocol": "传输协议",
    "transport": "传输层方案",
    "firmware": "路由器固件",
    "router_plugin": "路由器插件",
    "panel": "服务端管理面板",
    "deployment": "服务端部署工具",
    "rules": "分流规则集",
    "dns": "DNS 分流工具",
    "vpn": "VPN 工具",
    "mesh": "异地组网工具",
    "subscription": "订阅转换与管理工具",
    "package_ecosystem": "路由器软件包生态",
    "diagnostic": "网络诊断工具",
    "concept": "网络概念",
}

ENTITY_VERIFY_LABELS = {
    "primary_reviewed": "一手官方资料已核对",
    "reference_only": "公开目录参考线索",
    "historical_reference": "历史归档记录",
}

ENTITY_SIBLING_GROUPS = (
    ("asuswrt", "asuswrt-merlin", "asuswrt-merlin-gnuton", "koolcenter-merlin-mod", "fancyss", "merlinclash", "amtm", "entware"),
    ("openwrt", "openclash", "passwall", "passwall2", "mihomo", "sing-box"),
    ("shadowsocks-android", "v2rayng", "hiddify", "flclash", "clash-meta-for-android", "nekobox-for-android"),
    ("hiddify-manager", "hiddify", "3x-ui", "xray-core", "sing-box"),
    ("v2rayn", "clash-verge-rev", "flclash", "karing", "mihomo", "xray-core"),
    ("shadowrocket", "stash", "loon", "surge", "quantumult-x"),
)


def _entity_enrichment(entity, display_name, items, context_lookup, categories, names):
    """Build official project profile, related guides and sibling entity links for /answers/entity/<entity>/."""
    if not context_lookup:
        return "", "", None, None
    esc = html.escape
    lib_by_id, guides_by_slug = context_lookup
    lib_item = lib_by_id.get(entity)
    profile_html = ""
    profile_md = ""
    rich_title = None
    rich_desc = None
    about_schema = None

    if lib_item:
        name = str(lib_item.get("name") or display_name).strip()
        summary = str(lib_item.get("summary") or "").strip()
        kind_label = ENTITY_KIND_LABELS.get(lib_item.get("kind", ""), "开源网络项目")
        plats = [str(p) for p in (lib_item.get("platforms") or []) if str(p)]
        aliases = [str(a) for a in (lib_item.get("aliases") or []) if str(a) and str(a).lower() != name.lower()]
        ver = lib_item.get("verification") or {}
        v_label = ENTITY_VERIFY_LABELS.get(ver.get("status", ""), "公开资料记录")
        v_date = str(ver.get("checked_at") or "")
        v_notes = str(ver.get("notes") or "").strip()
        urls = []
        if lib_item.get("repository"):
            urls.append(("官方代码仓库", str(lib_item["repository"])))
        for u in (lib_item.get("official_urls") or []):
            su = str(u)
            if su and all(su != existing for _, existing in urls):
                urls.append(("官方说明入口", su))

        meta_rows = [f"<li><strong>项目分类：</strong>{esc(kind_label)}</li>"]
        meta_md = [f"- 项目分类：{mdtext(kind_label)}"]
        if plats:
            meta_rows.append(f"<li><strong>适用平台：</strong>{esc('、'.join(plats))}</li>")
            meta_md.append(f"- 适用平台：{mdtext('、'.join(plats))}")
        if aliases:
            meta_rows.append(f"<li><strong>常见别名：</strong>{esc('、'.join(aliases))}</li>")
            meta_md.append(f"- 常见别名：{mdtext('、'.join(aliases))}")
        date_tail = f"（核对日期：{v_date}）" if v_date else ""
        meta_rows.append(f"<li><strong>核验状态：</strong>{esc(v_label + date_tail)}</li>")
        meta_md.append(f"- 核验状态：{mdtext(v_label + date_tail)}")
        if urls:
            link_html = " · ".join(f'<a href="{esc(u, quote=True)}">{esc(lbl)} ↗</a>' for lbl, u in urls)
            link_md = " · ".join(f"[{mdtext(lbl)}]({u})" for lbl, u in urls)
            meta_rows.append(f"<li><strong>第一方官方入口：</strong>{link_html}</li>")
            meta_md.append(f"- 第一方官方入口：{link_md}")

        notes_html = f'<p class="guide-meta">核验范围说明：{esc(v_notes)}</p>' if v_notes else ""
        notes_md = f"\n核验范围说明：{mdtext(v_notes)}\n" if v_notes else ""
        profile_html = (
            f'<section class="entity-profile" id="entity-profile">'
            f'<h2>{esc(name)} 官方资料与项目定位</h2>'
            + (f"<p>{esc(summary)}</p>" if summary else "")
            + "<ul>" + "".join(meta_rows) + "</ul>"
            + notes_html
            + "</section>"
        )
        profile_md = (
            f"\n## {mdtext(name)} 官方资料与项目定位\n\n"
            + (f"{mdtext(summary)}\n\n" if summary else "")
            + "\n".join(meta_md) + "\n" + notes_md
        )
        rich_title = f"{name} 官方资料、核对要点与常见问题 | Fanqiang Guide"
        if summary:
            base_desc = f"{name}（{kind_label}）：{summary.rstrip('。')}。整理 {len(items)} 条已核对问答与官方第一方仓库入口。"
            rich_desc = base_desc if len(base_desc) <= 165 else base_desc[:162].rstrip("，、；。 ") + "。"
        same_as = [u for _, u in urls]
        schema_type = "SoftwareApplication" if lib_item.get("kind") in {"client", "core", "panel", "router_plugin", "vpn", "dns", "mesh", "deployment", "subscription"} else "Thing"
        about_schema = {"@type": schema_type, "name": name}
        if summary:
            about_schema["description"] = summary
        if same_as:
            about_schema["sameAs"] = same_as[0] if len(same_as) == 1 else same_as
        if schema_type == "SoftwareApplication" and plats:
            about_schema["operatingSystem"] = ", ".join(plats)

    guide_links_html, guide_links_md = [], []
    for slug, ents in GUIDE_ENTITIES.items():
        if entity in ents:
            if slug == "merlin-models":
                guide_links_html.append('<li><a href="/guides/merlin-models.html">Asuswrt-Merlin 与 GNUton 华硕梅林支持型号对照表（58 款）</a></li>')
                guide_links_md.append(f"- [Asuswrt-Merlin 与 GNUton 华硕梅林支持型号对照表（58 款）]({SITE}/guides/merlin-models.html)")
            else:
                g = guides_by_slug.get(slug)
                if g:
                    gt = str(g.get("title") or g.get("short_title") or slug).strip()
                    guide_links_html.append(f'<li><a href="/guides/{esc(slug, quote=True)}.html">{esc(gt)}</a></li>')
                    guide_links_md.append(f"- [{mdtext(gt)}]({SITE}/guides/{slug}.html)")
    if entity == "hiddify-manager":
        guide_links_html.append('<li><a href="/server/">Debian 12 自有 VPS 自愈服务器助手与部署对比</a></li>')
        guide_links_md.append(f"- [Debian 12 自有 VPS 自愈服务器助手与部署对比]({SITE}/server/)")

    sibling_html, sibling_md = [], []
    seen_sibs = {entity}
    for group in ENTITY_SIBLING_GROUPS:
        if entity in group:
            for sib in group:
                if sib not in seen_sibs and sib in categories:
                    seen_sibs.add(sib)
                    sibling_html.append(f'<li><a href="/answers/entity/{esc(sib, quote=True)}/">{esc(names[sib])}常见问题</a>（{len(categories[sib])}）</li>')
                    sibling_md.append(f"- [{mdtext(names[sib])}常见问题]({SITE}/answers/entity/{sib}/)（{len(categories[sib])}）")

    related_html = ""
    related_md = ""
    if guide_links_html or sibling_html:
        parts_h = ['<section class="entity-related" id="entity-related"><h2>延伸教程与关联工具</h2>']
        parts_m = ["\n## 延伸教程与关联工具\n"]
        if guide_links_html:
            parts_h.append("<h3>相关专题指南</h3><ul>" + "".join(guide_links_html) + "</ul>")
            parts_m.append("\n".join(guide_links_md))
        if sibling_html:
            parts_h.append("<h3>同生态工具常见问题</h3><ul>" + "".join(sibling_html) + "</ul>")
            parts_m.append("\n".join(sibling_md))
        parts_h.append('<p>需要让自己的 AI 按设备条件继续核对与配置？<a href="/ai/#device-setup">接入公共知识 MCP 或获取工程书</a>。</p></section>')
        parts_m.append(f"\n[接入公共知识 MCP 或获取工程书]({SITE}/ai/#device-setup)")
        related_html = "".join(parts_h)
        related_md = "\n\n".join(parts_m) + "\n"

    return profile_html, related_html, (profile_md, related_md), (rich_title, rich_desc, about_schema)


def guide_answers(entries, entities):
    candidates = [entry for entry in canonical_entries(entries)
                  if set(entry["entities"]) & set(entities)]
    # Prefer a range of existing question intents over many versions of one intent.
    candidates.sort(key=lambda entry: (len(entry["facets"]), title(entry), entry["faq_id"]))
    chosen, seen_intents = [], set()
    for entry in candidates:
        if entry["intent"] not in seen_intents:
            chosen.append(entry)
            seen_intents.add(entry["intent"])
        if len(chosen) == 6:
            return chosen
    chosen_ids = {entry["faq_id"] for entry in chosen}
    return (chosen + [entry for entry in candidates if entry["faq_id"] not in chosen_ids])[:6]


def add_answer_discovery(public, entries, categories, names):
    preferred = ("openwrt", "openclash", "shadowrocket", "v2rayn",
                 "clash-verge-rev", "sing-box", "asuswrt-merlin", "subscription")
    featured = [entity for entity in preferred if entity in categories]
    featured += [entity for entity in sorted(categories, key=lambda value: names[value].casefold())
                 if entity not in featured]
    featured = featured[:8]
    topics = '<ul class="related-links">' + "".join(
        f'<li><a href="/answers/entity/{entity}/">{html.escape(names[entity])}常见问题</a></li>'
        for entity in featured
    ) + "</ul>"
    topic_md = "\n".join(
        f'- [{mdtext(names[entity])}常见问题]({SITE}/answers/entity/{entity}/)'
        for entity in featured
    )
    home = (
        '<section class="section wrap faq-discovery" id="faq-discovery" aria-labelledby="faq-discovery-title">'
        '<div class="faq-discovery-inner"><div><p class="mini-label">公开问答 / 官方参考</p>'
        '<h2 id="faq-discovery-title">按工具与主题<span class="faq-title-tail">查阅问答</span></h2>'
        '<p>按工具和主题查答案，沿出处核对官方资料。</p></div>'
        '<a class="button button-primary" href="/answers/">浏览全部问答 ↗</a></div>'
        + topics + '</section>'
    )
    update_discovery_html(public, "index.html", "faq-home-discovery", home)
    update_discovery_markdown(public, "index.md", "faq-topic-discovery",
                              "## 按工具阅读常见问题\n\n" + topic_md)
    ai = ('<section class="guide-body" id="faq-ai-discovery"><h2>常见问题与官方参考</h2>'
          '<p>按工具阅读已审核的答案、来源和资料核对日期。'
          '<a href="/answers/">浏览全部常见问题</a></p>' + topics + '</section>')
    update_discovery_html(public, "ai/index.html", "faq-ai-discovery", ai, after_heading=True)
    update_discovery_markdown(public, "ai/index.md", "faq-topic-discovery",
                              "## 按工具阅读常见问题\n\n" + topic_md)
    for slug, entities in GUIDE_ENTITIES.items():
        chosen = guide_answers(entries, entities)
        if not chosen:
            update_discovery_html(public, "guides/" + slug + ".html", "faq-guide-discovery", "")
            update_discovery_markdown(public, "guides/" + slug + ".md", "faq-guide-discovery", "")
            continue
        links = '<ul>' + "".join(
            f'<li><a href="{canonical_route(entry)}">{html.escape(title(entry))}</a>'
            f'<p>{html.escape(entry["short_answer"])}</p></li>' for entry in chosen
        ) + '</ul>'
        block = ('<section class="guide-body" id="faq-guide-discovery">'
                 '<h2>相关问题与官方参考</h2>' + links + '</section>')
        update_discovery_html(public, "guides/" + slug + ".html", "faq-guide-discovery", block)
        markdown = "## 相关问题与官方参考\n\n" + "\n\n".join(
            f'### [{mdtext(title(entry))}]({SITE}{canonical_route(entry)})\n\n'
            + mdtext(entry["short_answer"]) for entry in chosen
        )
        update_discovery_markdown(public, "guides/" + slug + ".md", "faq-guide-discovery", markdown)
    return [relative for relative in ("index.html", "ai/index.html",
            *("guides/" + slug + ".html" for slug, entities in GUIDE_ENTITIES.items()
              if guide_answers(entries, entities)))
            if (public / relative).is_file()]


def build_faq_pages(public, source, page):
    public = Path(public)
    entries, aliases = load_answers(source)
    representatives = {}
    groups = defaultdict(list)
    for entry in entries:
        key = equivalent_key(entry)
        entry["representative"] = representatives.setdefault(key, entry["faq_id"])
        groups[key].append(entry)
    for group in groups.values():
        if len(group) > 1:
            shortest = min(group, key=lambda e: (len(e["facets"]), len(e["canonical_question"]), e["faq_id"]))
            if shortest["intent"] == "how_to_use":
                names = [GENERIC_NAMES.get(e) or (aliases.get(e) or [e])[0] for e in shortest["entities"]]
                heading = "、".join(names) + "：使用前的核对事项与官方资料"
            else:
                heading = title(shortest)
            for entry in group:
                entry["display_title"] = heading
    ownership = public / "data/faq-pages.json"
    previous = json.loads(ownership.read_text(encoding="utf-8")) if ownership.exists() else {}
    current_ids = {e["faq_id"] for e in entries}
    current_entities = {entity for e in entries for entity in (e["entities"] or ["general"])}
    obsolete = ["answers/" + item["faq_id"] for item in previous.get("entries", []) if isinstance(item, dict) and isinstance(item.get("faq_id"), str) and ID.fullmatch(item["faq_id"]) and item["faq_id"] not in current_ids]
    obsolete += ["answers/entity/" + ident for ident in previous.get("entity_ids", []) if isinstance(ident, str) and ENTITY.fullmatch(ident) and ident not in current_entities]
    for relative in obsolete:
        directory = public / relative
        for name in ("index.html", "index.md", "index.html.gz", "index.md.gz"):
            target = directory / name
            if target.is_file():
                target.unlink()
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
    context_lookup = None
    lib_file, guides_file = public / "data/library.json", public / "data/guides.json"
    if lib_file.is_file() and guides_file.is_file():
        lib_items = json.loads(lib_file.read_text(encoding="utf-8")).get("items", [])
        guide_topics = json.loads(guides_file.read_text(encoding="utf-8")).get("topics", [])
        context_lookup = (
            {item["id"]: item for item in lib_items if isinstance(item, dict) and "id" in item},
            {g["slug"]: g for g in guide_topics if isinstance(g, dict) and "slug" in g},
        )
    categories = defaultdict(list)
    for entry in entries:
        rendered, markdown = render_answer(entry, entries, page, context_lookup=context_lookup)
        write(public, "answers/" + entry["faq_id"] + "/index.html", rendered)
        write(public, "answers/" + entry["faq_id"] + "/index.md", markdown)
        for entity in entry["entities"] or ["general"]:
            categories[entity].append(entry)
    categories = {entity: canonical_entries(items) for entity, items in categories.items()}
    dates = {SITE + route(e): e["checked_at_utc"] for e in entries if e["faq_id"] == e["representative"]}
    newest = max((e["checked_at_utc"] for e in entries), default=None)
    names = {entity: GENERIC_NAMES.get(entity) or (aliases.get(entity) or [entity])[0] for entity in categories}
    for entity in sorted(categories):
        path = "/answers/entity/" + entity + "/"
        heading = names[entity] + "常见问题"
        items = sorted(categories[entity], key=lambda e: (e["intent"], title(e), e["faq_id"]))
        cards = "".join(category_answer(entry) for entry in items)
        prof_h, rel_h, md_pair, meta_tup = _entity_enrichment(entity, names[entity], items, context_lookup, categories, names)
        page_title = (meta_tup[0] if meta_tup and meta_tup[0] else heading + " | Fanqiang Guide")
        entity_desc = (meta_tup[1] if meta_tup and meta_tup[1] else f"{heading}与官方参考资料：整理 {len(items)} 条已核对问答，涵盖安装下载、适用平台、配置要点与一手出处。")
        col_schema = {"@type": "CollectionPage", "name": heading, "description": entity_desc, "url": SITE + path, "inLanguage": "zh-CN"}
        if meta_tup and meta_tup[2]:
            col_schema["about"] = meta_tup[2]
        bc_schema = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "翻墙指南", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": "常见问题", "item": SITE + "/answers/"},
                {"@type": "ListItem", "position": 3, "name": heading, "item": SITE + path},
            ],
        }
        body = f'<main id="main" class="wrap guide-main"><nav class="breadcrumbs" aria-label="面包屑"><a href="/">翻墙指南</a><span>/</span><a href="/answers/">常见问题</a><span>/</span><span>{html.escape(heading)}</span></nav><h1>{html.escape(heading)}</h1><p class="guide-summary">直接阅读相关问题的审核答案，沿每条来源核对资料；问题标题链接到独立答案。</p><div class="guide-body">{prof_h}{cards}{rel_h}</div></main>'
        write(public, path.strip("/") + "/index.html", structured_html(page(page_title, entity_desc, path, body, [col_schema, bc_schema], path + "index.md")))
        md_prof = md_pair[0] if md_pair else ""
        md_rel = md_pair[1] if md_pair else ""
        write(public, path.strip("/") + "/index.md", "# " + mdtext(heading) + "\n" + md_prof + "\n" + "\n\n".join(category_markdown(entry) for entry in items) + "\n" + md_rel + "\n[全部常见问题](" + SITE + "/answers/)")
        dates[SITE + path] = max(e["checked_at_utc"] for e in items)
    links = "<ul>" + "".join(f'<li><a href="/answers/entity/{entity}/">{html.escape(names[entity])}</a>（{len(categories[entity])}）</li>' for entity in sorted(categories, key=lambda e: names[e].casefold())) + "</ul>"
    heading = "常见问题与官方参考"
    body = f'<main id="main" class="wrap guide-main"><nav class="breadcrumbs"><a href="/">翻墙指南</a></nav><h1>{heading}</h1><p class="guide-summary">按工具和主题查阅问题答案，沿来源阅读官方资料。</p>{links}</main>'
    answers_index_desc = f"翻墙与科学上网常见问题汇总：按 {len(categories)} 类客户端、路由器固件、代理核心与订阅协议查阅 {len(representatives)} 条已核对问答及官方来源。"
    write(public, "answers/index.html", structured_html(page(heading + " | Fanqiang Guide", answers_index_desc, "/answers/", body, [{"@type": "CollectionPage", "name": heading, "url": SITE + "/answers/"}], "/answers/index.md")))
    write(public, "answers/index.md", "# " + heading + "\n\n按工具和主题查阅问题答案，沿来源阅读官方资料。\n\n" + "\n".join(f'- [{mdtext(names[entity])}]({SITE}/answers/entity/{entity}/)' for entity in sorted(categories)))
    if newest:
        dates[SITE + "/answers/"] = newest
    ET.register_namespace("", NS)
    sitemap = ET.fromstring((public / "sitemap.xml").read_text(encoding="utf-8"))
    for node in list(sitemap):
        location = node.find(f"{{{NS}}}loc")
        if location is not None and (location.text or "").startswith(SITE + "/answers/"):
            sitemap.remove(node)
    answers_sitemap = ET.Element(f"{{{NS}}}urlset")
    for location, modified in sorted(dates.items()):
        targets = (answers_sitemap,) if HASH_FAQ_ROUTE.search(location) else (sitemap, answers_sitemap)
        for parent in targets:
            node = ET.SubElement(parent, f"{{{NS}}}url")
            ET.SubElement(node, f"{{{NS}}}loc").text = location
            ET.SubElement(node, f"{{{NS}}}lastmod").text = modified
    for name, root in (("sitemap.xml", sitemap), ("sitemap-answers.xml", answers_sitemap)):
        write(public, name, '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode"))
    discovery = {
        "llms.txt": "- [常见问题与官方参考](" + SITE + "/answers/)：按软件与设备分类的中文答案，每页附官方来源、核对日期和 Markdown 阅读版本。",
        "ai/index.md": "- [常见问题与官方参考](" + SITE + "/answers/)：按软件与设备阅读答案及官方参考资料。",
        "index.md": "## 翻墙与科学上网常见问题\n\n[按软件、设备和需求阅读答案](" + SITE + "/answers/)；每页保留官方参考资料和相关问题。",
    }
    for name, entry in discovery.items():
        previous = (public / name).read_text(encoding="utf-8")
        if SITE + "/answers/" not in previous:
            write(public, name, previous.rstrip() + "\n\n" + entry)
    changed_paths = add_answer_discovery(public, entries, categories, names)
    write(public, "llms-full.txt", (public / "ai/index.md").read_text(encoding="utf-8"))
    catalog = public / ".well-known/ai-catalog.json"
    obj = json.loads(catalog.read_text(encoding="utf-8"))
    identifier = "urn:air:fanqiang.guide:resource:answers"
    obj["entries"] = [e for e in obj["entries"] if e.get("identifier") != identifier] + [{"identifier": identifier, "displayName": heading, "type": "text/html", "url": SITE + "/answers/"}]
    write(public, ".well-known/ai-catalog.json", json.dumps(obj, ensure_ascii=False, indent=2))
    changed_paths += ["answers/index.html"] + [
        "answers/entity/" + entity + "/index.html" for entity in sorted(categories)
    ]
    normalize_sitemaps(public, changed_paths=changed_paths)
    result = {"version": "1.0", "pages": len(entries), "canonical_pages": len(representatives), "entity_directories": len(categories), "sitemap_urls": len(dates), "source_sha256": hashlib.sha256(Path(source).read_bytes()).hexdigest()}
    write(public, "data/faq-pages.json", json.dumps({**result, "entity_ids": sorted(current_entities), "entries": [{"faq_id": e["faq_id"], "title": title(e), "url": SITE + route(e), "canonical": SITE + "/answers/" + e["representative"] + "/"} for e in entries]}, ensure_ascii=False, indent=2))
    return result


def normalize_external_anchors(raw: str, own_prefix: str = SITE) -> str:
    tag_re = re.compile(r"<a\b([^>]*?)>", re.I)
    href_re = re.compile(r'\bhref="([^"]*)"', re.I)
    strip_re = re.compile(r'\s+\b(?:target|rel)="[^"]*"', re.I)

    def fix_tag(m: re.Match) -> str:
        attrs = m.group(1)
        hm = href_re.search(attrs)
        if not hm:
            return m.group(0)
        href = hm.group(1)
        if not href.startswith(("https://", "http://")) or href.startswith(own_prefix):
            return m.group(0)
        cleaned = strip_re.sub("", attrs)
        if "bandwagonhost.cloud" in href:
            return f'<a{cleaned} target="_blank" rel="sponsored noopener noreferrer">'
        return f'<a{cleaned} target="_blank" rel="noopener noreferrer">'

    parts = re.split(r"(<script\b[^>]*>.*?</script>)", raw, flags=re.I | re.S)
    for idx in range(0, len(parts), 2):
        parts[idx] = tag_re.sub(fix_tag, parts[idx])
    return "".join(parts)


def finalize_seo_surface(public: Path, guides: list[dict]) -> None:
    for html_file in sorted(public.rglob("*.html")):
        if html_file.name.startswith("google") and "<head>" not in html_file.read_text(encoding="utf-8"):
            continue
        orig = html_file.read_text(encoding="utf-8")
        fixed = normalize_external_anchors(orig, SITE)
        if fixed != orig:
            html_file.write_text(fixed, encoding="utf-8", newline="\n")

    date_map = {
        SITE + "/": "2026-12-16",
        SITE + "/ai/": "2026-12-16",
        SITE + "/server/": "2026-12-16",
        SITE + "/guides/index.html": "2026-12-16",
        SITE + "/guides/about.html": "2026-12-16",
        SITE + "/guides/library.html": "2026-12-02",
        SITE + "/guides/merlin-models.html": "2026-12-31",
        SITE + "/diagnostics/": "2026-11-03",
    }
    for g in guides:
        date_map[f"{SITE}/guides/{g['slug']}.html"] = g.get("updated_at") or g.get("published_at") or "2026-11-02"

    ET.register_namespace("", NS)
    sm_path = public / "sitemap.xml"
    root = ET.fromstring(sm_path.read_bytes())
    seen_locs = set()
    for node in list(root):
        loc_el = node.find(f"{{{NS}}}loc")
        if loc_el is None or not loc_el.text:
            continue
        loc = loc_el.text.strip()
        seen_locs.add(loc)
        lm_el = node.find(f"{{{NS}}}lastmod")
        if lm_el is None:
            lm_el = ET.SubElement(node, f"{{{NS}}}lastmod")
        if loc in date_map:
            lm_el.text = date_map[loc]
        elif not (lm_el.text or "").strip():
            lm_el.text = "2026-11-02"

    diag_url = SITE + "/diagnostics/"
    if diag_url not in seen_locs:
        node = ET.SubElement(root, f"{{{NS}}}url")
        ET.SubElement(node, f"{{{NS}}}loc").text = diag_url
        ET.SubElement(node, f"{{{NS}}}lastmod").text = date_map[diag_url]

    sm_path.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n")


def bundle_page_stylesheets(public: Path) -> dict:
    """Merge sequential local /assets/*.css tags per HTML page into one hashed bundle."""
    link_re = re.compile(r'<link\b(?=[^>]*\brel=["\']stylesheet["\'])(?=[^>]*\bhref=["\'](/assets/[^"\'?#]+\.css)(?:\?[^"\']*)?["\'])[^>]*>', re.I)
    bundle_cache: dict[tuple[str, ...], str] = {}
    bundled_pages = 0
    for target in sorted(public.rglob("*.html")):
        if target.name.startswith("google") and target.name.endswith(".html"):
            continue
        raw = target.read_text(encoding="utf-8")
        matches = list(link_re.finditer(raw))
        if len(matches) < 2:
            continue
        ordered_paths: list[str] = []
        valid_matches = []
        for m in matches:
            rel = m.group(1).lstrip("/")
            css_file = public / rel
            if not css_file.is_file():
                continue
            valid_matches.append(m)
            if rel not in ordered_paths:
                ordered_paths.append(rel)
        if len(valid_matches) < 2 or not ordered_paths:
            continue
        key = tuple(ordered_paths)
        bundle_href = bundle_cache.get(key)
        if bundle_href is None:
            parts = []
            for rel in ordered_paths:
                parts.append((public / rel).read_text(encoding="utf-8").strip())
            combined = ("\n".join(parts) + "\n").encode("utf-8")
            digest = hashlib.sha256(combined).hexdigest()[:12]
            bundle_rel = f"assets/bundle-{digest}.css"
            (public / bundle_rel).write_bytes(combined)
            (public / (bundle_rel + ".gz")).write_bytes(gzip.compress(combined, compresslevel=9, mtime=0))
            bundle_href = "/" + bundle_rel
            bundle_cache[key] = bundle_href
        out = []
        cursor = 0
        for idx, m in enumerate(valid_matches):
            out.append(raw[cursor:m.start()])
            if idx == 0:
                out.append(f'<link rel="stylesheet" href="{bundle_href}">')
            cursor = m.end()
        out.append(raw[cursor:])
        target.write_text("".join(out), encoding="utf-8", newline="\n")
        bundled_pages += 1
    return {"bundles": len(bundle_cache), "pages": bundled_pages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    options = parser.parse_args()
    directory = Path(__file__).resolve().parent
    # The base builder runs once. Its page function is then used without importing
    # that executable script into another build or changing the live checkout.
    sys.path.insert(0, str(directory))
    base = runpy.run_path(str(directory / "build-site-v1.4-2026-09-13.py"))
    result = build_faq_pages(directory / "public", options.source, base["page"])
    from research_pages import build_research_pages, add_research_discovery
    build_research_pages(directory / "public", directory.parents[1] / "research/publications.json",
                         base["page"])
    from server_assistant import build_server_page, add_server_discovery
    build_server_page(directory / "public", base["page"], directory.parent / "server")
    base["inject_ga4_into_final_html"]()
    from reader_layout import apply_reader_layout
    apply_reader_layout(directory / "public", base["header"](), base["footer"]())
    add_server_discovery(directory / "public")
    add_research_discovery(directory / "public")
    from guide_research_links import add_ai_method_reports, load_report_index
    add_ai_method_reports(directory / "public", load_report_index(directory.parents[1] / "research/publications.json"))
    finalize_seo_surface(directory / "public", base["guides"])
    bundle_page_stylesheets(directory / "public")
    manifest = {}
    for target in sorted((directory / "public").rglob("*")):
        if target.is_file() and target.suffix != ".gz":
            relative = target.relative_to(directory / "public").as_posix()
            manifest[relative] = hashlib.sha256(target.read_bytes()).hexdigest()
            if target.suffix in (".html", ".md", ".json", ".txt", ".xml", ".css") or target.with_name(target.name + ".gz").exists():
                target.with_name(target.name + ".gz").write_bytes(gzip.compress(target.read_bytes(), mtime=0))
    (directory / "release-manifest-v1.4-2026-09-13.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
