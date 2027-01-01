"""Deterministic 10-page zero-duplication data, hardware compatibility & DOI hub builder for GitHub Pages.

Generates 9 standalone, self-canonicalized reference/dataset/tool subpages alongside
apps/pages/index.html (total 10 canonical pages) so jasperyubo.github.io/Fanqiang-Guide/
owns unique structured datasets, router compatibility matrices, daily upstream freshness
monitoring, standalone browser leak checks, and Zenodo DOI catalogs with ZERO duplication
of fanqiang.guide's narrative guides and clean, varied topical links.
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
import runpy
import shutil

ROOT = Path(__file__).resolve().parents[1]
PAGES_DIR = ROOT / "apps/pages"
PAGES_BASE = "https://jasperyubo.github.io/Fanqiang-Guide/"
MAIN_BASE = "https://fanqiang.guide/"
GA4_ID = "G-V0RLGGS7FB"
GSC_TAG = "0LlX6dbNInuEYaZql-iJcaSGNzM01ff6TfBkJbING8c"
SOCIAL_ALT = "Fanqiang Guide 华润开源工具目录、梅林与 fancyss 硬件兼容矩阵、每日活性监控与 Zenodo DOI 开放数据"
TODAY = "2026-12-31"

KIND_LABELS = {
    "client": "客户端",
    "core": "代理内核",
    "protocol": "传输协议",
    "transport": "传输层",
    "router_firmware": "路由器固件",
    "firmware": "路由器固件",
    "router_plugin": "路由器插件",
    "ruleset": "分流规则",
    "rules": "分流规则",
    "dns": "DNS 工具",
    "concept": "网络概念",
    "subscription_tool": "订阅工具",
    "subscription": "订阅工具",
    "panel": "管理面板",
    "deployment": "服务端部署",
    "vpn": "VPN 协议与工具",
    "mesh": "异地组网",
    "diagnostic": "网络诊断",
    "package_ecosystem": "软件包生态",
    "browser_extension": "浏览器扩展",
    "directory": "索引目录",
    "historical": "历史归档",
    "library": "开发库",
}

VERIFY_LABELS = {
    "primary_reviewed": "一手仓库已核对",
    "reference_only": "目录线索",
    "historical_reference": "历史归档",
}

EXTRA_DOIS = [
    {
        "num": "09",
        "kind": "开放数据集 (Dataset)",
        "title": "Fanqiang Guide Open Proxy Ecosystem Catalog: 314 Source-Verified Clients, Cores, Protocols, and Rulesets",
        "summary": "收录 314 条客户端、代理核心、传输协议、DNS 工具与规则集的结构化核验目录，支持 Google Dataset Search 检索与 JSON 复现。",
        "doi": "10.5281/zenodo.24876802",
        "main_url": MAIN_BASE + "guides/library.html",
        "main_label": "314 条开源代理资料库主站核验页",
        "local_url": "./tools-catalog.html",
        "local_label": "314 条工具在线检索表",
    },
    {
        "num": "10",
        "kind": "开放数据集 (Dataset)",
        "title": "Asuswrt-Merlin, GNUton, and KoolCenter Router Firmware and Architecture Compatibility Dataset",
        "summary": "涵盖 58 条华硕梅林与 GNUton 型号修订支持记录及 56 行软件中心架构匹配表，严格区分固件支持声明与真机实测。",
        "doi": "10.5281/zenodo.24876806",
        "main_url": MAIN_BASE + "guides/merlin-models.html",
        "main_label": "58 款华硕梅林支持型号主站对照表",
        "local_url": "./merlin-routers.html",
        "local_label": "58 款梅林型号检索表",
    },
    {
        "num": "11",
        "kind": "开源软件归档 (Software v2.7.0)",
        "title": "Fanqiang Guide: MCP Knowledge Service, Device Setup Engineering Books, and Self-Healing VPS Assistant",
        "summary": "公共只读 MCP 知识服务、纯英文 iLang v5.0 设备工程书与 Debian 12 自愈服务器助手完整发行快照。",
        "doi": "10.5281/zenodo.24876810",
        "main_url": MAIN_BASE + "ai/",
        "main_label": "远程 MCP 与工程书主站说明",
        "local_url": "./mcp-engineering-books.html",
        "local_label": "MCP 协议与 4 本工程书规格页",
    },
]


def nodash(val: object) -> str:
    s = str(val)
    if s.startswith(("http://", "https://", "./", "../", "/")):
        return s
    return s.replace("——", "，").replace("\u2014", " -> ").replace("\u2013", "-").replace("！", "。").replace("「", "“").replace("」", "”")


def ext_attrs(url: str) -> str:
    if not url.startswith(("https://", "http://")) or url.startswith(PAGES_BASE):
        return ""
    if "bandwagonhost.cloud" in url:
        return ' target="_blank" rel="sponsored noopener noreferrer"'
    if url.startswith(MAIN_BASE):
        return ' target="_blank" rel="noopener"'
    return ' target="_blank" rel="noopener noreferrer"'


def normalize_pages_anchors(raw: str) -> str:
    tag_re = re.compile(r"<a\b([^>]*?)>", re.I)
    href_re = re.compile(r'\bhref="([^"]*)"', re.I)
    strip_re = re.compile(r'\s+\b(?:target|rel)="[^"]*"', re.I)

    def fix_tag(m: re.Match) -> str:
        attrs = m.group(1)
        hm = href_re.search(attrs)
        if not hm:
            return m.group(0)
        href = hm.group(1)
        if not href.startswith(("https://", "http://")) or href.startswith(PAGES_BASE):
            return m.group(0)
        cleaned = strip_re.sub("", attrs)
        if "bandwagonhost.cloud" in href:
            return f'<a{cleaned} target="_blank" rel="sponsored noopener noreferrer">'
        if href.startswith(MAIN_BASE):
            return f'<a{cleaned} target="_blank" rel="noopener">'
        return f'<a{cleaned} target="_blank" rel="noopener noreferrer">'

    parts = re.split(r"(<script\b[^>]*>.*?</script>)", raw, flags=re.I | re.S)
    for idx in range(0, len(parts), 2):
        parts[idx] = tag_re.sub(fix_tag, parts[idx])
    return "".join(parts)


def e(val: object) -> str:
    return html.escape(nodash(val), quote=True)


def clamp_desc(text: str) -> str:
    clean = " ".join(nodash(text).split())
    if len(clean) <= 155:
        return clean
    return clean[:152].rstrip("，、；。 ") + "。"


def ga4_block() -> str:
    return (
        f'  <script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script>\n'
        "  <script>\n"
        "    window.dataLayer = window.dataLayer || [];\n"
        "    function gtag(){dataLayer.push(arguments);}\n"
        "    gtag('js', new Date());\n"
        f"    gtag('config', '{GA4_ID}');\n"
        "  </script>"
    )


def shell(
    *,
    canonical_path: str,
    title: str,
    description: str,
    body_html: str,
    jsonld_obj: dict,
    css_ver: str,
    js_ver: str,
) -> str:
    canonical = PAGES_BASE + canonical_path
    social_img = PAGES_BASE + "social-card-v1.0.png"
    description = clamp_desc(description)
    title_clean = nodash(title)
    assert 10 <= len(title_clean) <= 90, f"Title length out of range ({len(title_clean)}): {title_clean}"
    assert 40 <= len(description) <= 200, f"Description length out of range ({len(description)}): {description}"
    ld_raw = (
        json.dumps(jsonld_obj, ensure_ascii=False, indent=2)
        .replace("</", "<\\/")
        .replace("——", "，")
        .replace("\u2014", " -> ")
        .replace("\u2013", "-")
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
{ga4_block()}
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title_clean)}</title>
  <meta name="description" content="{e(description)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="theme-color" content="#f5f5f7">
  <meta name="google-site-verification" content="{GSC_TAG}">
  <link rel="canonical" href="{e(canonical)}">
  <link rel="icon" type="image/png" sizes="96x96" href="./favicon.png">
  <link rel="stylesheet" href="./style.css?v={css_ver}">
  <link rel="sitemap" type="application/xml" title="Sitemap" href="./sitemap.xml">
  <script src="./script.js?v={js_ver}" defer></script>
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Fanqiang Guide">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:title" content="{e(title_clean)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(canonical)}">
  <meta property="og:image" content="{e(social_img)}">
  <meta property="og:image:type" content="image/png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{e(SOCIAL_ALT)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(title_clean)}">
  <meta name="twitter:description" content="{e(description)}">
  <meta name="twitter:image" content="{e(social_img)}">
  <meta name="twitter:image:alt" content="{e(SOCIAL_ALT)}">
  <script type="application/ld+json">
{ld_raw}
  </script>
</head>
<body>
  <a class="skip-link" href="#main">跳到主要内容</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="./" aria-label="Fanqiang Guide 开放数据与兼容矩阵首页">
        <svg class="brand-mark" width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="9" fill="currentColor"/><path d="M11 25V11h15M11 18h11" fill="none" stroke="white" stroke-width="3" stroke-linecap="square"/></svg>
        <span>Fanqiang Guide<small>开放数据与硬件兼容库</small></span>
      </a>
      <nav class="main-nav" aria-label="主导航">
        <a href="./merlin-routers.html">梅林型号表</a>
        <a href="./fancyss-packages.html">fancyss 包型</a>
        <a href="./tools-catalog.html">314 工具库</a>
        <a href="./client-releases.html">客户端发行</a>
        <a href="./source-freshness.html">活性监控</a>
        <a href="./research-dois.html">11 项 DOI</a>
        <a class="main-site-link" href="{MAIN_BASE}">访问主站指南 <span aria-hidden="true">↗</span></a>
      </nav>
    </div>
  </header>
{body_html}
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <div><strong>Fanqiang Guide 开放数据与速查门户</strong><p>GitHub Pages 托管独立开放数据集、硬件兼容表与浏览器自检工具，不重复主站教程正文。</p></div>
      <nav aria-label="页脚导航">
        <a href="./">门户首页</a>
        <a href="./merlin-routers.html">58 款梅林型号</a>
        <a href="./fancyss-packages.html">fancyss 矩阵</a>
        <a href="./router-firmware-matrix.html">90 条固件分支</a>
        <a href="./tools-catalog.html">314 工具库</a>
        <a href="./ip-leak-check.html">IP 泄露自检</a>
        <a href="./sitemap.xml">站点地图</a>
      </nav>
    </div>
    <div class="wrap footer-controls">
      <span>MIT Open Data &amp; Hardware Matrix</span>
      <span class="theme-pills" role="group" aria-label="切换浅色或深色主题">
        <button type="button" data-pages-theme="light" aria-pressed="false">浅色</button>
        <button type="button" data-pages-theme="dark" aria-pressed="false">深色</button>
        <button type="button" data-pages-theme="system" aria-pressed="true">跟随系统</button>
      </span>
      <button type="button" class="back-top-btn" data-back-top>返回顶部 ↑</button>
    </div>
  </footer>
</body>
</html>
"""


def load_all_inputs() -> dict:
    lib_raw = json.loads((ROOT / "apps/lookup/runtime/library.json").read_text(encoding="utf-8"))
    lib_items = lib_raw["items"] if isinstance(lib_raw, dict) else lib_raw
    lib_by_id = {row["id"]: row for row in lib_items}
    merlin_items = json.loads((ROOT / "apps/site/public/data/merlin-models.json").read_text(encoding="utf-8"))["items"]
    router_compat = json.loads((ROOT / "data/router-compatibility.json").read_text(encoding="utf-8"))
    client_comp = json.loads((ROOT / "apps/site/public/data/client-comparison.json").read_text(encoding="utf-8"))
    freshness = json.loads((ROOT / "data/source-freshness.json").read_text(encoding="utf-8"))
    pubs = json.loads((ROOT / "research/publications.json").read_text(encoding="utf-8"))["publications"]
    setup_ns = runpy.run_path(str(ROOT / "apps/lookup/runtime/setup_book.py"))
    server_card = json.loads((ROOT / "apps/lookup/runtime/server-card.json").read_text(encoding="utf-8"))
    return {
        "lib_by_id": lib_by_id,
        "merlin_items": merlin_items,
        "router_compat": router_compat,
        "client_comp": client_comp,
        "freshness": freshness,
        "pubs": pubs,
        "books": setup_ns["book_catalog"]()["books"],
        "server_card": server_card,
    }


def build_tools_catalog_page(lib_by_id: dict[str, dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "tools-catalog.html"
    canonical = PAGES_BASE + rel_path
    items = list(lib_by_id.values())
    title = f"开源代理生态目录与官方仓库核对库（{len(items)} 条）｜Fanqiang Guide"
    description = f"实时检索 {len(items)} 款开源代理客户端、Mihomo、sing-box、Xray 核心、路由器插件与分流规则集，直达第一方 GitHub 仓库并附 Zenodo 开放数据集 DOI。"
    kinds = sorted({row.get("kind", "other") for row in items})
    kind_opts = "".join(f'<option value="{e(k)}">{e(KIND_LABELS.get(k, k))}</option>' for k in kinds)

    cards = []
    for row in items:
        k = row.get("kind", "other")
        k_label = KIND_LABELS.get(k, k)
        v_status = (row.get("verification") or {}).get("status", "unknown")
        v_label = VERIFY_LABELS.get(v_status, "公开记录")
        plats = "、".join(row.get("platforms") or ["通用"])
        up_url = row.get("repository") or (row.get("official_urls") or [row.get("source_url", MAIN_BASE + "guides/library.html")])[0]
        checked = (row.get("verification") or {}).get("checked_at") or ""
        search_blob = " ".join([row.get("name", ""), row.get("id", ""), " ".join(row.get("aliases") or []), plats, row.get("summary", "")])
        meta_tail = f" · 核对 {e(checked)}" if checked else ""
        cards.append(
            f'<article class="cat-item" id="item-{e(row["id"])}" data-filter-item data-kind="{e(k)}" data-search="{e(search_blob)}">'
            f'<div class="cat-top"><span>{e(k_label)} · {e(plats)}</span><span class="cat-badge">{e(v_label)}</span></div>'
            f'<h3>{e(row["name"])}</h3>'
            f'<p>{e(row.get("summary") or "收录于开源目录快照，详见第一方仓库说明。")}</p>'
            f'<p class="src-bar"><a href="{e(up_url)}">官方源码与文档 ↗</a>{meta_tail}</p>'
            f"</article>"
        )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>314 条开源代理生态目录</span>
        </nav>
        <p class="eyebrow">OPEN ECOSYSTEM DATASET · DOI 10.5281/zenodo.24876802</p>
        <h1>开源代理生态目录与第一方仓库核对库（{len(items)} 条）</h1>
        <p class="sub-lead">按名称、旧仓库别名、操作系统或分类实时过滤全部 {len(items)} 条公开记录，每张卡片直接指向第一方 GitHub 仓库或官方文档，便于核对来源与复现 JSON 数据集。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="./data/library.json">下载完整 JSON 数据集</a>
          <a class="button button-soft" href="./client-releases.html">按架构查看主流客户端发行包 →</a>
          <a class="button button-soft" href="./source-freshness.html">查看上游仓库每日活性监控 →</a>
          <a class="button button-soft" href="https://doi.org/10.5281/zenodo.24876802">Zenodo DOI ↗</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px">
      <div class="sub-card" style="margin-bottom:28px">
        <h2 style="font-size:18px;margin-bottom:10px">高频工具核对与专题延伸</h2>
        <p style="margin-bottom:12px">本页仅保留结构化目录与第一方链接；如需分步排障说明或对比教程，可按主题查阅对应专题页：</p>
        <div class="related-links">
          <a href="{MAIN_BASE}guides/library.html">浏览 314 条完整属性检索表 ↗</a>
          <a href="{MAIN_BASE}answers/entity/shadowsocks-android/">Shadowsocks Android 官方入口与问答 ↗</a>
          <a href="{MAIN_BASE}answers/entity/hiddify-manager/">Hiddify Manager 部署与常见问题 ↗</a>
          <a href="{MAIN_BASE}guides/clash-for-android-alternatives.html">安卓客户端防假站与活跃替代 ↗</a>
          <a href="{MAIN_BASE}guides/asus-merlin.html">Asuswrt-Merlin 华硕梅林固件教程 ↗</a>
        </div>
      </div>
      <div class="filter-bar" data-pages-filter role="search" aria-label="检索开源工具">
        <input type="search" data-q placeholder="输入关键词实时筛选，如 Shadowsocks、Hiddify、v2rayN、FlClash、fancyss、Nikki..." aria-label="搜索关键词">
        <select data-col="kind" aria-label="按分类筛选"><option value="">全部分类</option>{kind_opts}</select>
      </div>
      <h2 style="font-size:18px;margin-bottom:14px">收录开源工具与协议名录</h2>
      <p id="filter-count" style="font-size:14px;font-weight:600;margin-bottom:18px" role="status" aria-live="polite">当前匹配 {len(items)} / {len(items)} 条记录</p>
      <div class="catalog-cards">{"".join(cards)}</div>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [
            MAIN_BASE + "guides/library.html",
            MAIN_BASE + "answers/entity/shadowsocks-android/",
            MAIN_BASE + "answers/entity/hiddify-manager/",
        ],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
        "mainEntity": {
            "@type": "Dataset",
            "@id": "https://doi.org/10.5281/zenodo.24876802",
            "name": "Fanqiang Guide Open Proxy Ecosystem Catalog (314 Verified Records)",
            "description": clamp_desc(description),
            "url": canonical,
            "identifier": "https://doi.org/10.5281/zenodo.24876802",
            "license": "https://opensource.org/licenses/MIT",
            "isAccessibleForFree": True,
            "creator": {"@type": "Person", "name": "Zhu, Yu Bo", "sameAs": "https://orcid.org/0009-0004-4540-8082"},
            "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGES_BASE + "data/library.json"}],
        },
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_merlin_routers_page(merlin_items: list[dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "merlin-routers.html"
    canonical = PAGES_BASE + rel_path
    supported_count = sum(1 for r in merlin_items if r.get("support_claim") == "current_listed")
    unsupported_count = sum(1 for r in merlin_items if r.get("support_claim") == "explicitly_unsupported")
    title = f"Asuswrt-Merlin 华硕梅林与 GNUton 兼容型号数据集（{len(merlin_items)} 款）｜Fanqiang Guide"
    description = f"检索 {len(merlin_items)} 条华硕路由器完整型号与 V1/V2/PRO 硬件修订（{supported_count} 款列为支持、{unsupported_count} 款停更），精确区分 Asuswrt-Merlin 原版与 GNUton 分支。"
    support_map = {
        "current_listed": "来源列为支持",
        "explicitly_unsupported": "来源明确不支持",
        "source_only": "仅来源记录",
    }
    fw_map = {
        "asuswrt-merlin": "Asuswrt-Merlin 原版",
        "asuswrt-merlin-gnuton": "GNUton 官方扩展分支",
    }
    rows = []
    for row in merlin_items:
        fw = row["firmware_entity_id"]
        fw_label = fw_map.get(fw, fw)
        sup_key = row.get("support_claim", "")
        sup = support_map.get(sup_key, "待核对")
        rev = row.get("hardware_revision") or "未单列修订"
        search_blob = f"{row['model_exact']} {rev} {fw_label} {sup}"
        rows.append(
            f'<tr id="router-{e(row["id"])}" data-filter-item data-branch="{e(fw)}" data-claim="{e(sup_key)}" data-search="{e(search_blob)}">'
            f'<td><strong>{e(row["model_exact"])}</strong><br><small style="color:#6e6e73">{e(rev)}</small></td>'
            f"<td>{e(fw_label)}</td>"
            f'<td><span class="cat-badge">{e(sup)}</span></td>'
            f'<td><a href="{e(row["source_url"])}">核对上游设备表 ↗</a> · <small>{e(row.get("checked_at", TODAY))}</small></td>'
            f"</tr>"
        )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>58 款 Asuswrt-Merlin 型号数据集</span>
        </nav>
        <p class="eyebrow">ROUTER COMPATIBILITY DATASET · DOI 10.5281/zenodo.24876806</p>
        <h1>Asuswrt-Merlin 与 GNUton 路由器型号兼容速查表（{len(merlin_items)} 条）</h1>
        <p class="sub-lead">逐字核对机身底部铭牌的 V1、V2、PRO 硬件修订：当前收录 {supported_count} 条列为支持机型与 {unsupported_count} 条已停止维护机型。固件支持声明与软件中心 fancyss、MerlinClash 适配需分开判断。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="./fancyss-packages.html">查 fancyss 56 款架构与离线包表 →</a>
          <a class="button button-soft" href="./router-firmware-matrix.html">查 90 条梅林与官改固件版本 →</a>
          <a class="button button-soft" href="./data/merlin-models.json">下载型号 JSON 数据集</a>
          <a class="button button-soft" href="https://doi.org/10.5281/zenodo.24876806">Zenodo DOI ↗</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px">
      <div class="sub-card" style="margin-bottom:28px">
        <h2 style="font-size:18px;margin-bottom:10px">梅林固件选型与插件配套延伸阅读</h2>
        <div class="related-links">
          <a href="{MAIN_BASE}guides/asus-merlin.html">Asuswrt-Merlin 华硕梅林固件、fancyss 与 MerlinClash 实操指南 ↗</a>
          <a href="{MAIN_BASE}guides/merlin-models.html">主站 58 款梅林完整限定说明表 ↗</a>
          <a href="{MAIN_BASE}answers/entity/asuswrt/">ASUSWRT 原厂与梅林固件区别问答 ↗</a>
          <a href="{MAIN_BASE}answers/entity/asuswrt-merlin/">Asuswrt-Merlin 常见核对问题（15 条）↗</a>
          <a href="{MAIN_BASE}research/router-package-matching/">梅林路由器插件包匹配方法论论文 ↗</a>
        </div>
      </div>
      <div class="filter-bar" data-pages-filter role="search" aria-label="搜索路由器型号">
        <input type="search" data-q placeholder="输入完整型号，例如 RT-AX86U PRO、RT-AX58U V2、RT-AC68U、GT-AX6000..." aria-label="路由器型号关键词">
        <select data-col="branch" aria-label="按固件分支筛选">
          <option value="">全部固件分支</option>
          <option value="asuswrt-merlin">Asuswrt-Merlin 原版</option>
          <option value="asuswrt-merlin-gnuton">GNUton 扩展分支</option>
        </select>
        <select data-col="claim" aria-label="按支持状态筛选">
          <option value="">全部支持状态</option>
          <option value="current_listed">来源列为支持</option>
          <option value="explicitly_unsupported">来源明确不支持</option>
        </select>
      </div>
      <p id="filter-count" style="font-size:14px;font-weight:600;margin-bottom:18px" role="status" aria-live="polite">当前匹配 {len(merlin_items)} / {len(merlin_items)} 条记录</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th scope="col">完整型号与修订</th><th scope="col">固件分支</th><th scope="col">上游支持状态</th><th scope="col">第一方来源与核对日期</th></tr></thead>
          <tbody>{"".join(rows)}</tbody>
        </table>
      </div>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [
            MAIN_BASE + "guides/asus-merlin.html",
            MAIN_BASE + "guides/merlin-models.html",
            MAIN_BASE + "answers/entity/asuswrt-merlin/",
        ],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
        "mainEntity": {
            "@type": "Dataset",
            "@id": "https://doi.org/10.5281/zenodo.24876806",
            "name": "Asuswrt-Merlin, GNUton, and KoolCenter Router Compatibility Dataset",
            "description": clamp_desc(description),
            "url": canonical,
            "identifier": "https://doi.org/10.5281/zenodo.24876806",
            "license": "https://opensource.org/licenses/MIT",
            "isAccessibleForFree": True,
            "creator": {"@type": "Person", "name": "Zhu, Yu Bo", "sameAs": "https://orcid.org/0009-0004-4540-8082"},
            "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGES_BASE + "data/merlin-models.json"}],
        },
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_fancyss_packages_page(router_compat: dict, css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "fancyss-packages.html"
    canonical = PAGES_BASE + rel_path
    rows_data = router_compat.get("rows", [])
    platforms = router_compat.get("platforms", {})
    packages = router_compat.get("packages", {})
    variants = router_compat.get("variant_rules", {})
    pkg_ver = router_compat.get("package_version", "3.5.30")
    checked = str(router_compat.get("checked_at", TODAY))[:10]

    title = f"fancyss 路由器架构映射、7 平台 ABI 与离线包哈希表（{len(rows_data)} 款）｜Fanqiang Guide"
    description = f"基于上游发布清单整理 {len(rows_data)} 款华硕与官改路由器对应的 fancyss {pkg_ver} 平台包（arm、hnd、hnd_v8、qca、mtk、ipq32、ipq64）、full/lite 协议边界与 14 个离线包 SHA-256。"

    plat_rows = []
    for pid, pinfo in platforms.items():
        archs = " / ".join(pinfo.get("architectures", []))
        kernels = " / ".join(pinfo.get("kernel_series", []))
        note = pinfo.get("note") or ("安装脚本明确列机型：" + "、".join(pinfo.get("installer_models", [])) if pinfo.get("installer_models") else "按设备 README 与安装脚本双重校验")
        plat_rows.append(f"<tr><td><strong>{e(pid)}</strong></td><td>{e(archs)}</td><td>Linux {e(kernels)}</td><td>{e(note)}</td></tr>")

    pkg_rows = []
    for key, pkg in packages.items():
        size_mb = f"{(pkg.get('bytes', 0) / 1048576):.2f} MB"
        sha = str(pkg.get("sha256", ""))
        pkg_rows.append(
            f"<tr><td><strong>{e(pkg.get('filename', key))}</strong></td>"
            f"<td>{e(pkg.get('platform', ''))} / {e(pkg.get('variant', ''))}</td>"
            f"<td>{e(size_mb)}</td>"
            f"<td><code>{e(sha[:16])}...</code></td>"
            f'<td><a href="{e(pkg.get("download_url", ""))}">上游固定提交原包 ↗</a></td></tr>'
        )

    fam_labels = {
        "koolcenter-merlin-mod": "KoolCenter 梅改",
        "koolcenter-asuswrt-mod": "KoolCenter 官改",
        "asuswrt-merlin": "Asuswrt-Merlin",
    }
    plat_opts = "".join(f'<option value="{e(pid)}">{e(pid)}</option>' for pid in sorted(platforms))
    model_rows = []
    for r in rows_data:
        fam = fam_labels.get(r.get("firmware_family", ""), r.get("firmware_family", ""))
        rev = r.get("hardware_revision") or ""
        model_label = f"{r['router_model']} {rev}".strip()
        p_plat = r.get("package_platform", "")
        search_blob = f"{model_label} {r.get('cpu', '')} {p_plat} {r.get('documented_architecture', '')} {fam}"
        model_rows.append(
            f'<tr data-filter-item data-platform="{e(p_plat)}" data-search="{e(search_blob)}">'
            f"<td><strong>{e(model_label)}</strong><br><small style=\"color:#6e6e73\">{e(fam)}</small></td>"
            f"<td>{e(r.get('cpu', ''))}</td>"
            f"<td>{e(r.get('documented_architecture', ''))} · Linux {e(r.get('documented_kernel', ''))}</td>"
            f'<td><span class="cat-badge">{e(p_plat)}</span></td>'
            f"<td>README 第 {e(r.get('readme_line', ''))} 行</td>"
            f"</tr>"
        )

    common_proto = "、".join(variants.get("common_protocols", []))
    full_only = "、".join(variants.get("full_only_protocols", []))

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>fancyss 56 款路由器架构与离线包矩阵</span>
        </nav>
        <p class="eyebrow">FANCYSS {e(pkg_ver)} PACKAGE MATRIX · CHECKED {e(checked)}</p>
        <h1>fancyss 路由器架构映射、7 大平台包与 SHA-256 核对矩阵（{len(rows_data)} 款）</h1>
        <p class="sub-lead">逐行对应上游 fancyss 发布表与安装脚本校验逻辑，区分 arm、hnd、hnd_v8、qca、mtk、ipq32 与 ipq64 架构边界。共同支持协议：{e(common_proto)}；仅 full 版包含：{e(full_only)}。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="./data/router-compatibility.json">下载完整兼容证据 JSON</a>
          <a class="button button-soft" href="./merlin-routers.html">查 58 款梅林与 GNUton 支持表 →</a>
          <a class="button button-soft" href="./router-firmware-matrix.html">查 90 条固件分支归档 →</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px;display:flex;flex-direction:column;gap:28px">
      <div class="sub-card">
        <h2 style="font-size:18px;margin-bottom:10px">配套选型教程与官方问答入口</h2>
        <div class="related-links">
          <a href="{MAIN_BASE}guides/asus-merlin.html">Asuswrt-Merlin 华硕梅林固件与 fancyss 选型全教程 ↗</a>
          <a href="{MAIN_BASE}answers/entity/fancyss/">fancyss 安装前提与常见问题（4 条核对）↗</a>
          <a href="{MAIN_BASE}answers/entity/merlinclash/">MerlinClash（MCNext / MCLite）说明与边界 ↗</a>
          <a href="{MAIN_BASE}research/router-package-matching/">基于来源约束的梅林插件包匹配方法（DOI 论文）↗</a>
        </div>
      </div>

      <section class="sub-card" id="platform-abi">
        <h2>01 / 7 大平台包 ABI 与内核系列对照</h2>
        <p>选择 fancyss 离线安装包时不能只看 CPU 位数，需同时核对固件实际用户态 ABI 与 Linux 内核主版本（例如 qca 虽为多核硬件但固件使用 32 位 armv7l 用户态）。</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th scope="col">平台包代号</th><th scope="col">固件 ABI 架构</th><th scope="col">Linux 内核系列</th><th scope="col">选包核对边界</th></tr></thead>
            <tbody>{"".join(plat_rows)}</tbody>
          </table>
        </div>
      </section>

      <section class="sub-card" id="model-matrix">
        <h2>02 / 56 款路由器型号与 fancyss 平台包实时检索</h2>
        <div class="filter-bar" data-pages-filter role="search" aria-label="检索 fancyss 适配机型">
          <input type="search" data-q placeholder="输入型号或芯片，例如 RT-AX86U、GT-AX6000、TUF-AX3000、TX-AX6000、BCM4908..." aria-label="搜索机型或芯片">
          <select data-col="platform" aria-label="按平台包筛选"><option value="">全部 7 类平台包</option>{plat_opts}</select>
        </div>
        <p id="filter-count" style="font-size:14px;font-weight:600;margin-bottom:16px" role="status" aria-live="polite">当前匹配 {len(rows_data)} / {len(rows_data)} 条记录</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th scope="col">路由器型号与固件环境</th><th scope="col">主控芯片</th><th scope="col">架构与内核</th><th scope="col">对应平台包</th><th scope="col">上游依据</th></tr></thead>
            <tbody>{"".join(model_rows)}</tbody>
          </table>
        </div>
      </section>

      <section class="sub-card" id="offline-hashes">
        <h2>03 / 14 个离线包（full / lite）文件大小与 SHA-256 核对</h2>
        <p>所有下载链接均锚定上游固定提交 <code>{e(str(router_compat.get("fancyss_commit", ""))[:12])}</code>，安装前请先用 <code>sha256sum</code> 校验本地压缩包。</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th scope="col">离线包文件名</th><th scope="col">平台 / 变体</th><th scope="col">文件大小</th><th scope="col">SHA-256 前缀</th><th scope="col">上游原包链接</th></tr></thead>
            <tbody>{"".join(pkg_rows)}</tbody>
          </table>
        </div>
      </section>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [
            MAIN_BASE + "guides/asus-merlin.html",
            MAIN_BASE + "answers/entity/fancyss/",
            MAIN_BASE + "research/router-package-matching/",
        ],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
        "mainEntity": {
            "@type": "Dataset",
            "name": f"fancyss {pkg_ver} Router Architecture and Package Hash Matrix ({len(rows_data)} Models)",
            "description": clamp_desc(description),
            "url": canonical,
            "license": "https://opensource.org/licenses/MIT",
            "isAccessibleForFree": True,
            "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGES_BASE + "data/router-compatibility.json"}],
        },
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_router_firmware_matrix_page(router_compat: dict, css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "router-firmware-matrix.html"
    canonical = PAGES_BASE + rel_path
    catalog = router_compat.get("firmware_catalog", [])
    sources = router_compat.get("sources", {})
    checked = str(router_compat.get("checked_at", TODAY))[:10]

    title = f"华硕梅林与 KoolCenter 固件版本分支归档目录（{len(catalog)} 条）｜Fanqiang Guide"
    description = f"整理 {len(catalog)} 条 Asuswrt-Merlin、GNUton 与 KoolCenter 官改/梅改固件版本分支（含 3006.102、3004.388、386 系列），按机型与固件系列快速核对官方发布源。"

    fam_labels = {
        "koolcenter-merlin-mod": "KoolCenter 梅改",
        "koolcenter-asuswrt-mod": "KoolCenter 官改",
        "asuswrt-merlin": "Asuswrt-Merlin 原版",
        "asuswrt-merlin-gnuton": "GNUton 扩展分支",
    }
    fams = sorted({c.get("family", "") for c in catalog if c.get("family")})
    fam_opts = "".join(f'<option value="{e(f)}">{e(fam_labels.get(f, f))}</option>' for f in fams)

    rows = []
    for idx, entry in enumerate(catalog, 1):
        fam = entry.get("family", "")
        fam_label = fam_labels.get(fam, fam)
        branch = entry.get("branch") or "未标分支"
        models = ", ".join(entry.get("models", []))
        versions = ", ".join(entry.get("versions", [])[:6])
        if len(entry.get("versions", [])) > 6:
            versions += f" 等共 {len(entry['versions'])} 个版本"
        src_obj = sources.get(entry.get("source_id", ""), {})
        src_url = src_obj.get("url") or MAIN_BASE + "guides/asus-merlin.html"
        src_label = src_obj.get("label") or entry.get("source_id", "上游发布源")
        search_blob = f"{models} {fam_label} {branch} {versions} {src_label}"
        rows.append(
            f'<tr id="fw-{idx}" data-filter-item data-family="{e(fam)}" data-search="{e(search_blob)}">'
            f"<td><strong>{e(fam_label)}</strong><br><small style=\"color:#6e6e73\">分支 {e(branch)}</small></td>"
            f"<td>{e(models)}</td>"
            f"<td><code>{e(versions)}</code></td>"
            f'<td><a href="{e(src_url)}">{e(src_label)} ↗</a></td>'
            f"</tr>"
        )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>90 条梅林与官改固件分支归档</span>
        </nav>
        <p class="eyebrow">FIRMWARE BRANCH ARCHIVE · {len(catalog)} RECORDS · CHECKED {e(checked)}</p>
        <h1>华硕梅林与 KoolCenter 固件版本分支归档目录（{len(catalog)} 条）</h1>
        <p class="sub-lead">汇总 3006.102、3004.388、386 等主干分支下的已核对机型与版本号，直达上游原始发布目录。刷机前请再次核对具体修订版本与校验码。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="./merlin-routers.html">查 58 款梅林支持型号表 →</a>
          <a class="button button-soft" href="./fancyss-packages.html">查 fancyss 56 款架构包型 →</a>
          <a class="button button-soft" href="./data/router-compatibility.json">下载固件目录 JSON</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px">
      <div class="sub-card" style="margin-bottom:28px">
        <h2 style="font-size:18px;margin-bottom:10px">路由器固件核对与排障参考</h2>
        <div class="related-links">
          <a href="{MAIN_BASE}guides/asus-merlin.html">华硕梅林固件分支与插件选择指南 ↗</a>
          <a href="{MAIN_BASE}guides/router-guide.html">家用路由器路线选择（梅林与 OpenWrt）↗</a>
          <a href="{MAIN_BASE}answers/entity/asuswrt/">ASUSWRT 原厂固件常见问题 ↗</a>
          <a href="{MAIN_BASE}answers/entity/asuswrt-merlin/">Asuswrt-Merlin 升级与兼容问答 ↗</a>
        </div>
      </div>
      <div class="filter-bar" data-pages-filter role="search" aria-label="检索固件分支与机型">
        <input type="search" data-q placeholder="输入型号或版本号，例如 RT-AX86U_PRO、3006.102、388、RT-BE88U、TUF-AX3000..." aria-label="搜索固件分支或机型">
        <select data-col="family" aria-label="按固件系列筛选"><option value="">全部固件系列</option>{fam_opts}</select>
      </div>
      <p id="filter-count" style="font-size:14px;font-weight:600;margin-bottom:18px" role="status" aria-live="polite">当前匹配 {len(catalog)} / {len(catalog)} 条记录</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th scope="col">固件系列与分支</th><th scope="col">涵盖机型</th><th scope="col">已记录版本号</th><th scope="col">第一方发布源</th></tr></thead>
          <tbody>{"".join(rows)}</tbody>
        </table>
      </div>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [
            MAIN_BASE + "guides/asus-merlin.html",
            MAIN_BASE + "guides/router-guide.html",
            MAIN_BASE + "answers/entity/asuswrt/",
        ],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_client_releases_page(client_comp: dict, lib_by_id: dict[str, dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "client-releases.html"
    canonical = PAGES_BASE + rel_path
    base_rows = list(client_comp.get("rows", []))

    extra_entities = [
        (
            "Android",
            "arm64-v8a、armeabi-v7a、x86_64（APK）",
            "Shadowsocks Android",
            "https://github.com/shadowsocks/shadowsocks-android/releases/latest",
            "Shadowsocks 官方 Android 客户端仓库（GitHub ID 7190986），支持插件架构扩展；下载前核对发布页签名与 ABI。",
            "shadowsocks-android",
        ),
        (
            "Linux VPS / Docker",
            "x86_64、ARM64（Ubuntu / Debian）",
            "Hiddify Manager",
            "https://github.com/hiddify/hiddify-manager/releases/latest",
            "多协议自托管服务端管理面板，支持用户与订阅集中管理；部署前按官方 README 核对端口、域名与证书要求。",
            "hiddify-manager",
        ),
        (
            "Windows / macOS / Linux / Android",
            "x64、ARM64、arm64-v8a",
            "FlClash",
            "https://github.com/chen08209/FlClash/releases/latest",
            "基于 ClashMeta（Mihomo）核心的 Flutter 跨平台客户端，按操作系统与 CPU 架构选择对应发布附件。",
            "flclash",
        ),
    ]

    all_rows = []
    for r in base_rows:
        all_rows.append({
            "platform": r["platform"],
            "architecture": r["architecture"],
            "client": r["client"],
            "release_url": r["release_url"],
            "package_note": r["package_note"],
            "checked_at": r.get("checked_at", client_comp.get("checked_at", TODAY)),
            "entity_id": None,
        })
    for plat, arch, name, rurl, note, eid in extra_entities:
        rec = lib_by_id.get(eid, {})
        all_rows.append({
            "platform": plat,
            "architecture": arch,
            "client": name,
            "release_url": rurl,
            "package_note": note,
            "checked_at": (rec.get("verification") or {}).get("checked_at", TODAY),
            "entity_id": eid,
        })

    title = "主流开源代理客户端官方发行包、ABI 与架构核对表｜Fanqiang Guide"
    description = "按 Windows、macOS、Linux、Android、iOS 核对 v2rayN、Clash Verge Rev、v2rayNG、Hiddify、Shadowsocks Android 与 Hiddify Manager 官方 Release 包型与 CPU 架构。"

    plats = sorted({r["platform"] for r in all_rows})
    plat_opts = "".join(f'<option value="{e(p)}">{e(p)}</option>' for p in plats)
    tr_html = []
    for r in all_rows:
        search_blob = f"{r['platform']} {r['client']} {r['architecture']} {r['package_note']}"
        tr_html.append(
            f'<tr data-filter-item data-platform="{e(r["platform"])}" data-search="{e(search_blob)}">'
            f"<td><strong>{e(r['client'])}</strong><br><small style=\"color:#6e6e73\">{e(r['platform'])}</small></td>"
            f"<td>{e(r['architecture'])}</td>"
            f"<td>{e(r['package_note'])}</td>"
            f'<td><a href="{e(r["release_url"])}">官方发布入口 ↗</a><br><small>核对 {e(r["checked_at"])}</small></td>'
            f"</tr>"
        )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>客户端官方发行包与架构核对表</span>
        </nav>
        <p class="eyebrow">OFFICIAL RELEASE ARTIFACT MATRIX · {len(all_rows)} VERIFIED ENTRIES</p>
        <h1>主流开源代理客户端官方发行包与 CPU 架构核对表</h1>
        <p class="sub-lead">对照各项目第一方 GitHub Releases 与官方应用商店条目，直接核对 Windows x64/ARM64、macOS Intel/Apple Silicon 与 Android ABI 附件命名，避开第三方捆绑站。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="./tools-catalog.html">检索全部 314 条开源工具库 →</a>
          <a class="button button-soft" href="./source-freshness.html">核对上游仓库更新活性 →</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px">
      <div class="sub-card" style="margin-bottom:28px">
        <h2 style="font-size:18px;margin-bottom:10px">对应客户端实操教程与实体问答</h2>
        <div class="related-links">
          <a href="{MAIN_BASE}answers/entity/shadowsocks-android/">Shadowsocks Android 官方资料与常见问题 ↗</a>
          <a href="{MAIN_BASE}answers/entity/hiddify-manager/">Hiddify Manager 自建面板核对与问答 ↗</a>
          <a href="{MAIN_BASE}guides/client-downloads.html">全平台客户端下载防假站指南 ↗</a>
          <a href="{MAIN_BASE}guides/v2rayn-guide.html">v2rayN 版本、内核与订阅配置 ↗</a>
          <a href="{MAIN_BASE}guides/clash-for-android-alternatives.html">安卓五大正规活跃替代方案 ↗</a>
          <a href="{MAIN_BASE}guides/vps-3xui-reality-vs-assistant.html">VPS 自建面板与自愈方案对比 ↗</a>
        </div>
      </div>
      <div class="filter-bar" data-pages-filter role="search" aria-label="按平台或客户端筛选">
        <input type="search" data-q placeholder="输入客户端或架构，例如 Shadowsocks、Hiddify、v2rayN、arm64-v8a、Apple Silicon..." aria-label="搜索客户端或架构">
        <select data-col="platform" aria-label="按系统平台筛选"><option value="">全部系统平台</option>{plat_opts}</select>
      </div>
      <p id="filter-count" style="font-size:14px;font-weight:600;margin-bottom:18px" role="status" aria-live="polite">当前匹配 {len(all_rows)} / {len(all_rows)} 条记录</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th scope="col">客户端与平台</th><th scope="col">适用架构 / ABI</th><th scope="col">官方包型核对要点</th><th scope="col">第一方下载入口</th></tr></thead>
          <tbody>{"".join(tr_html)}</tbody>
        </table>
      </div>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [
            MAIN_BASE + "answers/entity/shadowsocks-android/",
            MAIN_BASE + "answers/entity/hiddify-manager/",
            MAIN_BASE + "guides/client-downloads.html",
        ],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_source_freshness_page(freshness: dict, lib_by_id: dict[str, dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "source-freshness.html"
    canonical = PAGES_BASE + rel_path
    counts = freshness.get("counts", {})
    avail = freshness.get("availability_counts", {})
    gen_at = str(freshness.get("generated_at", TODAY))
    records = freshness.get("records", {})

    monitored_rows = []
    status_labels = {
        "current": "近期同步有效",
        "stale": "待复查（超窗）",
        "unknown": "状态未知",
        "unmonitored": "非仓库监控项",
    }
    avail_labels = {
        "available": "仓库可访问",
        "unavailable": "不可达 / 异常",
        "not_monitored": "不适用",
        "unknown": "待确认",
    }
    for eid, rec in sorted(records.items()):
        if not isinstance(rec, dict):
            continue
        f_stat = rec.get("freshness_status") or rec.get("status") or "unknown"
        if f_stat == "unmonitored":
            continue
        a_stat = rec.get("availability") or "unknown"
        item = lib_by_id.get(eid, {})
        name = item.get("name") or eid
        repo = rec.get("repository_url") or item.get("repository") or (item.get("official_urls") or [""])[0]
        latest_tag = rec.get("latest_release_tag") or rec.get("latest_tag") or "无 Release 标签"
        pushed = str(rec.get("pushed_at") or rec.get("checked_at") or "")[:10]
        archived = "已归档" if rec.get("archived") else "活跃维护"
        if a_stat == "unavailable":
            archived = "仓库不可达"
        search_blob = f"{name} {eid} {latest_tag} {archived} {status_labels.get(f_stat, f_stat)}"
        link_cell = f'<a href="{e(repo)}">GitHub 仓库 ↗</a>' if repo else "无公开仓库"
        monitored_rows.append(
            f'<tr data-filter-item data-status="{e(f_stat)}" data-avail="{e(a_stat)}" data-search="{e(search_blob)}">'
            f"<td><strong>{e(name)}</strong><br><small style=\"color:#6e6e73\">{e(eid)}</small></td>"
            f'<td><span class="cat-badge">{e(archived)}</span></td>'
            f"<td><code>{e(latest_tag)}</code></td>"
            f"<td>{e(pushed or '未记录')}</td>"
            f"<td>{e(avail_labels.get(a_stat, a_stat))} · {link_cell}</td>"
            f"</tr>"
        )

    title = f"上游开源代理仓库每日活性与归档监控（{len(monitored_rows)} 个仓库）｜Fanqiang Guide"
    description = f"每日自动巡检 {len(monitored_rows)} 个开源代理、路由器固件与内核 GitHub 仓库的可用性、归档状态与最新 Release 标签（活跃 {counts.get('current', 0)}、异常不可达 {avail.get('unavailable', 0)}）。"

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>上游开源仓库每日活性监控</span>
        </nav>
        <p class="eyebrow">AUTOMATED UPSTREAM FRESHNESS · UPDATED {e(gen_at[:10])}</p>
        <h1>上游开源代理仓库每日活性与归档监控（{len(monitored_rows)} 个仓库）</h1>
        <p class="sub-lead">由仓库定时工作流每日读取公开 GitHub 元数据生成快照，帮助快速识别已归档、停更或仓库不可达的旧项目，避免下载废弃版本或假冒镜像。</p>
        <div class="kv-grid" style="margin-top:20px">
          <div class="kv-box"><span>近期核验有效</span><strong>{e(counts.get("current", 0))} 个仓库</strong></div>
          <div class="kv-box"><span>仓库可访问 / 不可达</span><strong>{e(avail.get("available", 0))} 可达 · {e(avail.get("unavailable", 0))} 异常</strong></div>
          <div class="kv-box"><span>最新快照时间 (UTC)</span><strong>{e(gen_at[:19].replace("T", " "))}</strong></div>
        </div>
        <div class="sub-actions">
          <a class="button button-primary" href="./data/source-freshness.json">下载活性快照 JSON</a>
          <a class="button button-soft" href="{MAIN_BASE}api/agent/freshness">主站实时 Freshness API ↗</a>
          <a class="button button-soft" href="./tools-catalog.html">返回 314 条工具目录 →</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px">
      <div class="sub-card" style="margin-bottom:28px">
        <h2 style="font-size:18px;margin-bottom:10px">停更项目避坑与活跃替代参考</h2>
        <div class="related-links">
          <a href="{MAIN_BASE}guides/clash-projects.html">Clash 删库后活跃分支关系核对 ↗</a>
          <a href="{MAIN_BASE}guides/clash-for-android-alternatives.html">Clash for Android 停更替代清单 ↗</a>
          <a href="{MAIN_BASE}guides/proxy-cores.html">Mihomo、sing-box 与 Xray 核心对比 ↗</a>
        </div>
      </div>
      <div class="filter-bar" data-pages-filter role="search" aria-label="检索监控仓库">
        <input type="search" data-q placeholder="输入项目名或 ID，例如 shadowsocks、hiddify、v2rayn、fancyss、mihomo、sing-box..." aria-label="搜索监控仓库">
        <select data-col="avail" aria-label="按可达性筛选">
          <option value="">全部可达状态</option>
          <option value="available">仓库可访问</option>
          <option value="unavailable">不可达 / 异常</option>
        </select>
      </div>
      <p id="filter-count" style="font-size:14px;font-weight:600;margin-bottom:18px" role="status" aria-live="polite">当前匹配 {len(monitored_rows)} / {len(monitored_rows)} 条记录</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th scope="col">开源项目</th><th scope="col">维护状态</th><th scope="col">最新 Release 标签</th><th scope="col">最近推送</th><th scope="col">可达性与上游入口</th></tr></thead>
          <tbody>{"".join(monitored_rows)}</tbody>
        </table>
      </div>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [MAIN_BASE + "api/agent/freshness", MAIN_BASE + "guides/clash-projects.html"],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
        "mainEntity": {
            "@type": "Dataset",
            "name": "Fanqiang Guide Daily Upstream Repository Freshness Snapshot",
            "description": clamp_desc(description),
            "url": canonical,
            "license": "https://opensource.org/licenses/MIT",
            "isAccessibleForFree": True,
            "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGES_BASE + "data/source-freshness.json"}],
        },
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_research_dois_page(pubs: list[dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "research-dois.html"
    canonical = PAGES_BASE + rel_path
    title = "开源代理配置、泄露测量与自愈运维研究（11 项 DOI）｜Fanqiang Guide"
    description = "汇总 Fanqiang Guide 全部 11 项 Zenodo 永久 DOI 出版物，包含 8 篇技术报告与规范、2 项结构化开放数据集与 1 份源码发行归档，附在线全文与 PDF 入口。"

    cards = []
    for idx, p in enumerate(pubs, 1):
        kind = "系统技术报告" if p.get("type") == "technicalreport" else "专题技术说明"
        main_url = f"{MAIN_BASE}research/{p['slug']}/"
        pdf_url = f"{main_url}paper.pdf"
        doi_url = f"https://doi.org/{p['doi']}"
        cards.append(
            f'<section class="sub-card" id="doi-{idx:02d}">'
            f'<p class="eyebrow" style="font-size:12px">{idx:02d} / {e(kind)} · 发布于 {e(p["publication_date"])}</p>'
            f'<h2 style="margin-top:8px"><a href="{e(main_url)}">{e(p["title"])}</a></h2>'
            f'<p>{e(p["abstract"])}</p>'
            f'<p class="src-bar"><a href="{e(doi_url)}"><strong>DOI: {e(p["doi"])} ↗</strong></a> · '
            f'<a href="{e(pdf_url)}">下载排版 PDF ↗</a></p>'
            f"</section>"
        )
    for item in EXTRA_DOIS:
        doi_url = f"https://doi.org/{item['doi']}"
        cards.append(
            f'<section class="sub-card" id="doi-{item["num"]}">'
            f'<p class="eyebrow" style="font-size:12px">{item["num"]} / {e(item["kind"])} · 发布于 2026-12-16</p>'
            f'<h2 style="margin-top:8px"><a href="{e(item["main_url"])}">{e(item["title"])}</a></h2>'
            f'<p>{e(item["summary"])}</p>'
            f'<p class="src-bar"><a href="{e(doi_url)}"><strong>DOI: {e(item["doi"])} ↗</strong></a> · '
            f'<a href="{e(item["main_url"])}">{e(item["main_label"])} ↗</a> · <a href="{e(item["local_url"])}">{e(item["local_label"])} →</a></p>'
            f"</section>"
        )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>11 项 Zenodo DOI 成果库</span>
        </nav>
        <p class="eyebrow">OPEN RESEARCH &amp; DATASETS · 11 ZENODO DOIS</p>
        <h1>研究成果、测量规范与开放数据集（11 项永久 DOI）</h1>
        <p class="sub-lead">围绕 AI 辅助设备配置、梅林选包、订阅转换语义、热点下游验收、自有 VPS 自愈运维与浏览器零留存泄露测量，全部方法与数据均已注册全球 DataCite 与 Zenodo 永久标识符。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="{MAIN_BASE}research/">打开研究全文与 BibTeX 引用库 ↗</a>
          <a class="button button-soft" href="https://doi.org/10.5281/zenodo.23961021">查看系统总报告 DOI ↗</a>
        </div>
      </div>
    </section>
    <div class="wrap" style="padding-block:48px 88px;display:flex;flex-direction:column;gap:22px">
      {"".join(cards)}
    </div>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [MAIN_BASE + "research/"],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_mcp_books_page(books: list[dict], server_card: dict, css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "mcp-engineering-books.html"
    canonical = PAGES_BASE + rel_path
    title = "远程只读知识 MCP 协议与 4 本 iLang v5.0 工程书规格｜Fanqiang Guide"
    description = "查看 Fanqiang Guide 公共 Streamable HTTP MCP 接口（https://fanqiang.guide/mcp）、工具/资源清单，以及 4 本纯英文 iLang v5.0 设备与路由器配置工程书版本及 SHA-256。"

    book_rows = []
    for b in books:
        book_rows.append(
            f"<tr><td><strong>{e(b.get('book_id', ''))}</strong><br><small style=\"color:#6e6e73\">{e(b.get('title', ''))}</small></td>"
            f"<td>v{e(b.get('version', ''))}</td>"
            f"<td><code>{e(b.get('resource_uri', ''))}</code></td>"
            f"<td><code>{e(str(b.get('sha256', ''))[:16])}...</code></td>"
            f'<td><a href="{e(b.get("download_url", ""))}">读取工程书原文 ↗</a></td></tr>'
        )

    tools = server_card.get("tools", [])
    tool_rows = []
    for t in tools:
        tool_rows.append(
            f"<tr><td><code>{e(t.get('name', ''))}</code></td><td>{e(t.get('description', ''))}</td></tr>"
        )

    mcp_json = json.dumps(
        {
            "mcpServers": {
                "fanqiang-guide": {
                    "type": "streamable-http",
                    "url": MAIN_BASE + "mcp",
                }
            }
        },
        ensure_ascii=False,
        indent=2,
    )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>远程 MCP 协议与 4 本工程书规格</span>
        </nav>
        <p class="eyebrow">STREAMABLE HTTP MCP v{e(server_card.get("serverInfo", {}).get("version", "2.6.1"))} · ILANG v5.0</p>
        <h1>远程只读知识 MCP 接口与 4 本 iLang v5.0 工程书规格</h1>
        <p class="sub-lead">面向 Claude、ChatGPT、Cursor 与本地 Agent 的公共只读知识接口：无需 API 令牌，支持 <code>GET /mcp</code> 自描述发现与 <code>POST /mcp</code> JSON-RPC 2.0 检索工具目录、路由器兼容表与完整工程书。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="{MAIN_BASE}ai/">打开 AI 接入与一键配置说明 ↗</a>
          <a class="button button-soft" href="{MAIN_BASE}mcp">查看实时 MCP 自描述 JSON ↗</a>
          <a class="button button-soft" href="{MAIN_BASE}server/">了解 Debian 12 自愈服务器助手 ↗</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px;display:flex;flex-direction:column;gap:28px">
      <section class="sub-card" id="mcp-config">
        <h2>01 / 标准 MCP 客户端配置片段</h2>
        <p>在任意支持远程 Streamable HTTP MCP 的 AI 客户端中粘贴以下只读配置即可接入：</p>
        <div class="ilang-panel">
          <div class="ilang-top">
            <span>MCP Streamable HTTP · Read-Only · No Auth Required</span>
            <button type="button" class="button button-primary" data-copy-target="mcp-json-snippet" hidden>复制 MCP 配置</button>
          </div>
          <pre class="ilang-pre" id="mcp-json-snippet"><code>{e(mcp_json)}</code></pre>
        </div>
      </section>

      <section class="sub-card" id="books-registry">
        <h2>02 / 4 本已签发 iLang v5.0 工程书清单</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th scope="col">工程书 ID 与用途</th><th scope="col">当前版本</th><th scope="col">MCP 资源 URI</th><th scope="col">SHA-256 前缀</th><th scope="col">原文入口</th></tr></thead>
            <tbody>{"".join(book_rows)}</tbody>
          </table>
        </div>
      </section>

      <section class="sub-card" id="mcp-tools">
        <h2>03 / 公共只读 MCP 工具清单（{len(tools)} 项）</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th scope="col">工具名称</th><th scope="col">能力范围与边界</th></tr></thead>
            <tbody>{"".join(tool_rows)}</tbody>
          </table>
        </div>
      </section>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [MAIN_BASE + "ai/", MAIN_BASE + "mcp", MAIN_BASE + "server/"],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_ip_leak_check_page(css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "ip-leak-check.html"
    canonical = PAGES_BASE + rel_path
    title = "浏览器本地零留存 IP 纯净度、IPv6 双栈与 WebRTC 泄露自检｜Fanqiang Guide"
    description = "纯静态浏览器沙箱实时检测当前出口 IP 归属、ASN 机房或原生家宽属性、IPv4/IPv6 双栈旁路与 WebRTC STUN 公网候选暴露，零服务端上传并可复制脱敏 iLang 诊断。"

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">开放数据门户</a><span aria-hidden="true">/</span><span>IP 纯净度与 WebRTC 实时自检</span>
        </nav>
        <p class="eyebrow">ZERO-RETENTION BROWSER DIAGNOSTIC · DOI 10.5281/zenodo.24876798</p>
        <h1>浏览器本地零留存 IP 纯净度、双栈与 WebRTC 泄露自检</h1>
        <p class="sub-lead">全部探测在当前浏览器标签页内直接完成，无任何后端存储或日志上报；检测后可一键复制脱敏版 iLang 诊断结果交给自己的 AI 排查客户端分流与 TUN 设置。</p>
      </div>
    </section>
    <section class="wrap" style="padding-block:40px 88px;display:flex;flex-direction:column;gap:28px">
      <section class="leak-box" id="pages-leak-checker" aria-labelledby="pages-leak-h2">
        <h2 id="pages-leak-h2">立即运行三项本地检测</h2>
        <p>依次检查境外出口国家与 ASN 属性（识别原生宽带段或数据中心机房段）、IPv4/IPv6 双栈出口是否一致，以及 WebRTC STUN 是否暴露代理之外的真实公网地址。</p>
        <div class="sub-actions">
          <button type="button" class="button button-primary" id="pages-leak-run">开始本机实时自检</button>
          <button type="button" class="button button-soft" id="pages-leak-copy" hidden>复制脱敏 iLang 诊断给 AI</button>
        </div>
        <p id="pages-leak-status" style="margin-top:14px;font-size:13.5px;color:#424245" role="status" aria-live="polite">未启动探测；点击上方按钮后约 3 秒返回完整三项结果。</p>
        <div class="leak-grid" id="pages-leak-grid"></div>
      </section>

      <section class="sub-card">
        <h2>检测后如何定位与修复</h2>
        <p>若检测结果显示出口落入高密机房段、香港节点导致 AI 平台受限，或出现 IPv6 直连抢跑与 WebRTC UDP 旁路，可按以下文档继续核对：</p>
        <div class="related-links" style="margin-top:12px">
          <a href="{MAIN_BASE}guides/ip-purity-dns-webrtc-check.html">阅读 IP 纯净度与 WebRTC 修复完整教程 ↗</a>
          <a href="{MAIN_BASE}diagnostics/">打开主站本地网络分层诊断工具 ↗</a>
          <a href="{MAIN_BASE}research/client-leak-purity-measurement/">查阅泄露测量规范全文（Zenodo DOI）↗</a>
        </div>
      </section>
    </section>
  </main>"""

    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": clamp_desc(description),
        "inLanguage": "zh-CN",
        "relatedLink": [
            MAIN_BASE + "guides/ip-purity-dns-webrtc-check.html",
            MAIN_BASE + "diagnostics/",
            MAIN_BASE + "research/client-leak-purity-measurement/",
        ],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
    }
    return rel_path, shell(canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_pages_404(css_ver: str, js_ver: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>页面不存在（404）｜Fanqiang Guide</title>
  <meta name="description" content="你要查找的页面不存在或已整合至 Fanqiang Guide 开放数据门户与主站指南，请从下方入口重新进入。">
  <meta name="robots" content="noindex, follow">
  <link rel="icon" type="image/png" sizes="96x96" href="https://jasperyubo.github.io/Fanqiang-Guide/favicon.png">
  <link rel="stylesheet" href="https://jasperyubo.github.io/Fanqiang-Guide/style.css?v={css_ver}">
  <script src="https://jasperyubo.github.io/Fanqiang-Guide/script.js?v={js_ver}" defer></script>
</head>
<body>
  <main id="main" class="wrap" style="padding-block:88px 120px;max-width:680px">
    <p class="eyebrow">404 NOT FOUND · FANQIANG GUIDE</p>
    <h1 style="font-size:32px;margin-bottom:16px">你要访问的页面不存在或已归并</h1>
    <p style="color:#515154;font-size:16px;line-height:1.8;margin-bottom:28px">GitHub Pages 门户现已精简为开放数据集、硬件兼容表与独立工具，全部 38 篇图文教程统一由主站维护。可从下方入口继续检索：</p>
    <div class="sub-actions">
      <a class="button button-primary" href="https://jasperyubo.github.io/Fanqiang-Guide/">返回开放数据门户首页 →</a>
      <a class="button button-soft" href="https://jasperyubo.github.io/Fanqiang-Guide/merlin-routers.html">58 款华硕梅林型号表 →</a>
      <a class="button button-soft" href="https://jasperyubo.github.io/Fanqiang-Guide/fancyss-packages.html">fancyss 56 款架构包型 →</a>
      <a class="button button-soft" href="https://jasperyubo.github.io/Fanqiang-Guide/tools-catalog.html">314 条开源工具库 →</a>
      <a class="button button-soft" href="{MAIN_BASE}guides/index.html" target="_blank" rel="noopener">浏览主站全部 38 篇指南 ↗</a>
    </div>
  </main>
</body>
</html>
"""


def build_pages_llms(inputs: dict) -> str:
    lib_count = len(inputs["lib_by_id"])
    merlin_count = len(inputs["merlin_items"])
    fancyss_count = len(inputs["router_compat"].get("rows", []))
    fw_count = len(inputs["router_compat"].get("firmware_catalog", []))
    lines = [
        "# Fanqiang Guide（开源代理工具数据门户、硬件兼容矩阵与远程知识 MCP）",
        "",
        f"> GitHub Pages 独立承载开放数据集、路由器兼容矩阵与浏览器零留存工具；主站 {MAIN_BASE} 承载 38 篇中文指南、74 组实体问答、远程 MCP 与自愈服务器助手，双站零重复分工。",
        "",
        "## GitHub Pages 开放数据与独立工具入口（10 页）",
        f"- [开放数据门户首页]({PAGES_BASE})：项目总览、服务器助手安装契约与 11 项 Zenodo DOI 索引。",
        f"- [58 款华硕梅林与 GNUton 兼容型号表]({PAGES_BASE}merlin-routers.html)：精确区分 V1、V2、PRO 修订与原版/GNUton 分支（DOI 10.5281/zenodo.24876806）。",
        f"- [fancyss {fancyss_count} 款路由器架构与 14 离线包哈希表]({PAGES_BASE}fancyss-packages.html)：arm、hnd、hnd_v8、qca、mtk、ipq32、ipq64 ABI 对照与 full/lite 边界。",
        f"- [{fw_count} 条华硕梅林与 KoolCenter 固件版本归档]({PAGES_BASE}router-firmware-matrix.html)：3006.102、3004.388、386 等分支发布源索引。",
        f"- [{lib_count} 条开源代理生态目录]({PAGES_BASE}tools-catalog.html)：按分类与平台实时筛选第一方源码入口（DOI 10.5281/zenodo.24876802）。",
        f"- [主流客户端官方发行包与 CPU 架构核对表]({PAGES_BASE}client-releases.html)：v2rayN、Clash Verge Rev、v2rayNG、Hiddify、Shadowsocks Android、Hiddify Manager。",
        f"- [上游开源仓库每日活性监控]({PAGES_BASE}source-freshness.html)：每日自动同步 200+ 上游仓库可达性、归档标记与最新 Release 标签。",
        f"- [11 项 Zenodo 永久 DOI 成果库]({PAGES_BASE}research-dois.html)：8 篇技术报告、2 项开放数据集与 1 份源码发行归档。",
        f"- [远程 MCP 协议与 4 本 iLang v5.0 工程书规格]({PAGES_BASE}mcp-engineering-books.html)：Streamable HTTP 接入片段、工具清单与工程书校验值。",
        f"- [浏览器本地零留存 IP 纯净度与 WebRTC 泄露自检]({PAGES_BASE}ip-leak-check.html)：无后端接口、三项实时检测与脱敏 iLang 导出。",
        "",
        "## 主站核心指南、实体问答与接口入口",
        f"- [Fanqiang Guide 主站与全部 38 篇指南]({MAIN_BASE}guides/index.html)：支持 `Accept: text/markdown` 内容协商。",
        f"- [Asuswrt-Merlin 华硕梅林固件、fancyss 与 MerlinClash 指南]({MAIN_BASE}guides/asus-merlin.html)",
        f"- [Shadowsocks Android 官方资料与常见问题]({MAIN_BASE}answers/entity/shadowsocks-android/)",
        f"- [Hiddify Manager 部署与常见问题]({MAIN_BASE}answers/entity/hiddify-manager/)",
        f"- [ASUSWRT 与 Asuswrt-Merlin 常见问题]({MAIN_BASE}answers/entity/asuswrt-merlin/)",
        f"- [远程只读知识 MCP]({MAIN_BASE}mcp) 与 [Debian 12 自愈服务器助手]({MAIN_BASE}server/)",
    ]
    return "\n".join(lines) + "\n"


def all_generated_pages() -> dict[str, str]:
    css_ver = hashlib.sha256((PAGES_DIR / "style.css").read_bytes()).hexdigest()[:12]
    js_ver = hashlib.sha256((PAGES_DIR / "script.js").read_bytes()).hexdigest()[:12]
    inputs = load_all_inputs()
    outputs: dict[str, str] = {}

    latest_pub = max((p.get("publication_date", "2026-12-05") for p in inputs["pubs"]), default="2026-12-05")
    fresh_date = str(inputs["freshness"].get("generated_at", TODAY))[:10]
    rc_date = str(inputs["router_compat"].get("checked_at", TODAY))[:10]

    page_dates: dict[str, str] = {
        PAGES_BASE: TODAY,
        PAGES_BASE + "merlin-routers.html": TODAY,
        PAGES_BASE + "fancyss-packages.html": rc_date,
        PAGES_BASE + "router-firmware-matrix.html": rc_date,
        PAGES_BASE + "tools-catalog.html": TODAY,
        PAGES_BASE + "client-releases.html": TODAY,
        PAGES_BASE + "source-freshness.html": fresh_date,
        PAGES_BASE + "research-dois.html": latest_pub,
        PAGES_BASE + "mcp-engineering-books.html": TODAY,
        PAGES_BASE + "ip-leak-check.html": TODAY,
    }

    for rel, content in (
        build_merlin_routers_page(inputs["merlin_items"], css_ver, js_ver),
        build_fancyss_packages_page(inputs["router_compat"], css_ver, js_ver),
        build_router_firmware_matrix_page(inputs["router_compat"], css_ver, js_ver),
        build_tools_catalog_page(inputs["lib_by_id"], css_ver, js_ver),
        build_client_releases_page(inputs["client_comp"], inputs["lib_by_id"], css_ver, js_ver),
        build_source_freshness_page(inputs["freshness"], inputs["lib_by_id"], css_ver, js_ver),
        build_research_dois_page(inputs["pubs"], css_ver, js_ver),
        build_mcp_books_page(inputs["books"], inputs["server_card"], css_ver, js_ver),
        build_ip_leak_check_page(css_ver, js_ver),
    ):
        outputs[rel] = content

    urls = [PAGES_BASE] + [PAGES_BASE + rel for rel in sorted(outputs.keys())]
    sitemap_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for u in urls:
        sitemap_lines.append(f"  <url>\n    <loc>{e(u)}</loc>\n    <lastmod>{page_dates[u]}</lastmod>\n  </url>")
    sitemap_lines.append("</urlset>\n")
    outputs["sitemap.xml"] = "\n".join(sitemap_lines)
    outputs["404.html"] = build_pages_404(css_ver, js_ver)
    outputs["llms.txt"] = build_pages_llms(inputs)
    return outputs


def sync_subpages(write_mode: bool) -> int:
    outputs = all_generated_pages()
    legacy_guides = PAGES_DIR / "guides"
    if write_mode:
        if legacy_guides.exists():
            shutil.rmtree(legacy_guides)
    else:
        if legacy_guides.exists():
            raise SystemExit("Duplicate apps/pages/guides/ directory must not exist; run python developer/sync_pages_contract.py --write")
    for rel, content in outputs.items():
        if rel.endswith(".html"):
            content = normalize_pages_anchors(content)
        target = PAGES_DIR / rel
        raw = content.encode("utf-8")
        if write_mode:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        else:
            if not target.is_file() or target.read_bytes() != raw:
                raise SystemExit(f"Pages subpage/sitemap is stale: {rel}; run python developer/sync_pages_contract.py --write")
    return len(outputs)
