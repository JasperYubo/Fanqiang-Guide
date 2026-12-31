'''Build the first-party server onboarding page and its homepage discovery.'''
from __future__ import annotations

import gzip
import html
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from product_contract import product_facts, public_contract, render_checklist, markdown_checklist

FACTS = product_facts()
SERVER = FACTS["server"]
SITE = FACTS["site_url"].rstrip("/")
ENTRY_URL = SERVER["entry_url"]
INSTALLER_URL = SERVER["installer_url"]
INSTALL_COMMAND = SERVER["install_command"]
CSS_PATH = "/assets/server-assistant-v1.0-2026-11-13.css"
BOOK_PATH = urlsplit(SERVER["download_url"]).path
TITLE = "VPS 自建节点一键部署：科学上网 AI 自动运维助手 | Fanqiang Guide"
DESCRIPTION = "华润 Linux VPS 服务器助手：Cloudflare 固定域名、TLS、动态 IP 同步、厂商官方 API 自动对接、故障通知与链式 TCP 出口；PicoClaw 和 DeepSeek 先查 MCP 文档、修复后复查，配置保留并自动更新。"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


def write(public: Path, relative: str, payload: str | bytes) -> None:
    target = public / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    target.write_bytes(raw)
    target.with_name(target.name + ".gz").write_bytes(gzip.compress(raw, mtime=0))


def code(command: str) -> str:
    return '<pre><code class="language-bash">' + html.escape(command) + '</code></pre>'


def add_styles(raw: str) -> str:
    if CSS_PATH not in raw:
        raw = raw.replace("</head>", '<link rel="stylesheet" href="' + CSS_PATH + '"></head>', 1)
    return raw


def build_server_page(public: Path, page, server_source: Path) -> None:
    '''Use the shared page shell; the normal reader pass adds copy controls.'''
    body = r'''
<main class="wrap guide-main server-page" id="main">
<nav class="breadcrumb" aria-label="面包屑"><a href="/">首页</a><span aria-hidden="true"> / </span><span>服务器助手</span></nav>
<header class="server-hero"><p class="eyebrow">华润 / 服务器助手</p><h1>自己的服务器，<br><span>自带 AI 助手。</span></h1><p class="server-lead">已经有一台海外 VPS，想让手机和电脑都能用上？<br>在服务器安装一次，用自己的固定域名连接。IP 变动自动同步，证书、故障通知和已配置的出口交给本机工具与 AI 维护。</p><div class="server-actions"><a class="button button-primary" href="#prepare">开始准备 →</a><a class="button button-secondary" href="#install">已有域名、Key 和服务器，直接安装</a></div><p class="server-caption">{{RUNTIME}} + {{PROVIDER}} · 在你自己的 Linux 服务器上运行</p></header>
<section class="server-overview" id="vps-selection"><div><h2>购买 VPS 前核对这五项</h2>{{VPS_TABLE}}<p>还没有海外 VPS？国内三网直连且支持支付宝付款，可优先选择搬瓦工（BandwagonHost）CN2 GIA-E 机型并重装为 Debian 12 x64。</p><p><a class="button button-secondary" href="https://bandwagonhost.cloud/" target="_blank" rel="sponsored noopener noreferrer">打开搬瓦工官方选机入口 ↗</a> · <a href="/guides/vps-selection.html">查看搬瓦工购买避坑与换址依据 →</a></p></div></section>
<div class="server-overview"><div><span class="mini-label">准备这些就能开始</span><h2>自己的 VPS、域名与 Key。</h2><p>准备一台<strong>{{OS_LABEL}}</strong>，能够以 root 登录，且 80、443 端口可用。{{PRICE_SENTENCE}}</p><p>安装后，你会得到 VMess 连接信息和 <code>huarun</code> 管理命令。Cloudflare 全权限账户令牌与 API Key 在服务器终端里隐藏输入，网页无需填写。</p></div><ol class="server-route" aria-label="安装步骤"><li><a href="#prepare"><span>01</span>准备域名与 {{PROVIDER}}</a></li><li><a href="#connect"><span>02</span>连接自己的 VPS</a></li><li><a href="#install"><span>03</span>安装服务器助手</a></li><li><a href="#client"><span>04</span>导入手机或电脑</a></li><li><a href="#assistant"><span>05</span>让 AI 帮你维护</a></li></ol></div>
<section class="server-step" id="prepare" aria-labelledby="prepare-title"><div class="server-step-number" aria-hidden="true">01</div><div><p class="eyebrow">准备自己的域名与 KEY</p><h2 id="prepare-title">连接 Cloudflare，再准备 DeepSeek。</h2><p>将自己的域名接入 Cloudflare 并确认已激活。在账户的 <strong>Manage account → Account API tokens → Create Token</strong> 中选择 <strong>Full account and zone access</strong>，创建完整账户令牌；安装时自动识别 Account ID 与 Zone ID。准备要使用的完整域名，例如 <code>node.example.com</code>。</p><p><a class="text-link" href="https://dash.cloudflare.com/" target="_blank" rel="noopener noreferrer">打开 Cloudflare 账户 ↗</a></p><p>打开 {{PROVIDER}} 开放平台，登录后充值 {{PRICE_AMOUNT}} 元，再创建并保存自己的 API Key。充值 {{PRICE_AMOUNT}} 元，即可开始使用 AI 维护。</p><p><a class="button button-primary" href="{{API_URL}}" target="_blank" rel="noopener noreferrer">打开 {{PROVIDER}} 开放平台 ↗</a></p><p class="server-note">到第 3 步时，在自己的服务器终端隐藏输入完整 Cloudflare 令牌与 DeepSeek Key。终端隐藏输入内容，不显示星号也属于正常现象。</p></div></section>
<section class="server-step" id="connect" aria-labelledby="connect-title"><div class="server-step-number" aria-hidden="true">02</div><div><p class="eyebrow">连接自己的 VPS</p><h2 id="connect-title">打开终端，SSH 登录。</h2><p>Windows 使用终端或 PowerShell，macOS、Linux 使用终端。把下面的示例 IP 换成你的 VPS 公网 IP，再执行：</p>
<!--email_off-->
''' + code("ssh root@203.0.113.10") + r'''
<!--/email_off-->
<p>按提示完成 SSH 登录。看到服务器终端后，下面的安装命令都在这台 VPS 上运行。若你的服务器使用其他 SSH 端口，请按服务商提供的连接方式登录。</p><p class="server-note">本页不会连接你的服务器；SSH 密码、私钥和 {{PROVIDER}} Key 都在你自己的终端中使用。</p></div></section>
<section class="server-step" id="install" aria-labelledby="install-title"><div class="server-step-number" aria-hidden="true">03</div><div><p class="eyebrow">安装服务器助手</p><h2 id="install-title">复制命令，跟着终端完成安装。</h2><p>确认已经以 root 登录{{OS_LABEL}}。命令从 GitHub 官方仓库下载安装脚本，然后启动交互安装。</p>
''' + code(INSTALL_COMMAND) + r'''
<ol class="server-checklist"><li>输入你的 {{PROVIDER}} API Key，安装器会先验证是否可用。</li><li>隐藏输入 Cloudflare 的 Full account and zone access 账户令牌，输入固定域名，自动识别并验证 Account ID 与 Zone ID。</li><li>安装器通过 DNS-01 配置有效 TLS、证书续期和动态 IP 同步。</li><li>等待安装完成，保存终端输出的 VMess 连接信息。</li></ol><p>安装内容包括固定域名、TLS、动态 IP 维护、代理服务，以及内置 {{RUNTIME}} AI 助手。当前安装版本为 {{RUNTIME}} v{{RUNTIME_VERSION}}，默认使用 {{PROVIDER}} 的 <code>{{MODEL}}</code> 模型。</p><details class="server-details"><summary>终端提示找不到 curl？</summary><p>先安装 curl 和证书，再重新执行上面的安装命令：</p>
''' + code("apt-get update && apt-get install -y curl ca-certificates") + r'''
</details><p class="server-note">如果安装中途报错，先保留错误信息，检查提示对应的端口、域名或 Key。已有业务或旧配置的服务器，请先备份并确认兼容性。</p><a class="text-link" href="https://github.com/JasperYubo/Fanqiang-Guide/blob/main/apps/server/install.sh" target="_blank" rel="noopener noreferrer">在 GitHub 查看安装脚本 ↗</a></div></section>
<section class="server-step" id="client" aria-labelledby="client-title"><div class="server-step-number" aria-hidden="true">04</div><div><p class="eyebrow">导入手机或电脑</p><h2 id="client-title">把连接信息，带到你的设备上。</h2><p>安装结束后复制 VMess 链接，在设备上的客户端选择“从剪贴板导入”或对应的导入功能。之后可随时在服务器查看：</p>
''' + code("huarun info") + r'''
<div class="server-client-grid"><a href="/guides/client-downloads.html"><strong>Windows</strong><span>v2rayN · 查看下载入口 →</span></a><a href="/guides/client-downloads.html"><strong>Android</strong><span>v2rayNG · 查看下载入口 →</span></a><a href="/guides/shadowrocket-platforms.html"><strong>iPhone / iPad</strong><span>Shadowrocket · 查看使用指南 →</span></a><a href="/guides/client-downloads.html"><strong>macOS / Linux</strong><span>选择支持 VMess 的客户端 →</span></a></div><p>导入后启动客户端，实际打开要访问的网站验证。服务器服务正常与手机、电脑实际连通，需要分别检查。</p><p class="server-note">默认使用域名白名单：进入此通道的非白名单目标会被阻止。若要增加目标域名，可以在下一步让 AI 帮你检查和添加。</p></div></section>
<section class="server-step" id="assistant" aria-labelledby="assistant-title"><div class="server-step-number" aria-hidden="true">05</div><div><p class="eyebrow">让 AI 帮你维护</p><h2 id="assistant-title">有问题，直接在服务器里问。</h2><p>重新 SSH 登录你的 VPS，打开内置 AI 助手：</p>
''' + code(SERVER["assistant"]["command"]) + r'''
<div class="server-examples" role="group" aria-label="可以问助手的问题"><p>“手机连不上，帮我检查服务和证书。”</p><p>“把连接信息再给我看一下。”</p><p>“检查 example.com 能否访问，需要的话加入白名单。”</p><p>“证书还有多少天到期？”</p></div><p>{{KNOWLEDGE_SENTENCE}}AI 会结合这台服务器的真实检查结果定位问题，修复后报告复查结果和资料来源。对话与搜索会使用你的 {{PROVIDER}} API 余额。</p><details class="server-details"><summary>查看状态、诊断和修复命令</summary><p>这些命令在 SSH 终端直接运行。先查看状态与诊断结果，再按提示决定是否修复。</p>
''' + code("huarun status\nhuarun doctor\nhuarun fix") + r'''
</details></div></section>
<section class="server-step" id="network" aria-labelledby="network-title"><div class="server-step-number" aria-hidden="true">↔</div><div><p class="eyebrow">域名与故障维护</p><h2 id="network-title">IP 会变，连接仍用同一个域名。</h2><p>{{NETWORK_SENTENCE}}</p><p>{{NETWORK_PROXY_SENTENCE}}</p><p>在自己的 SSH 终端运行 <code>huarun network setup</code> 配置 Telegram Bot Token 与 Chat ID，然后用 <code>huarun network notify-test</code> 测试并确认收件。用 <code>huarun network status</code> 查看状态，<code>huarun network check</code> 立即检查。证书状态用 <code>huarun doctor --json</code> 核对；<code>huarun egress probe</code> 验证完整节点的 TLS 与访问通路。</p><p>未配置通知会明确显示 <code>not_configured</code>；发送失败会保留队列重试。自动换 IP 需要所选厂商的本机配置、分配与必要的短暂中断授权、预算，以及独立地区探针证据；未知厂商先查官方文档并自动生成、校验适配，验证通过再启用；自动配置就绪不等于故障成立或恢复成功，缺凭据或文档不可达会说明具体条件。</p><p>新安装在 <code>huarun network setup</code> 选择自动发现；已有用户只需在 SSH 终端运行 <code>huarun network provider-setup</code>，补充厂商名、可选官网和已有凭据，保存后自动发现。原 Cloudflare 令牌、域名和节点保留，不用重装。可以告诉助手：“判断能否自动换 IP；不能自动时带我按官方步骤处理。”用 <code>huarun network provider-status</code> 查看结果，<code>huarun network provider-discover</code> 立即发现。现成四家适配器只是快速路径，不需要你自己写接口。</p><p>{{ASSISTED_RECOVERY_SENTENCE}}</p><p>你也可在 SSH 终端运行 <code>{{CONFIRM_IP_COMMAND}}</code>，把 PUBLIC_IPV4 换成厂商实际分配给本机的新地址。未完成事务先恢复；达到每日次数上限时等待，不能通过人工操作绕过。DNS 暂时失败会保留已验证的新静态地址自动重试，再核对实际客户端。</p><p class="server-note">本机超时不会直接判定“被墙”。动态 IP 同步识别 VPS 入站地址，区分 Cloudflare CDN 和链式出口；DNS 更新后仍要核对缓存与实际连通。真实云 API 换 IP 的实测范围见<a href="/api/agent/books/server">本版工程书元数据</a>。</p></div></section>
<section class="server-step" id="egress" aria-labelledby="egress-title"><div class="server-step-number" aria-hidden="true">⇢</div><div><p class="eyebrow">已有家宽等出口</p><h2 id="egress-title">把自己的出口代理，接到服务器后面。</h2><p>{{EGRESS_SENTENCE}}</p><p>先准备你自己的出口服务，在 SSH 终端运行 <code>huarun egress setup home</code> 保存带名称的 profile。之后可以告诉助手：“切换到 home 出口，并复查出口 IP。”或使用 <code>huarun egress use home</code>。</p><p><code>huarun egress status</code> 查看配置，<code>huarun egress probe</code> 检查实际出口。支持 SOCKS5 与 HTTP CONNECT 的 TCP 通路，家宽服务由你自行准备。</p><p class="server-note">链式出口不改变 VPS 入站域名，也不放开白名单；出口失效时保持所选路由。需要直连时，明确告诉助手或运行 <code>huarun egress direct</code>。</p></div></section>
<section class="server-step" id="upgrade" aria-labelledby="upgrade-title"><div class="server-step-number" aria-hidden="true">↻</div><div><p class="eyebrow">自动维护</p><h2 id="upgrade-title">启用一次，以后自动更新。</h2><p>{{AUTOMATIC_UPDATE_SENTENCE}}</p><p>旧版 1.0 / 1.1 没有自动更新程序，需要你 SSH 登录原来的 VPS，执行一次下面的命令；新安装已经默认开启，无需重复执行：</p>
''' + code(SERVER["upgrade_command"]) + r'''
<p>更新内置助手和 <code>huarun</code> 管理命令，并启用 VPS 本机定时更新。保留原节点配置、连接信息、白名单、DeepSeek Key 和聊天记忆，不重装网络，也不重启 Xray 或 Nginx。</p><p>每 6 小时检查，开机 10 分钟后检查，另有最多 30 分钟随机错峰。只安装 GitHub 已正式发布且主站与 .io 页面一致的版本；升级前备份，失败回滚，聊天或管理操作正在使用时延期。</p><p>旧节点接入自有 Cloudflare 域名时，单独执行 <code>huarun network setup</code>：先申请新证书，再迁移域名并验收，失败恢复原配置，保留 UUID、WebSocket 路径、白名单和 Key。成功后重新导入 <code>huarun info</code> 给出的连接。普通版本更新不会替你迁移域名。</p><p>查看自动更新的真实状态：</p>
''' + code(SERVER["automatic_updates"]["commands"]["status"]) + r'''
<details class="server-details"><summary>管理员：立即检查、暂停或恢复</summary><p>下面三条命令分别用于立即检查、暂停和恢复；由你在 SSH 终端按需要执行。内置 Agent 只允许查询状态，不能改动更新设置。</p>
''' + code("huarun auto-update check\nhuarun auto-update disable\nhuarun auto-update enable") + r'''
</details><p class="server-note">旧版没有中央控制通道，网页不能直接替它开启。完成一次迁移后，后续更新由 VPS 自己处理，不依赖你的电脑开机。</p></div></section>
<section class="server-mcp" id="mcp" aria-labelledby="mcp-title"><p class="eyebrow">也可以交给你常用的 AI</p><h2 id="mcp-title">MCP 接入，也是同一条安装路径。</h2><p>如果你的 AI 客户端支持 MCP，可连接华润 MCP，获取服务器助手的准备条件、安装步骤与工程书，再由你授权的 AI 带着操作自己的 VPS。</p>
''' + code(FACTS["mcp_url"]) + r'''
<p>告诉 AI：“帮我在自己的 VPS 安装华润服务器助手。”服务器助手入口与本页一致；已有设备配置继续使用原来的设备配置流程。</p><p class="server-note">华润公共 MCP 提供安装说明，不代管你的服务器登录信息。Key 仍在自己的服务器终端配置。</p><details class="server-details"><summary>查看 MCP 的对应入口</summary><dl class="server-mcp-contract"><dt>安装工具</dt><dd><code>{{SERVER_TOOL}}</code></dd><dt>安装提示</dt><dd><code>{{SERVER_PROMPT}}</code></dd><dt>工程书资源</dt><dd><code>{{SERVER_RESOURCE}}</code></dd></dl></details><div class="server-actions"><a class="button button-secondary" href="/ai/#device-setup">查看 MCP 接入说明</a><a class="text-link" href="''' + BOOK_PATH + r'''" download>下载服务器助手工程书 →</a></div></section>
</main>
'''
    values = {
        "PRICE_SENTENCE": FACTS["price_sentence"], "KNOWLEDGE_SENTENCE": FACTS["knowledge_sentence"],
        "NETWORK_SENTENCE": FACTS["network_sentence"], "ASSISTED_RECOVERY_SENTENCE": FACTS["assisted_recovery_sentence"], "CONFIRM_IP_COMMAND": FACTS["confirm_ip_command"], "NETWORK_PROXY_SENTENCE": FACTS["network_proxy_sentence"], "EGRESS_SENTENCE": FACTS["egress_sentence"],
        "AUTOMATIC_UPDATE_SENTENCE": FACTS["automatic_update_sentence"], "OS_LABEL": FACTS["os_label"],
        "API_URL": SERVER["api_url"], "RUNTIME": SERVER["assistant"]["runtime"],
        "PROVIDER": SERVER["assistant"]["provider"],
        "RUNTIME_VERSION": SERVER["assistant"]["runtime_version"],
        "MODEL": SERVER["assistant"]["model"],
        "SERVER_ENTRY_URL": ENTRY_URL, "INSTALL_COMMAND": INSTALL_COMMAND, "UPGRADE_COMMAND": SERVER["upgrade_command"],
        "INSTALLER_URL": INSTALLER_URL, "MCP_URL": FACTS["mcp_url"],
        "CHAT_COMMAND": SERVER["assistant"]["command"], "SERVER_BOOK_URL": SERVER["download_url"],
        "PRICE_AMOUNT": str(SERVER["recommended_api_balance"]["amount"]),
        "SERVER_TOOL": SERVER["tool"], "SERVER_PROMPT": SERVER["prompt"],
        "SERVER_RESOURCE": SERVER["resource_uri"],
    }
    body = body.replace("{{VPS_TABLE}}", render_checklist(FACTS["vps_checklist"]))
    for name, value in values.items():
        body = body.replace("{{" + name + "}}", html.escape(value, quote=True))
    schemas = [
        {"@type": "SoftwareApplication", "@id": ENTRY_URL + "#software", "name": "华润服务器助手 Fanqiang Guide",
         "url": ENTRY_URL, "applicationCategory": "DeveloperApplication", "operatingSystem": "Debian 12 Linux",
         "softwareVersion": SERVER["assistant"]["version"], "description": DESCRIPTION,
         "downloadUrl": INSTALLER_URL, "isAccessibleForFree": True,
         "license": "https://github.com/JasperYubo/Fanqiang-Guide/blob/main/LICENSE"},
        {"@type": "WebPage", "@id": ENTRY_URL + "#webpage", "url": ENTRY_URL,
         "name": TITLE, "description": DESCRIPTION, "inLanguage": "zh-CN"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "服务器助手", "item": ENTRY_URL}]},
    ]
    write(public, "server/index.html", add_styles(page(TITLE, DESCRIPTION, "/server/", body, schemas, md="/server/index.md")))
    markdown = (Path(__file__).resolve().parent / "content/server-assistant.md").read_text(encoding="utf-8")
    markdown = markdown.replace("{{VPS_TABLE}}", markdown_checklist(FACTS["vps_checklist"]))
    for name, value in values.items():
        markdown = markdown.replace("{{" + name + "}}", value)
    if re.search(r"\{\{[A-Z_]+\}\}", markdown):
        raise ValueError("Unexpanded server Markdown fact")
    write(public, "server/index.md", markdown)
    retired_installer = public / "server/install.sh"
    for candidate in (retired_installer, retired_installer.with_name("install.sh.gz")):
        if candidate.exists():
            candidate.unlink()
    write(public, "data/product-contract.json", json.dumps(public_contract(), ensure_ascii=False, indent=2) + "\n")
    asset = Path(__file__).resolve().parent / "content" / Path(CSS_PATH).name
    write(public, CSS_PATH.lstrip("/"), asset.read_bytes())


def add_server_discovery(public: Path) -> None:
    '''Run after the existing homepage layout pass, preserving its chat flow.'''
    home = public / "index.html"
    raw = home.read_text(encoding="utf-8")
    if 'id="server-home"' not in raw:
        marker = '<aside class="start-card wrap"'
        if marker not in raw:
            raise RuntimeError("Homepage start-card marker missing; cannot place the server entry.")
        card = (
            '<section class="wrap server-home" id="server-home" aria-labelledby="server-home-title">'
            '<div><p class="eyebrow">华润 / 服务器助手</p><h2 id="server-home-title">自己的服务器，自带 AI 助手。</h2>'
            '<p>已经有一台 VPS？准备自有 Cloudflare 域名和 DeepSeek Key，安装固定域名与 TLS。动态 IP、故障通知和已有出口由本机工具与 AI 维护。</p></div>'
            '<div class="server-home-action"><a class="button button-primary" href="/server/">开始安装服务器助手 →</a>'
            f'<span>{html.escape(FACTS["os_label"])} · {html.escape(SERVER["assistant"]["runtime"])} + {html.escape(SERVER["assistant"]["provider"])}</span></div></section>'
        )
        raw = raw.replace(marker, card + marker, 1)
    hero_link = '<a class="button button-secondary" href="/server/">安装服务器助手 →</a>'
    if hero_link not in raw:
        raw, count = re.subn(r'(<div class="hero-actions">)', lambda match: match[0] + hero_link, raw, count=1)
        if count != 1:
            raise RuntimeError("Homepage hero actions missing; cannot place installation shortcut.")
    write(public, "index.html", add_styles(raw))

    description = "- [华润服务器助手](" + ENTRY_URL + ")：Cloudflare 固定域名与 DeepSeek Key → SSH 安装 TLS → 导入客户端 → 动态 IP、通知与链式出口维护。"
    for name in ("index.md", "llms.txt", "ai/index.md", "llms-full.txt"):
        target = public / name
        if target.exists():
            previous = target.read_text(encoding="utf-8")
            if ENTRY_URL not in previous:
                write(public, name, previous.rstrip() + "\n\n" + description + "\n")
    # The text negotiation/AI reading surface receives the same public facts.
    book_rows = "\n".join(
        "| [" + book["display_title"] + "](" + book["download_url"] + ") | " + book["version"] +
        " | " + book["resource_uri"] + " | " + (book["prompt"] or "直接读取资源") + " |"
        for book in FACTS["books"])
    fence = chr(96) * 3
    markdown_facts = (
        "<!-- product-facts:start -->\n## 配置工程书与服务器助手\n\n"
        "公共 MCP：" + FACTS["mcp_url"] + "。共有 " + str(FACTS["book_count"]) +
        " 本配置工程书，按目标选择手机电脑、梅林路由器、自己的 VPS 安装或服务器排障流程。\n\n"
        "| 工程书 | 版本 | 资源 | 提示 |\n| --- | --- | --- | --- |\n" + book_rows + "\n\n"
        "[服务器助手安装入口](" + ENTRY_URL + ") · [GitHub 项目页](" + FACTS["pages_url"] + ")\n\n"
        + FACTS["price_sentence"] + "准备 " + FACTS["os_label"] + "，SSH 登录自己的 VPS 后安装。\n\n"
        + fence + "bash\n" + INSTALL_COMMAND + "\n" + fence + "\n\n"
        "安装脚本：" + INSTALLER_URL + "。API 平台：" + SERVER["api_url"] + "。\n\n"
        "内置 " + SERVER["assistant"]["runtime"] + " v" + SERVER["assistant"]["runtime_version"] +
        "，默认模型 " + SERVER["assistant"]["model"] + "，对话命令 " + SERVER["assistant"]["command"] + "。\n\n"
        + FACTS["knowledge_sentence"] + "\n\n"
        + FACTS["network_sentence"] + "\n\n"
        + FACTS["network_proxy_sentence"] + "\n\n"
        + FACTS["egress_sentence"] + "\n\n"
        + FACTS["automatic_update_sentence"] + "[一次启用自动更新](" + ENTRY_URL + "#upgrade)。\n\n"
        "安装工具：" + SERVER["tool"] + "；提示：" + SERVER["prompt"] +
        "；资源：" + SERVER["resource_uri"] + "。Key 在自己的服务器终端配置，公共 MCP 提供只读说明。\n"
        "<!-- product-facts:end -->")
    for name in ("ai/index.md", "llms-full.txt"):
        target = public / name
        if target.exists():
            previous = target.read_text(encoding="utf-8")
            previous = re.sub(r"\n*<!-- product-facts:start -->.*?<!-- product-facts:end -->\n*", "", previous, flags=re.S)
            write(public, name, previous.rstrip() + "\n\n" + markdown_facts + "\n")
    catalog_path = public / ".well-known/ai-catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    identifier = "urn:air:fanqiang.guide:resource:server-setup"
    catalog["entries"] = [e for e in catalog["entries"] if e.get("identifier") != identifier] + [
        {"identifier": identifier, "displayName": "华润服务器助手", "type": "text/html", "url": ENTRY_URL}
    ]
    write(public, ".well-known/ai-catalog.json", json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    ET.register_namespace("", NS)
    sitemap = ET.fromstring((public / "sitemap.xml").read_text(encoding="utf-8"))
    for node in list(sitemap):
        location = node.find("{" + NS + "}loc")
        if location is not None and location.text in (ENTRY_URL, ENTRY_URL + "index.html"):
            sitemap.remove(node)
    node = ET.SubElement(sitemap, "{" + NS + "}url")
    ET.SubElement(node, "{" + NS + "}loc").text = ENTRY_URL
    ET.SubElement(node, "{" + NS + "}lastmod").text = "2026-11-18"
    write(public, "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(sitemap, encoding="unicode"))
