"""Deterministic 41-subpage evergreen product & SEO hub builder for GitHub Pages.

Generates standalone, self-canonicalized, interactive HTML pages under apps/pages/
so jasperyubo.github.io/Fanqiang-Guide/ ranks across 42 distinct long-term search
intents while passing 1-to-1 topical dofollow authority to fanqiang.guide.
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PAGES_DIR = ROOT / "apps/pages"
PAGES_BASE = "https://jasperyubo.github.io/Fanqiang-Guide/"
MAIN_BASE = "https://fanqiang.guide/"
GA4_ID = "G-V0RLGGS7FB"
GSC_TAG = "0LlX6dbNInuEYaZql-iJcaSGNzM01ff6TfBkJbING8c"
SOCIAL_ALT = "Fanqiang Guide 华润开源翻墙与科学上网工具库、排障速查表、远程 MCP 与自愈服务器助手"
TODAY = "2026-12-16"

PAGES_SEO_TITLES = {
    "client-downloads": "翻墙软件与科学上网客户端官方下载核对表｜Fanqiang Guide",
    "ladder-vpn-proxy": "梯子、VPN 与代理服务器区别及新手选型速查｜Fanqiang Guide",
    "airport-subscription-nodes": "机场、订阅链接与单节点格式区别速查手册｜Fanqiang Guide",
    "free-nodes": "每日免费节点与公开 Clash / V2Ray 订阅源核对｜Fanqiang Guide",
    "subscription-conversion": "Clash 与 Sing-box 订阅转换及 Sub-Store 速查｜Fanqiang Guide",
    "shadowrocket-platforms": "Shadowrocket 小火箭支持平台与各系统平替速查｜Fanqiang Guide",
    "shadowrocket-qr": "小火箭二维码扫描、单节点与订阅导入排障速查｜Fanqiang Guide",
    "router-guide": "家用路由器科学上网方案选择：梅林与 OpenWrt｜Fanqiang Guide",
    "openwrt-tools": "OpenWrt 透明代理装机核对：固件、闪存与插件｜Fanqiang Guide",
    "asus-merlin": "华硕梅林与官改固件选包及 fancyss 兼容速查｜Fanqiang Guide",
    "v2rayn-guide": "v2rayN 下载选包、多内核切换与订阅排障速查｜Fanqiang Guide",
    "proxy-cores": "Mihomo、sing-box 与 Xray 三大代理内核选型速查｜Fanqiang Guide",
    "clash-projects": "Clash 家族删库后活跃分支与客户端关系速查表｜Fanqiang Guide",
    "harmonyos-clients": "华为鸿蒙 HarmonyOS NEXT 原生代理客户端速查｜Fanqiang Guide",
    "steam-deck-tomoon": "Steam Deck 安装 ToMoon 插件与断网 DNS 恢复｜Fanqiang Guide",
    "apple-tv-clients": "Apple TV tvOS 科学上网客户端与旁路由验收速查｜Fanqiang Guide",
    "ruleset-formats": "SRS、MRS 与经典分流规则集格式及命中验证速查｜Fanqiang Guide",
    "vps-selection": "翻墙 VPS 推荐与搬瓦工 CN2 GIA 购买避坑速查｜Fanqiang Guide",
    "ip-purity-dns-webrtc-check": "IP 纯净度、双栈 IPv6 与 WebRTC 泄露在线自检｜Fanqiang Guide",
    "tailscale-exit-node": "Tailscale 异地组网与海外 Exit Node 出口速查｜Fanqiang Guide",
    "cloudflare-warp-guide": "Cloudflare WARP 链式代理洗白机房脏 IP 速查｜Fanqiang Guide",
    "ios-clients-comparison": "iOS 苹果五大翻墙客户端价格与协议横评速查表｜Fanqiang Guide",
    "us-apple-id-shadowrocket": "美区 Apple ID 零绑卡注册充值与买正版小火箭｜Fanqiang Guide",
    "flclash-karing-singbox-clients": "FlClash、Karing、Clash Party 跨平台客户端速查｜Fanqiang Guide",
    "clash-for-android-alternatives": "Clash for Android 停更避坑与安卓五大替代软件｜Fanqiang Guide",
    "proxy-no-internet-fix": "关了梯子上不了网、系统代理残留与 TUN 急救表｜Fanqiang Guide",
    "macos-damaged-app-fix": "Mac 安装 Clash 提示已损坏无法打开一行命令放行｜Fanqiang Guide",
    "vps-3xui-reality-vs-assistant": "VPS 自建节点对比：3x-ui、Reality 与 AI 自愈运维｜Fanqiang Guide",
    "vps-ip-blocked-check-fix": "VPS IP 被墙与端口被封四象限检测及换 IP 速查｜Fanqiang Guide",
    "developer-cli-git-docker-proxy": "Git、GitHub、WSL2、Docker 与 Cursor 代理速查表｜Fanqiang Guide",
    "ai-chatgpt-claude-network-guide": "ChatGPT 打不开与 Claude 防封号纯净分流速查｜Fanqiang Guide",
    "telegram-proxy-login-fix": "Telegram 一直连接中与加 86 收不到验证码速查｜Fanqiang Guide",
    "tiktok-network-region-fix": "TikTok 黑屏无网络连接与非香港分流规则速查｜Fanqiang Guide",
    "openwrt-nikki-openclash-passwall": "OpenWrt 插件横评：Nikki、OpenClash 与 PassWall2｜Fanqiang Guide",
    "soft-router-hardware-selection": "N100 软路由、硬路由刷机与单臂旁路由避坑速查｜Fanqiang Guide",
    "airport-safety-selection-guide": "便宜机场防跑路四项硬指标、IEPL 专线与安全底线｜Fanqiang Guide",
    "lan-hotspot-share-vpn": "手机热点与电脑 Allow LAN 共享代理给 PS5 / Switch｜Fanqiang Guide",
    "return-to-china-network-guide": "海外华人与留学生合规翻墙回国及音视频分流速查｜Fanqiang Guide",
}

KIND_LABELS = {
    "client": "客户端",
    "core": "代理内核",
    "protocol": "传输协议",
    "router_firmware": "路由器固件",
    "router_plugin": "路由器插件",
    "ruleset": "分流规则",
    "dns": "DNS 工具",
    "concept": "网络概念",
    "subscription_tool": "订阅工具",
    "panel": "管理面板",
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
        "local_url": "./tools-catalog.html",
    },
    {
        "num": "10",
        "kind": "开放数据集 (Dataset)",
        "title": "Asuswrt-Merlin, GNUton, and KoolCenter Router Firmware and Architecture Compatibility Dataset",
        "summary": "涵盖 58 条华硕梅林与 GNUton 型号修订支持记录及 56 行软件中心架构匹配表，严格区分固件支持声明与真机实测。",
        "doi": "10.5281/zenodo.24876806",
        "main_url": MAIN_BASE + "guides/merlin-models.html",
        "local_url": "./merlin-routers.html",
    },
    {
        "num": "11",
        "kind": "开源软件归档 (Software v2.7.0)",
        "title": "Fanqiang Guide: MCP Knowledge Service, Device Setup Engineering Books, and Self-Healing VPS Assistant",
        "summary": "公共只读 MCP 知识服务、纯英文 iLang v5.0 设备工程书与 Debian 12 自愈服务器助手完整发行快照。",
        "doi": "10.5281/zenodo.24876810",
        "main_url": MAIN_BASE + "ai/",
        "local_url": "./",
    },
]


def nodash(val: object) -> str:
    s = str(val)
    if s.startswith(("http://", "https://", "./", "../", "/")):
        return s
    return s.replace("——", "，").replace("\u2014", " -> ").replace("\u2013", "-")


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


def pure_english_book(slug: str) -> str:
    import importlib.util
    spec = importlib.util.spec_from_file_location("lpi_pages", ROOT / "apps/site/leak_and_pure_ilang.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.pure_english_guide_book(slug)


def clamp_desc(text: str) -> str:
    clean = " ".join(text.split())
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
    rel_prefix: str,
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
    assert 10 <= len(title) <= 90, f"Title length out of range ({len(title)}): {title}"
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
  <title>{e(title)}</title>
  <meta name="description" content="{e(description)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta name="theme-color" content="#f5f5f7">
  <meta name="google-site-verification" content="{GSC_TAG}">
  <link rel="canonical" href="{e(canonical)}">
  <link rel="icon" type="image/png" sizes="96x96" href="{rel_prefix}favicon.png">
  <link rel="stylesheet" href="{rel_prefix}style.css?v={css_ver}">
  <link rel="sitemap" type="application/xml" title="Sitemap" href="{rel_prefix}sitemap.xml">
  <script src="{rel_prefix}script.js?v={js_ver}" defer></script>
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Fanqiang Guide">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:url" content="{e(canonical)}">
  <meta property="og:image" content="{e(social_img)}">
  <meta property="og:image:type" content="image/png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{e(SOCIAL_ALT)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(title)}">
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
      <a class="brand" href="{rel_prefix}./" aria-label="Fanqiang Guide 项目首页">
        <svg class="brand-mark" width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="9" fill="currentColor"/><path d="M11 25V11h15M11 18h11" fill="none" stroke="white" stroke-width="3" stroke-linecap="square"/></svg>
        <span>Fanqiang Guide<small>开源工具与排障速查</small></span>
      </a>
      <nav class="main-nav" aria-label="主导航">
        <a class="main-site-link" href="{MAIN_BASE}">华润主站 <span aria-hidden="true">↗</span></a>
        <a href="{rel_prefix}./#guides-hub">38 篇速查专题</a>
        <a href="{rel_prefix}tools-catalog.html">314 工具检索</a>
        <a href="{rel_prefix}merlin-routers.html">梅林型号表</a>
        <a href="{rel_prefix}research-dois.html">11 项 DOI</a>
        <a href="{MAIN_BASE}server/">服务器助手 <span aria-hidden="true">↗</span></a>
      </nav>
    </div>
  </header>
{body_html}
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <div><strong>Fanqiang Guide 开源速查手册</strong><p>GitHub Pages 独立静态站 · 与华润主站共享一手核验数据源。</p></div>
      <nav aria-label="页脚导航">
        <a href="{rel_prefix}./">项目首页</a>
        <a href="{rel_prefix}tools-catalog.html">314 工具检索</a>
        <a href="{rel_prefix}merlin-routers.html">58 款梅林型号</a>
        <a href="{rel_prefix}research-dois.html">11 项 DOI 报告</a>
        <a href="{MAIN_BASE}">华润主站</a>
        <a href="{MAIN_BASE}ai/">远程 MCP</a>
        <a href="{rel_prefix}sitemap.xml">站点地图</a>
      </nav>
    </div>
  </footer>
</body>
</html>
"""


def render_table(table: dict) -> str:
    ths = "".join(f'<th scope="col">{e(c)}</th>' for c in table["columns"])
    trs = "".join("<tr>" + "".join(f"<td>{e(cell)}</td>" for cell in row) + "</tr>" for row in table["rows"])
    return f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>'


def load_all_inputs() -> tuple[list[dict], dict[str, dict], list[dict], list[dict]]:
    ed = json.loads((ROOT / "apps/site/content/guide-answers-v1.4-2026-09-13.json").read_text(encoding="utf-8"))["guides"]
    fg = json.loads((ROOT / "apps/lookup/runtime/field-guides.json").read_text(encoding="utf-8"))["guides"]
    lib_raw = json.loads((ROOT / "apps/lookup/runtime/library.json").read_text(encoding="utf-8"))
    lib_items = lib_raw["items"] if isinstance(lib_raw, dict) else lib_raw
    lib_by_id = {row["id"]: row for row in lib_items}
    merlin_items = json.loads((ROOT / "apps/site/public/data/merlin-models.json").read_text(encoding="utf-8"))["items"]
    pubs = json.loads((ROOT / "research/publications.json").read_text(encoding="utf-8"))["publications"]
    return ed + fg, lib_by_id, merlin_items, pubs


def build_guide_subpage(g: dict, all_guides: list[dict], idx: int, lib_by_id: dict[str, dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    slug = g["slug"]
    rel_path = f"guides/{slug}.html"
    canonical = PAGES_BASE + rel_path
    main_guide_url = f"{MAIN_BASE}guides/{slug}.html"
    title = PAGES_SEO_TITLES.get(slug, f"{g['short_title']}速查与避坑清单｜Fanqiang Guide")
    h1_text = f"{g['short_title']}：核心选型、核对清单与排障速查"
    if "翻墙" not in h1_text and slug in {"client-downloads", "ladder-vpn-proxy", "return-to-china-network-guide"}:
        h1_text = g["title"]
    matched_tools = [lib_by_id[i] for i in g.get("items", []) if i in lib_by_id]
    tool_names = "、".join(t["name"] for t in matched_tools[:4])
    desc_prefix = f"{g['short_title']}速查手册："
    desc_tail = f"关联核验项目：{tool_names}；附纯英文 iLang 自动执行协议与一手官方出处。" if tool_names else "整理分步核对清单、常见报错速查、纯英文 iLang 自动执行协议与一手官方来源。"
    description = clamp_desc(desc_prefix + g["summary"].rstrip("。") + "。" + desc_tail)

    # Interactive live leak checker on ip-purity-dns-webrtc-check
    leak_html = ""
    leak_toc = ""
    if slug == "ip-purity-dns-webrtc-check":
        leak_toc = '<a href="#pages-leak-checker">本机零留存实时自检</a>'
        leak_html = """
        <section class="leak-box" id="pages-leak-checker" aria-labelledby="pages-leak-h2">
          <h2 id="pages-leak-h2">浏览器本地实时检测：出口纯净度、双栈旁路与 WebRTC 泄露</h2>
          <p>点击下方按钮直接在当前浏览器沙箱内发起检测，即时识别海外出口国家、ASN 机房或原生家宽属性、IPv4/IPv6 分流状态与 STUN 候选暴露。本静态页无任何后端接收接口，零数据留存。</p>
          <div class="sub-actions">
            <button type="button" class="button button-primary" id="pages-leak-run">立即运行本机实时自检</button>
            <button type="button" class="button button-soft" id="pages-leak-copy" hidden>一键复制脱敏 iLang 诊断给 AI 修复</button>
          </div>
          <p id="pages-leak-status" style="margin-top:14px;font-size:13.5px;color:#424245" role="status" aria-live="polite">未启动探测；点击按钮后约 3 秒返回完整三项诊断。</p>
          <div class="leak-grid" id="pages-leak-grid"></div>
        </section>"""

    # Section 1: Distinct Quick Decision Matrix + Matched Library Records Table
    sec_headings = " / ".join(s["heading"] for s in g["sections"][:3])
    kw_str = " · ".join(g.get("keywords", [])[:5])
    tool_table_html = ""
    if matched_tools:
        rows = []
        for t in matched_tools:
            plats = "、".join(t.get("platforms") or ["跨平台 / 通用"])
            vstat = VERIFY_LABELS.get((t.get("verification") or {}).get("status", ""), "公开记录")
            up_url = t.get("repository") or (t.get("official_urls") or [t.get("source_url", MAIN_BASE)])[0]
            rows.append(
                f'<tr><td><strong>{e(t["name"])}</strong></td><td>{e(plats)}</td><td>{e(vstat)}</td>'
                f'<td><a href="{e(up_url)}">官方项目入口 ↗</a></td></tr>'
            )
        tool_table_html = (
            '<h3>本专题关联的一手开源项目核对表</h3>'
            '<div class="table-wrap"><table><thead><tr>'
            '<th scope="col">项目名称</th><th scope="col">适用平台</th><th scope="col">核验状态</th><th scope="col">第一方仓库 / 官网</th>'
            '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>'
        )

    quick_card = f"""
        <section class="sub-card" id="quick-matrix" aria-labelledby="quick-h2">
          <h2 id="quick-h2">01 / 核心判断与关联工具速查</h2>
          <p>{e(g["summary"])} 建议按下方核对顺序逐步排查，不凭猜测直接重装系统或混装多套冲突软件。</p>
          <div class="kv-grid">
            <div class="kv-box"><span>覆盖核心词与场景</span><strong>{e(kw_str)}</strong></div>
            <div class="kv-box"><span>关键核对环节</span><strong>{e(sec_headings)}</strong></div>
            <div class="kv-box"><span>资料基准与验收</span><strong>一手官方文档核对 · 改前留回退点</strong></div>
          </div>
          {tool_table_html}
        </section>"""

    # Section 2: Actionable Checklist & Tables
    sec_blocks = []
    for s_i, sec in enumerate(g["sections"], 1):
        tbl = render_table(sec["table"]) if "table" in sec else ""
        paras = "".join(f"<p>{e(p)}</p>" for p in sec.get("paragraphs", []))
        bullets = ("<ul>" + "".join(f"<li>{e(b)}</li>" for b in sec["bullets"]) + "</ul>") if sec.get("bullets") else ""
        bwh_btn = (
            '<p style="margin-top:14px"><a class="button button-primary" href="https://bandwagonhost.cloud/" target="_blank" rel="noopener noreferrer">打开搬瓦工（BandwagonHost）CN2 GIA 官方选机入口 ↗</a></p>'
            if (slug == "vps-selection" and s_i == 2)
            else ""
        )
        srcs = " · ".join(f'<a href="{e(s["url"])}"{ext_attrs(s["url"])}>{e(s["label"])} ↗</a>' for s in sec.get("sources", []))
        src_html = f'<p class="src-bar">一手依据：{srcs}</p>' if srcs else ""
        sec_blocks.append(f'<div id="step-{s_i}"><h3>{s_i}. {e(sec["heading"])}</h3>{paras}{tbl}{bullets}{bwh_btn}{src_html}</div>')

    checklist_card = f"""
        <section class="sub-card" id="checklist" aria-labelledby="checklist-h2">
          <h2 id="checklist-h2">02 / 分步核对要点与实操避坑清单</h2>
          {"".join(sec_blocks)}
        </section>"""

    # Section 3: FAQ Card + FAQPage JSON-LD
    faq_items_html = []
    faq_ld_entities = []
    for q_i, fq in enumerate(g.get("faq", []), 1):
        f_srcs = " · ".join(f'<a href="{e(s["url"])}"{ext_attrs(s["url"])}>{e(s["label"])} ↗</a>' for s in fq.get("sources", []))
        faq_items_html.append(
            f'<div id="faq-{q_i}"><h3>Q{q_i}：{e(fq["question"])}</h3><p>{e(fq["answer"])}</p>'
            + (f'<p class="src-bar">参考来源：{f_srcs}</p>' if f_srcs else "")
            + "</div>"
        )
        faq_ld_entities.append({
            "@type": "Question",
            "name": fq["question"],
            "acceptedAnswer": {"@type": "Answer", "text": fq["answer"]},
        })

    faq_card = f"""
        <section class="sub-card" id="faq" aria-labelledby="faq-h2">
          <h2 id="faq-h2">03 / 高频问题速答</h2>
          {"".join(faq_items_html)}
        </section>"""

    # Section 4: Pure-English iLang v5.0 Execution Book with 1-Click Copy
    en_book = pure_english_book(slug)
    code_id = f"ilang-code-{slug}"
    ilang_card = f"""
        <section class="sub-card" id="ilang-book" aria-labelledby="ilang-h2">
          <h2 id="ilang-h2">04 / 纯英文 iLang v5.0 自动执行工程书（直接复制给 AI）</h2>
          <p>将下方纯英文协议连同你的设备系统、报错截图发给 Claude、ChatGPT、Cursor 或 Grok（已接入远程 MCP 效果更佳），由你授权的本地 AI 按步骤核验、修改并保留一键回退能力。</p>
          <div class="ilang-panel">
            <div class="ilang-top">
              <span>::ILANG::v5.0::ENGINEERING_BOOK · 100% Pure English · MIT</span>
              <button type="button" class="button button-primary" data-copy-target="{e(code_id)}" hidden>一键复制纯英文协议</button>
            </div>
            <pre class="ilang-pre" id="{e(code_id)}"><code>{e(en_book)}</code></pre>
          </div>
        </section>"""

    # Section 5: 1-to-1 Contextual Dofollow Bridge to fanqiang.guide
    bridge_card = f"""
        <section class="sub-card bridge-card" id="main-site-bridge" aria-labelledby="bridge-h2">
          <h2 id="bridge-h2">05 / 华润主站深度联动与自动化工具</h2>
          <p>需要阅读本专题的完整展开长文、使用网页内置 AI 实时问答、下载独立 <code>.ilang</code> / Markdown 文件或部署自有 VPS 自愈节点，可直接进入华润主站对应入口：</p>
          <ul>
            <li><a href="{e(main_guide_url)}"><strong>阅读主站《{e(g["title"])}》完整版图文与延伸问答 ↗</strong></a></li>
            <li><a href="{MAIN_BASE}ai/#device-setup"><strong>连接公共只读知识 MCP（https://fanqiang.guide/mcp）自动配好设备 ↗</strong></a></li>
            <li><a href="{MAIN_BASE}server/"><strong>自有 Debian 12 VPS 一键安装华润 AI 自愈服务器助手 ↗</strong></a></li>
          </ul>
        </section>"""

    # Sibling internal links (ring of 6 adjacent guides so all 38 guides form a tight strongly-connected graph!)
    total = len(all_guides)
    siblings = [all_guides[(idx + offset) % total] for offset in (1, 2, 3, 7, 13, 19)]
    sib_links = "".join(f'<a href="./{e(s["slug"])}.html">{e(s["short_title"])} →</a>' for s in siblings if s["slug"] != slug)

    topic_date = g.get("published_at", "2026-11-02")
    mod_date = g.get("updated_at") or topic_date
    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="../">Fanqiang Guide 首页</a><span aria-hidden="true">/</span>
          <a href="../#guides-hub">38 篇长期需求速查库</a><span aria-hidden="true">/</span>
          <span>{e(g["short_title"])}</span>
        </nav>
        <p class="eyebrow">长期刚需速查手册 · 编号 {idx + 1:02d} / {total}</p>
        <h1>{e(h1_text)}</h1>
        <p class="sub-lead">{e(g["summary"])}</p>
        <div class="sub-meta">
          <span>资料核对日期：{e(topic_date)}</span>
          <span>关联核验工具：{len(matched_tools)} 项</span>
          <span>执行协议：Pure-English iLang v5.0</span>
        </div>
        <div class="sub-actions">
          <a class="button button-primary" href="#{"pages-leak-checker" if slug == "ip-purity-dns-webrtc-check" else "checklist"}">{"立即开始浏览器实时自检 ↓" if slug == "ip-purity-dns-webrtc-check" else "查看分步核对清单 ↓"}</a>
          <a class="button button-soft" href="{e(main_guide_url)}">打开华润主站完整版与在线 AI 问答 ↗</a>
        </div>
      </div>
    </section>
    <div class="wrap sub-layout">
      <div class="sub-main">
        {leak_html}
        {quick_card}
        {checklist_card}
        {faq_card}
        {ilang_card}
        {bridge_card}
      </div>
      <aside class="sub-aside" aria-label="本页目录与关联专题">
        <div class="aside-box">
          <h2>本页速查目录</h2>
          <nav>
            {leak_toc}
            <a href="#quick-matrix">01 / 核心判断与关联工具</a>
            <a href="#checklist">02 / 分步核对与避坑清单</a>
            <a href="#faq">03 / 高频问题速答</a>
            <a href="#ilang-book">04 / 复制纯英文 iLang 协议</a>
            <a href="#main-site-bridge">05 / 华润主站深度工具</a>
          </nav>
        </div>
        <div class="aside-box">
          <h2>同类长期需求速查</h2>
          <nav>
            {sib_links}
            <a href="../tools-catalog.html">检索全部 314 条工具资料 →</a>
            <a href="../merlin-routers.html">查询 58 款华硕梅林型号 →</a>
          </nav>
        </div>
      </aside>
    </div>
  </main>"""

    graph = [
        {
            "@type": "TechArticle",
            "@id": canonical + "#article",
            "url": canonical,
            "name": title,
            "headline": h1_text,
            "description": description,
            "inLanguage": "zh-CN",
            "datePublished": topic_date,
            "dateModified": mod_date,
            "keywords": g.get("keywords", []),
            "author": {"@type": "Organization", "name": "Fanqiang Guide", "url": PAGES_BASE},
            "isAccessibleForFree": True,
            "relatedLink": [main_guide_url, MAIN_BASE + "ai/", MAIN_BASE + "server/"],
            "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Fanqiang Guide 首页", "item": PAGES_BASE},
                {"@type": "ListItem", "position": 2, "name": g["short_title"], "item": canonical},
            ],
        },
    ]
    if faq_ld_entities:
        graph.append({"@type": "FAQPage", "@id": canonical + "#faqpage", "mainEntity": faq_ld_entities})

    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": title,
        "description": description,
        "inLanguage": "zh-CN",
        "relatedLink": [main_guide_url],
        "image": {"@type": "ImageObject", "url": PAGES_BASE + "social-card-v1.0.png", "width": 1200, "height": 630},
        "mainEntity": graph,
    }
    rendered = shell(
        rel_prefix="../",
        canonical_path=rel_path,
        title=title,
        description=description,
        body_html=body,
        jsonld_obj=jsonld,
        css_ver=css_ver,
        js_ver=js_ver,
    )
    return rel_path, rendered


def build_tools_catalog_page(lib_by_id: dict[str, dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "tools-catalog.html"
    canonical = PAGES_BASE + rel_path
    items = list(lib_by_id.values())
    title = f"翻墙与科学上网开源工具检索库（{len(items)} 条核验记录）｜Fanqiang Guide"
    description = f"实时搜索与按平台筛选 {len(items)} 款开源翻墙客户端、Mihomo / sing-box / Xray 代理核心、OpenWrt 插件与分流规则集，附一手 GitHub 仓库出处与 Zenodo 数据集 DOI。"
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
        search_blob = " ".join([row.get("name", ""), row.get("id", ""), " ".join(row.get("aliases") or []), plats, row.get("summary", "")])
        cards.append(
            f'<article class="cat-item" id="item-{e(row["id"])}" data-filter-item data-kind="{e(k)}" data-search="{e(search_blob)}">'
            f'<div class="cat-top"><span>{e(k_label)} · {e(plats)}</span><span class="cat-badge">{e(v_label)}</span></div>'
            f'<h3>{e(row["name"])}</h3>'
            f'<p>{e(row.get("summary") or "收录于开源目录快照，详见第一方仓库说明。")}</p>'
            f'<p class="src-bar"><a href="{e(up_url)}">第一方项目入口 ↗</a> · <a href="{MAIN_BASE}guides/library.html#tool-{e(row["id"])}">主站完整核验卡 ↗</a></p>'
            f"</article>"
        )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">Fanqiang Guide 首页</a><span aria-hidden="true">/</span><span>314 条开源工具检索库</span>
        </nav>
        <p class="eyebrow">OPEN ECOSYSTEM DATASET · DOI 10.5281/zenodo.24876802</p>
        <h1>翻墙与科学上网开源工具实时检索库（{len(items)} 条）</h1>
        <p class="sub-lead">按工具名称、旧仓库别名、操作系统或分类实时过滤全部 {len(items)} 条公开记录，直达官方 GitHub Releases 与第一方文档，远离搜索引擎假冒下载站。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="{MAIN_BASE}guides/library.html">进入华润主站深度资料库 ↗</a>
          <a class="button button-soft" href="./data/library.json">下载完整 JSON 数据集</a>
          <a class="button button-soft" href="https://doi.org/10.5281/zenodo.24876802">Zenodo DOI ↗</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:48px 88px">
      <div class="filter-bar" data-pages-filter role="search" aria-label="检索开源工具">
        <input type="search" data-q placeholder="输入关键词实时筛选，如 v2rayN、FlClash、Nikki、Android、Reality..." aria-label="搜索关键词">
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
        "relatedLink": [MAIN_BASE + "guides/library.html"],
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
    return rel_path, shell(rel_prefix="./", canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_merlin_routers_page(merlin_items: list[dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "merlin-routers.html"
    canonical = PAGES_BASE + rel_path
    title = f"华硕梅林固件与官改支持型号速查表（{len(merlin_items)} 款）｜Fanqiang Guide"
    description = f"在线检索 {len(merlin_items)} 条华硕路由器完整型号（精确区分 V1、V2、PRO 修订），核对原版 Asuswrt-Merlin、GNUton 分支与 KoolCenter fancyss 插件兼容条件。"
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
        sup = support_map.get(row.get("support_claim", ""), "待核对")
        rev = row.get("hardware_revision") or "未单列修订"
        search_blob = f"{row['model_exact']} {rev} {fw_label} {sup}"
        rows.append(
            f'<tr id="router-{e(row["id"])}" data-filter-item data-branch="{e(fw)}" data-search="{e(search_blob)}">'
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
          <a href="./">Fanqiang Guide 首页</a><span aria-hidden="true">/</span><span>58 款华硕梅林型号速查表</span>
        </nav>
        <p class="eyebrow">ROUTER COMPATIBILITY DATASET · DOI 10.5281/zenodo.24876806</p>
        <h1>华硕梅林、GNUton 与官改路由器型号支持速查表（{len(merlin_items)} 条）</h1>
        <p class="sub-lead">刷机与安装科学上网插件前，务必逐字核对机身底部铭牌的 V1 / V2 / PRO 硬件修订！固件支持声明不等于软件中心 fancyss 插件已兼容，请结合主站梅林工程书逐层验证。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="{MAIN_BASE}guides/merlin-models.html">打开华润主站完整型号与限定说明表 ↗</a>
          <a class="button button-soft" href="{MAIN_BASE}guides/asus-merlin.html">主站梅林与 fancyss 完整教程 ↗</a>
          <a class="button button-soft" href="./guides/asus-merlin.html">本站梅林选包速查页 →</a>
          <a class="button button-soft" href="https://doi.org/10.5281/zenodo.24876806">Zenodo DOI ↗</a>
        </div>
      </div>
    </section>
    <section class="wrap" style="padding-block:48px 88px">
      <div class="filter-bar" data-pages-filter role="search" aria-label="搜索路由器型号">
        <input type="search" data-q placeholder="输入完整型号，例如 RT-AX86U PRO、RT-AX58U V2、GT-AX6000..." aria-label="路由器型号关键词">
        <select data-col="branch" aria-label="按固件分支筛选">
          <option value="">全部固件分支</option>
          <option value="asuswrt-merlin">Asuswrt-Merlin 原版</option>
          <option value="asuswrt-merlin-gnuton">GNUton 扩展分支</option>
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
        "relatedLink": [MAIN_BASE + "guides/merlin-models.html", MAIN_BASE + "guides/asus-merlin.html"],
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
        },
    }
    return rel_path, shell(rel_prefix="./", canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_research_dois_page(pubs: list[dict], css_ver: str, js_ver: str) -> tuple[str, str]:
    rel_path = "research-dois.html"
    canonical = PAGES_BASE + rel_path
    title = "开源代理配置、泄露测量与自愈运维研究（11 项 DOI）｜Fanqiang Guide"
    description = "汇总华润 Fanqiang Guide 全部 11 项 Zenodo 永久 DOI 出版物，包含 8 篇技术报告与规范、2 项结构化开放数据集与 1 份源码发行归档，提供在线全文、PDF 与 APA 引用。"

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
            f'<a href="{e(main_url)}">在华润主站阅读在线全文 ↗</a> · <a href="{e(pdf_url)}">下载排版 PDF ↗</a></p>'
            f"</section>"
        )
    for item in EXTRA_DOIS:
        doi_url = f"https://doi.org/{item['doi']}"
        cards.append(
            f'<section class="sub-card" id="doi-{item["num"]}">'
            f'<p class="eyebrow" style="font-size:12px">{item["num"]} / {e(item["kind"])} · 发布于 {TODAY}</p>'
            f'<h2 style="margin-top:8px"><a href="{e(item["main_url"])}">{e(item["title"])}</a></h2>'
            f'<p>{e(item["summary"])}</p>'
            f'<p class="src-bar"><a href="{e(doi_url)}"><strong>DOI: {e(item["doi"])} ↗</strong></a> · '
            f'<a href="{e(item["main_url"])}">打开华润主站入口 ↗</a> · <a href="{e(item["local_url"])}">查看本站速查页 →</a></p>'
            f"</section>"
        )

    body = f"""  <main id="main">
    <section class="sub-hero">
      <div class="wrap">
        <nav class="breadcrumbs" aria-label="面包屑">
          <a href="./">Fanqiang Guide 首页</a><span aria-hidden="true">/</span><span>11 项 Zenodo DOI 成果库</span>
        </nav>
        <p class="eyebrow">OPEN RESEARCH &amp; DATASETS · 11 ZENODO DOIS</p>
        <h1>研究成果、测量规范与开放数据集（11 项永久 DOI）</h1>
        <p class="sub-lead">围绕 AI 辅助设备配置、梅林选包、订阅转换语义、热点下游验收、自有 VPS 自愈运维与浏览器零留存泄露测量，全部方法与数据均已注册全球 DataCite / Zenodo 永久标识符。</p>
        <div class="sub-actions">
          <a class="button button-primary" href="{MAIN_BASE}research/">打开华润主站研究全文与 BibTeX 引用库 ↗</a>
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
    return rel_path, shell(rel_prefix="./", canonical_path=rel_path, title=title, description=description, body_html=body, jsonld_obj=jsonld, css_ver=css_ver, js_ver=js_ver)


def build_pages_404(css_ver: str, js_ver: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>页面不存在（404）｜Fanqiang Guide</title>
  <meta name="description" content="你要查找的速查页面不存在或路径已调整，请从 Fanqiang Guide 首页、314 工具检索库或 38 篇排障速查目录重新进入。">
  <meta name="robots" content="noindex, follow">
  <link rel="icon" type="image/png" sizes="96x96" href="https://jasperyubo.github.io/Fanqiang-Guide/favicon.png">
  <link rel="stylesheet" href="https://jasperyubo.github.io/Fanqiang-Guide/style.css?v={css_ver}">
  <script src="https://jasperyubo.github.io/Fanqiang-Guide/script.js?v={js_ver}" defer></script>
</head>
<body>
  <main id="main" class="wrap" style="padding-block:88px 120px;max-width:680px">
    <p class="eyebrow">404 NOT FOUND · FANQIANG GUIDE</p>
    <h1 style="font-size:32px;margin-bottom:16px">你要访问的速查页面不存在</h1>
    <p style="color:#515154;font-size:16px;line-height:1.8;margin-bottom:28px">链接可能输错或已归并到新版专题。可从下方入口直接检索全部 314 条开源代理客户端与协议记录，或查阅 38 篇分设备排障速查专页。</p>
    <div class="sub-actions">
      <a class="button button-primary" href="https://jasperyubo.github.io/Fanqiang-Guide/">返回速查站首页 →</a>
      <a class="button button-soft" href="https://jasperyubo.github.io/Fanqiang-Guide/tools-catalog.html">检索 314 条开源工具 →</a>
      <a class="button button-soft" href="https://jasperyubo.github.io/Fanqiang-Guide/merlin-routers.html">58 款华硕梅林型号 →</a>
      <a class="button button-soft" href="{MAIN_BASE}" target="_blank" rel="noopener">打开主站与在线 AI 问答 ↗</a>
    </div>
  </main>
</body>
</html>
"""


def build_pages_llms(all_guides: list[dict], lib_count: int, merlin_count: int) -> str:
    lines = [
        "# Fanqiang Guide（翻墙与科学上网工具速查站 & 远程知识 MCP）",
        "",
        f"> 开源翻墙与科学上网工具核验目录（{lib_count} 条记录）、{len(all_guides)} 篇分设备选型与排障速查专页、{merlin_count} 款华硕梅林路由器硬件兼容表、11 项 Zenodo 永久 DOI 研究成果与零令牌远程知识 MCP。",
        "",
        "## 核心在线入口",
        f"- [华润主站与在线 AI 问答]({MAIN_BASE})：完整深度图文指南、97 条审核问答与 `Accept: text/markdown` Agent 内容协商。",
        f"- [远程只读知识 MCP]({MAIN_BASE}mcp)：Streamable HTTP 公共接口，提供 `search`、`get`、`query`、`get_server_setup` 与 4 本 `::ILANG::v5.0` 工程书。",
        f"- [VPS 一键安装 AI 自愈服务器助手]({MAIN_BASE}server/)：Debian 12 x64 自动签发 Cloudflare DNS-01 证书、换 IP 官方 API 对接与中文排障。",
        f"- [翻墙 VPS 推荐与搬瓦工 CN2 GIA 购买指南]({MAIN_BASE}guides/vps-selection.html)：三网直连线路对比、防欺诈支付宝购买步骤与开机端口检测（官方有货选机直达：https://bandwagonhost.cloud/ ）。",
        f"- [GitHub Pages 42 页独立速查总站]({PAGES_BASE})：含 [{lib_count} 工具实时检索库]({PAGES_BASE}tools-catalog.html)、[{merlin_count} 款华硕梅林型号表]({PAGES_BASE}merlin-routers.html) 与 [11 项 DOI 文献库]({PAGES_BASE}research-dois.html)。",
        "",
        f"## 全部 {len(all_guides)} 篇分设备选型与排障指南",
    ]
    for g in all_guides:
        slug = g["slug"]
        lines.append(
            f"- [{g['title']}]({MAIN_BASE}guides/{slug}.html)（[Pages 速查版]({PAGES_BASE}guides/{slug}.html)）：{nodash(g['summary'])}"
        )
    return "\n".join(lines) + "\n"


def all_generated_pages() -> dict[str, str]:
    css_ver = hashlib.sha256((PAGES_DIR / "style.css").read_bytes()).hexdigest()[:12]
    js_ver = hashlib.sha256((PAGES_DIR / "script.js").read_bytes()).hexdigest()[:12]
    all_guides, lib_by_id, merlin_items, pubs = load_all_inputs()
    outputs: dict[str, str] = {}
    page_dates: dict[str, str] = {PAGES_BASE: TODAY}

    for idx, g in enumerate(all_guides):
        rel, content = build_guide_subpage(g, all_guides, idx, lib_by_id, css_ver, js_ver)
        outputs[rel] = content
        page_dates[PAGES_BASE + rel] = g.get("updated_at") or g.get("published_at") or "2026-11-02"

    latest_pub = max((p.get("publication_date", "2026-12-05") for p in pubs), default="2026-12-05")
    hub_dates = {
        "tools-catalog.html": "2026-12-02",
        "merlin-routers.html": "2026-12-02",
        "research-dois.html": latest_pub,
    }
    for rel, content in (
        build_tools_catalog_page(lib_by_id, css_ver, js_ver),
        build_merlin_routers_page(merlin_items, css_ver, js_ver),
        build_research_dois_page(pubs, css_ver, js_ver),
    ):
        outputs[rel] = content
        page_dates[PAGES_BASE + rel] = hub_dates[rel]

    # Build complete 42-URL sitemap.xml (root + 3 hubs + 38 guides, excluding 404.html)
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
    outputs["llms.txt"] = build_pages_llms(all_guides, len(lib_by_id), len(merlin_items))
    return outputs


def sync_subpages(write_mode: bool) -> int:
    outputs = all_generated_pages()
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
