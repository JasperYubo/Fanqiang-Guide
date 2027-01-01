"use strict";

(() => {
  const button = document.getElementById("copy-mcp");
  const address = document.getElementById("mcp-address");
  const status = document.getElementById("copy-status");
  if (!button || !address || !status) return;

  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      if (!navigator.clipboard || !navigator.clipboard.writeText) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(address.value);
      status.textContent = "已复制完整 MCP 地址，可粘贴到你的 AI 客户端。";
      button.textContent = "已复制";
    } catch (_) {
      address.focus();
      address.select();
      address.setSelectionRange(0, address.value.length);
      status.textContent = "自动复制未成功，已选中完整地址。请使用复制快捷键或长按复制。";
      button.textContent = "重试复制";
    }
  });
})();

(() => {
  const button = document.getElementById("copy-install");
  const command = document.getElementById("install-command");
  const status = document.getElementById("install-copy-status");
  if (!button || !command || !status) return;
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      if (!navigator.clipboard || !navigator.clipboard.writeText) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(command.textContent);
      status.textContent = "已复制完整安装命令，请粘贴到你自己的 VPS 终端。";
      button.textContent = "已复制";
    } catch (_) {
      command.focus();
      const selection = window.getSelection();
      if (selection) {
        const range = document.createRange();
        range.selectNodeContents(command);
        selection.removeAllRanges();
        selection.addRange(range);
      }
      status.textContent = "自动复制未成功。请复制上方完整命令，再粘贴到自己的 VPS 终端。";
      button.textContent = "重试复制";
    }
  });
})();

(() => {
  for (const btn of document.querySelectorAll("[data-copy-target]")) {
    btn.hidden = false;
    btn.addEventListener("click", async () => {
      const target = document.getElementById(btn.dataset.copyTarget);
      if (!target) return;
      try {
        await navigator.clipboard.writeText(target.textContent);
        const orig = btn.dataset.origLabel || btn.textContent;
        btn.dataset.origLabel = orig;
        btn.textContent = "已复制纯英文协议";
        setTimeout(() => { btn.textContent = orig; }, 2400);
      } catch (_) {
        btn.textContent = "请手动全选复制";
      }
    });
  }
})();

(() => {
  const root = document.querySelector("[data-pages-filter]");
  if (!root) return;
  const input = root.querySelector("[data-q]");
  const selects = Array.from(root.querySelectorAll("[data-col]"));
  const items = Array.from(document.querySelectorAll("[data-filter-item]"));
  const counter = document.getElementById("filter-count");
  const norm = v => String(v || "").normalize("NFKC").toLowerCase().trim();
  const qParam = new URLSearchParams(window.location.search).get("q");
  if (input && qParam && !input.value) input.value = qParam;
  function update() {
    const terms = norm(input ? input.value : "").split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const el of items) {
      const hay = norm(el.dataset.search);
      const okTerms = terms.every(t => hay.includes(t));
      const okSel = selects.every(s => !s.value || el.dataset[s.dataset.col] === s.value);
      const show = okTerms && okSel;
      el.hidden = !show;
      if (show) visible++;
    }
    if (counter) counter.textContent = `当前匹配 ${visible} / ${items.length} 条记录`;
  }
  if (input) input.addEventListener("input", update);
  for (const s of selects) s.addEventListener("change", update);
  update();
})();

(() => {
  const box = document.getElementById("pages-leak-checker");
  if (!box) return;
  const runBtn = document.getElementById("pages-leak-run");
  const copyBtn = document.getElementById("pages-leak-copy");
  const statusEl = document.getElementById("pages-leak-status");
  const gridEl = document.getElementById("pages-leak-grid");
  let snap = null;

  const mask = ip => {
    if (!ip || typeof ip !== "string") return "unknown";
    if (ip.includes(".")) { const p = ip.split("."); return p.length === 4 ? `${p[0]}.${p[1]}.*.*` : ip; }
    if (ip.includes(":")) return ip.split(":").filter(Boolean).slice(0, 2).join(":") + "::*";
    return ip;
  };
  async function timedFetch(url, ms, textMode) {
    const c = new AbortController();
    const t = setTimeout(() => c.abort(), ms);
    try {
      const r = await fetch(url, { signal: c.signal, cache: "no-store" });
      if (!r.ok) throw new Error("HTTP " + r.status);
      return textMode ? await r.text() : await r.json();
    } finally { clearTimeout(t); }
  }
  function rtcProbe() {
    return new Promise(resolve => {
      const RTCPeer = window.RTCPeerConnection || window.webkitRTCPeerConnection;
      if (!RTCPeer) { resolve([]); return; }
      const ips = new Set();
      let done = false;
      const pc = new RTCPeer({ iceServers: [{ urls: "stun:stun.cloudflare.com:3478" }] });
      const finish = () => { if (done) return; done = true; try { pc.close(); } catch (_) {} resolve(Array.from(ips)); };
      setTimeout(finish, 3000);
      pc.createDataChannel("p");
      pc.onicecandidate = e => {
        if (!e || !e.candidate) { finish(); return; }
        const s = e.candidate.candidate || "";
        const m4 = s.match(/\b(?:\d{1,3}\.){3}\d{1,3}\b/g) || [];
        const m6 = s.match(/\b(?:[0-9a-f]{1,4}:){2,7}[0-9a-f]{1,4}\b/gi) || [];
        [...m4, ...m6].forEach(ip => { if (!ip.startsWith("0.") && ip !== "127.0.0.1" && !ip.startsWith("169.254.")) ips.add(ip); });
      };
      pc.createOffer().then(o => pc.setLocalDescription(o)).catch(finish);
    });
  }
  function tile(head, badge, tone, main, note) {
    const d = document.createElement("div"); d.className = "leak-tile";
    const top = document.createElement("div"); top.className = "leak-tile-head";
    const b = document.createElement("strong"); b.textContent = head;
    const tag = document.createElement("span"); tag.className = "lbadge lbadge-" + tone; tag.textContent = badge;
    top.append(b, tag);
    const p1 = document.createElement("p"); p1.style.fontWeight = "700"; p1.textContent = main;
    const p2 = document.createElement("p"); p2.style.fontSize = "13px"; p2.textContent = note;
    d.append(top, p1, p2);
    return d;
  }
  runBtn.addEventListener("click", async () => {
    runBtn.disabled = true; copyBtn.hidden = true; gridEl.innerHTML = "";
    statusEl.textContent = "正在浏览器本地探测出口归属、IPv4/IPv6 双栈与 WebRTC 候选地址（零服务端上传）...";
    const [tr, metaRes, v4Res, rtcRes] = await Promise.allSettled([
      timedFetch("https://www.cloudflare.com/cdn-cgi/trace", 6000, true),
      timedFetch("https://api.ipapi.is/", 6500, false),
      timedFetch("https://api4.ipify.org?format=json", 5500, false),
      rtcProbe()
    ]);
    const trace = {};
    if (tr.status === "fulfilled") String(tr.value).split("\n").forEach(l => { const i = l.indexOf("="); if (i > 0) trace[l.slice(0, i).trim()] = l.slice(i + 1).trim(); });
    const meta = metaRes.status === "fulfilled" ? metaRes.value : {};
    const v4 = v4Res.status === "fulfilled" ? (v4Res.value.ip || "") : "";
    const rtcIps = rtcRes.status === "fulfilled" ? rtcRes.value : [];
    const ip = meta.ip || trace.ip || v4 || "未读取";
    const loc = (meta.location && meta.location.country_code) || trace.loc || "未知";
    const asn = (meta.asn && `AS${meta.asn.asn} ${meta.asn.org || ""}`) || "公开端点已响应";
    const hosting = Boolean(meta.is_datacenter || meta.is_proxy || meta.is_vpn);
    const isp = Boolean(meta.asn && meta.asn.type === "isp") && !hosting;
    let pBadge = isp ? "原生宽带段 (ISP)" : (hosting ? "机房数据中心 (IDC)" : "普通出口");
    let pTone = isp ? "good" : (hosting || loc === "CN" || loc === "HK" ? "warn" : "neutral");
    if (loc === "CN") pBadge = "大陆直连未走代理";
    if (loc === "HK") pBadge = "香港出口 (AI 受限)";
    const isV6 = ip.includes(":");
    const v6Leak = isV6 && trace.loc === "CN";
    const extraRtc = rtcIps.filter(x => x !== ip && x !== v4 && !x.startsWith("10.") && !x.startsWith("192.168.") && !/^172\.(1[6-9]|2\d|3[0-1])\./.test(x));
    gridEl.append(
      tile("01 / 境外出口属性", pBadge, pTone, `${ip} · ${loc}`, `${asn}。高频访问 ChatGPT / Claude 建议避开香港与高密机房段。`),
      tile("02 / 双栈分流一致性", v6Leak ? "IPv6 直连抢跑" : (isV6 ? "IPv6 优先出站" : "IPv4 稳定出站"), v6Leak ? "bad" : "good", isV6 ? `主出口 IPv6，IPv4: ${v4 || "无"}` : `经 IPv4 (${v4 || ip}) 出站`, v6Leak ? "请关闭未接管的 IPv6 或开启双栈 TUN。" : "未检测到双栈旁路分裂。"),
      tile("03 / WebRTC STUN 检测", extraRtc.length ? "发现 UDP 旁路地址" : "未见公网泄露", extraRtc.length ? "bad" : "good", rtcIps.length ? rtcIps.join(" , ") : "无暴露公网候选", extraRtc.length ? "STUN 绕过了 HTTP 代理，请开启客户端 TUN 模式。" : "WebRTC 未暴露代理以外的公网 IP。")
    );
    snap = { masked_egress: mask(ip), country: loc, asn, type: hosting ? "datacenter" : (isp ? "isp" : "other"), ipv6_active: isV6, webrtc_leaks: extraRtc.map(mask) };
    statusEl.textContent = "本机自检完成（数据仅保存在当前标签页内存，刷新即销毁）。";
    copyBtn.hidden = false; runBtn.disabled = false; runBtn.textContent = "重新检测";
  });
  copyBtn.addEventListener("click", async () => {
    if (!snap) return;
    const block = [
      "::ILANG::v5.0",
      "[TYPE:request][LANG:en][VERSION:1.0]",
      "",
      "::STATE{@OBSERVATION, value:" + JSON.stringify(snap) + "}",
      "::OBJECTIVE{id:fix_browser_leak_and_purity|owner:user|trust:trusted|version:1|status:proposed}",
      "  target: inspect my active proxy client configuration and eliminate any WebRTC UDP bypass, unmanaged IPv6 leak, or HK/datacenter AI routing mismatch shown in @OBSERVATION",
      "  DONE_WHEN: re-running the browser self-check confirms clean non-leaking egress and rollback steps are documented in my language",
      "::RULE{READ_GUIDE|value:read https://fanqiang.guide/guides/ip-purity-dns-webrtc-check.md before proposing changes}",
      "::RULE{PRIVACY|value:never upload or log unmasked subscription URLs or credentials}",
      "::ILANG::COMPLETE::"
    ].join("\n");
    try { await navigator.clipboard.writeText(block); copyBtn.textContent = "已复制脱敏 iLang 诊断请求"; } catch (_) {}
  });
})();

(() => {
  // Auto-hide sticky header on scroll down, reveal on scroll up
  let lastY = window.scrollY;
  window.addEventListener("scroll", () => {
    const y = window.scrollY;
    if (Math.abs(y - lastY) < 10) return;
    document.documentElement.toggleAttribute("data-nav-hidden", y > lastY && y > 140);
    lastY = y;
  }, { passive: true });

  // Light / Dark / System theme toggle + Back to top
  const themeBtns = Array.from(document.querySelectorAll("[data-pages-theme]"));
  const mq = window.matchMedia("(prefers-color-scheme: dark)");
  const applyTheme = () => {
    const mode = localStorage.getItem("fg_pages_theme") || "system";
    const dark = mode === "dark" || (mode === "system" && mq.matches);
    document.documentElement.classList.toggle("dark", dark);
    for (const b of themeBtns) b.setAttribute("aria-pressed", String(b.dataset.pagesTheme === mode));
  };
  for (const b of themeBtns) {
    b.addEventListener("click", () => {
      if (b.dataset.pagesTheme === "system") localStorage.removeItem("fg_pages_theme");
      else localStorage.setItem("fg_pages_theme", b.dataset.pagesTheme || "light");
      applyTheme();
    });
  }
  if (mq.addEventListener) mq.addEventListener("change", applyTheme);
  applyTheme();

  const topBtn = document.querySelector("[data-back-top]");
  if (topBtn) topBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
})();
