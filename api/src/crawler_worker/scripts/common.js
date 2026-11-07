(async () => {
  
  const MAX = 5000;
  const SKIP = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "SVG", "TEMPLATE", "HEAD"]);
  const TRACKING = new Set(["gclid", "fbclid", "msclkid", "mc_cid", "mc_eid", "igshid", "ref", "_hsenc", "_hsmi"]);
  const host = location.hostname.replace(/^www\./, "").toLowerCase();
  const hiddenCache = new Map();
  const hidden = (el) => {
    if (!el || el === document.documentElement) return false;
    if (hiddenCache.has(el)) return hiddenCache.get(el);
    let out = false;
    if (el.getAttribute && el.getAttribute("aria-hidden") === "true") out = true;
    else {
      const cs = getComputedStyle(el);
      if (cs.display === "none" || cs.visibility === "hidden" || cs.opacity === "0") out = true;
      else {
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) out = true;
        else out = hidden(el.parentElement);
      }
    }
    hiddenCache.set(el, out);
    return out;
  };
  const skipped = (el) => !el || SKIP.has(el.tagName) || el.closest("script,style,noscript,svg,template");
  const words = (s) => (s || "").trim().split(/\s+/).filter(Boolean).length;
  const abs = (href) => {
    try {
      const u = new URL(href, location.href);
      if (u.protocol !== "http:" && u.protocol !== "https:") return null;
      u.hash = "";
      if (u.pathname.length > 1 && u.pathname.endsWith("/")) u.pathname = u.pathname.slice(0, -1);
      return u.toString();
    } catch { return null; }
  };
  const norm = (href) => {
    try {
      const u = new URL(href, location.href);
      if (u.protocol !== "http:" && u.protocol !== "https:") return null;
      u.hash = "";
      u.hostname = u.hostname.toLowerCase();
      for (const key of [...u.searchParams.keys()]) {
        if (key.startsWith("utm_") || TRACKING.has(key)) u.searchParams.delete(key);
      }
      u.searchParams.sort();
      if (u.pathname.length > 1 && u.pathname.endsWith("/")) u.pathname = u.pathname.slice(0, -1);
      return u.toString();
    } catch { return null; }
  };
  const same = (u) => { try { return new URL(u).hostname.replace(/^www\./, "").toLowerCase() === host; } catch { return false; } };
  const visibleTextNodes = () => {
    const out = [];
    const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
    let node, scanned = 0;
    while ((node = walker.nextNode()) && scanned < MAX) {
      scanned++;
      const el = node.parentElement;
      if (skipped(el)) continue;
      const text = node.textContent.trim();
      if (!text) continue;
      out.push({ el, text, visible: !hidden(el) });
    }
    return out;
  };

  const vw = window.innerWidth, vh = window.innerHeight;
  const nodes = visibleTextNodes();
  let visibleWordCount = 0;
  const bodyText = [];
  for (const n of nodes) if (n.visible) { visibleWordCount += words(n.text); bodyText.push(n.text); }

  const h1s = Array.from(document.querySelectorAll("h1")).map((h) => h.textContent.trim());
  const SOFT404 = /\b(404|not found|page (doesn't|does not|cannot be) (exist|found)|no longer available|oops)\b/i;
  const soft404Signal = SOFT404.test(document.title || "") || h1s.some((t) => SOFT404.test(t));

  let serviceWorker = false;
  try {
    const regs = navigator.serviceWorker ? await Promise.race([navigator.serviceWorker.getRegistrations(), new Promise((r) => setTimeout(() => r([]), 1000))]) : [];
    serviceWorker = (regs || []).length > 0;
  } catch {}

  const anchors = Array.from(document.querySelectorAll("a")).slice(0, MAX);
  const internal = new Set();
  const external = new Set();
  let hashbangLinks = 0, danglingFragmentLinks = 0;
  const ownPath = location.pathname.replace(/\/$/, "") + location.search;
  for (const a of anchors) {
    const raw = a.getAttribute("href");
    if (!raw) continue;
    let u;
    try { u = new URL(raw, location.href); } catch { continue; }
    if (u.protocol !== "http:" && u.protocol !== "https:") continue;
    if (same(u.href)) {
      if (raw.includes("#!")) hashbangLinks++;
      const n = norm(u.href);
      if (n) internal.add(n);
      const path = u.pathname.replace(/\/$/, "") + u.search;
      if (u.hash && u.hash.length > 1 && path === ownPath) {
        let id = "";
        try { id = decodeURIComponent(u.hash.slice(1)); } catch { id = u.hash.slice(1); }
        if (id && !document.getElementById(id) && !document.querySelector('[name="' + CSS.escape(id) + '"]')) danglingFragmentLinks++;
      }
    } else {
      external.add(u.hostname.toLowerCase());
    }
  }

  const NAV_CODE = /location\.(href|assign|replace)|router\.(push|navigate)|history\.pushState/;
  const inNav = (el) => !!el.closest("nav,header,footer,[role=navigation]");
  let uncrawlableAnchors = 0, uncrawlableNavAnchors = 0;
  const uncrawlableSamples = [];
  const flag = (el, href) => {
    uncrawlableAnchors++;
    if (inNav(el)) uncrawlableNavAnchors++;
    if (uncrawlableSamples.length < 10) uncrawlableSamples.push({ tag: el.tagName.toLowerCase(), href: href ?? null, text: (el.textContent || "").trim().slice(0, 80) });
  };
  for (const a of anchors) {
    const raw = a.getAttribute("href");
    if (raw === null) {
      if (a.hasAttribute("id")) continue;
      if (a.hasAttribute("onclick") || a.hasAttribute("role")) flag(a, null);
      continue;
    }
    const t = raw.trim();
    if (/^(mailto|tel):/i.test(t)) continue;
    if (t === "" || t === "#" || /^javascript:/i.test(t) || /^file:/i.test(t)) flag(a, t);
  }
  for (const el of Array.from(document.querySelectorAll("[role=link]:not(a)")).slice(0, MAX)) flag(el, null);
  for (const el of Array.from(document.querySelectorAll("[onclick]:not(a)")).slice(0, MAX)) {
    if (NAV_CODE.test(el.getAttribute("onclick") || "")) flag(el, null);
  }
  const metaFragment = !!document.querySelector('meta[name="fragment"]');

  const LOAD_MORE = /^(load|show|view|see) more/i;
  let loadMoreControl = false;
  for (const el of Array.from(document.querySelectorAll("button, a, [role=button]")).slice(0, MAX)) {
    if (hidden(el) || el.closest("form")) continue;
    if (LOAD_MORE.test((el.textContent || "").trim())) { loadMoreControl = true; break; }
  }
  const PAGINATION = /[?&]page=\d+|\/page\/\d+/;
  const paginationLinks = !!document.querySelector('link[rel="next"]') ||
    anchors.some((a) => PAGINATION.test(a.getAttribute("href") || ""));

  const images = [];
  let imagesWithoutSrc = 0, imagesWithoutSrcAboveFold = 0;
  for (const img of Array.from(document.querySelectorAll("img")).slice(0, MAX)) {
    const r = img.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const srcAttr = img.getAttribute("src");
    const lazy = img.dataset.src || img.dataset.lazy || img.dataset.original;
    const broken = !srcAttr || (srcAttr.startsWith("data:") && img.naturalWidth <= 1) || (lazy && !img.currentSrc);
    if (broken) {
      imagesWithoutSrc++;
      if (r.top < vh) imagesWithoutSrcAboveFold++;
    }
    if (images.length < 100) {
      const src = abs(img.currentSrc || srcAttr || lazy || "");
      if (src) {
        const entry = { src };
        if (img.hasAttribute("alt")) entry.alt = (img.getAttribute("alt") || "").trim();
        images.push(entry);
      }
    }
  }

  let shadowDomWords = 0, scannedHosts = 0;
  const all = document.querySelectorAll("*");
  for (let i = 0; i < all.length && scannedHosts < MAX; i++) {
    const el = all[i];
    if (!el.shadowRoot) continue;
    scannedHosts++;
    let slotted = 0;
    for (const child of el.children) if (child.assignedSlot) slotted += words(child.textContent);
    shadowDomWords += Math.max(0, words(el.shadowRoot.textContent) - slotted);
  }

  const PLUGIN_TYPE = /application\/x-(shockwave-flash|silverlight|java)/i;
  const PLUGIN_SRC = /\.(swf|flv|class|xap)(\?|$)/i;
  let pluginContent = 0;
  for (const el of document.querySelectorAll("embed, object, applet")) {
    const type = el.getAttribute("type") || "";
    const src = el.getAttribute("src") || el.getAttribute("data") || "";
    if (PLUGIN_TYPE.test(type) || PLUGIN_SRC.test(src)) pluginContent++;
  }

  const head = document.head || document.documentElement;
  const titleCount = head.querySelectorAll("title").length;
  const descriptionCount = document.querySelectorAll('meta[name="description"]').length;
  const canonicalHrefs = Array.from(document.querySelectorAll('link[rel="canonical"]')).map((l) => abs(l.getAttribute("href") || "") || (l.getAttribute("href") || "")).slice(0, 10);
  const canonicalCount = document.querySelectorAll('link[rel="canonical"]').length;
  const robotsMetaContents = Array.from(document.querySelectorAll('meta[name="robots"], meta[name="googlebot"]')).map((m) => (m.getAttribute("content") || "").trim()).slice(0, 10);

  const sorted = (v) => {
    if (Array.isArray(v)) return v.map(sorted);
    if (v && typeof v === "object") { const o = {}; for (const k of Object.keys(v).sort()) o[k] = sorted(v[k]); return o; }
    return v;
  };
  const flatten = (v, depth = 0) => {
    if (depth > 3 || !v || typeof v !== "object") return [];
    if (Array.isArray(v)) return v.flatMap((x) => flatten(x, depth + 1));
    const g = v["@graph"];
    return g ? [v, ...flatten(g, depth + 1)] : [v];
  };
  const blocks = Array.from(document.querySelectorAll('script[type="application/ld+json"]'));
  let schemaInvalidBlocks = 0;
  const schemaNodes = [];
  for (const b of blocks) {
    let parsed;
    try { parsed = JSON.parse(b.textContent || ""); } catch { schemaInvalidBlocks++; continue; }
    for (const node of flatten(parsed)) {
      const t = node["@type"];
      const types = typeof t === "string" ? [t] : Array.isArray(t) ? t.map(String) : [];
      if (!types.length || schemaNodes.length >= 60) continue;
      let json = "";
      try { json = JSON.stringify(sorted(node)).slice(0, 20000); } catch { continue; }
      schemaNodes.push({ type: types.join("|"), json });
    }
  }

  const hreflang = {};
  let hreflangInvalid = 0;
  for (const l of document.querySelectorAll('link[rel="alternate"][hreflang]')) {
    const k = (l.getAttribute("hreflang") || "").trim();
    const href = l.getAttribute("href") || "";
    if (!k) continue;
    hreflang[k] = abs(href) || href;
    const lang = k.split("-")[0].toLowerCase();
    const okLang = k.toLowerCase() === "x-default" || /^[a-z]{2,3}$/.test(lang);
    if (!/^https?:/i.test(abs(href) || href) || !okLang) hreflangInvalid++;
  }

  const socialMetaCount = document.querySelectorAll('meta[property^="og:"], meta[name^="twitter:"]').length;
  const nosnippetCount = document.querySelectorAll("[data-nosnippet]").length;
  const TOKEN = /\{\{[^}]+\}\}|\[\[[^\]]+\]\]/g;
  const desc = document.querySelector('meta[name="description"]')?.getAttribute("content") || "";
  const headText = [document.title || "", desc, ...h1s].join("\n");
  const templateTokensHead = (headText.match(TOKEN) || []).length;
  const templateTokensBody = (bodyText.join("\n").match(TOKEN) || []).length;
  const viewportMeta = document.querySelector('meta[name="viewport"]')?.getAttribute("content") ?? null;

  let overlayCoverage = 0, overlaySample = null;
  const area = vw * vh;
  const center = document.elementFromPoint(Math.floor(vw / 2), Math.floor(vh / 2));
  for (let i = 0; i < all.length && i < MAX * 2; i++) {
    const el = all[i];
    const cs = getComputedStyle(el);
    if (!(cs.position === "fixed" || cs.position === "sticky" || cs.position === "absolute")) continue;
    if (cs.visibility === "hidden" || parseFloat(cs.opacity) <= 0.05) continue;
    const r = el.getBoundingClientRect();
    const ix = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0));
    const iy = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
    const cover = area > 0 ? (ix * iy) / area : 0;
    if (cover < 0.5) continue;
    if (!center || !(el === center || el.contains(center))) continue;
    if (words(el.textContent) < 15) continue;
    if (cover > overlayCoverage) {
      overlayCoverage = Math.round(cover * 100) / 100;
      overlaySample = (el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).slice(0, 2).join(".") : "") + " " + (el.textContent || "").trim().slice(0, 100)).slice(0, 200);
    }
  }

  return {
    visibleWordCount, soft404Signal, serviceWorker,
    internalLinkUrls: [...internal].slice(0, 500),
    externalLinkHosts: [...external].slice(0, 100),
    uncrawlableAnchors, uncrawlableNavAnchors, uncrawlableSamples,
    hashbangLinks, metaFragment, danglingFragmentLinks, loadMoreControl, paginationLinks,
    images, imagesWithoutSrc, imagesWithoutSrcAboveFold, shadowDomWords, pluginContent,
    titleCount, descriptionCount, canonicalCount, canonicalHrefs, robotsMetaContents,
    schemaBlocks: blocks.length, schemaInvalidBlocks, schemaNodes,
    hreflang, hreflangInvalid, socialMetaCount, nosnippetCount,
    templateTokensHead, templateTokensBody, viewportMeta, overlayCoverage, overlaySample,
  };
})()
