(() => {
  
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

  const vw = window.innerWidth;
  let hiddenWordCount = 0, textChars = 0, smallChars = 0;
  for (const n of visibleTextNodes()) {
    if (!n.visible) { hiddenWordCount += words(n.text); continue; }
    const len = n.text.length;
    textChars += len;
    const size = parseFloat(getComputedStyle(n.el).fontSize);
    if (Number.isFinite(size) && size < 12) smallChars += len;
  }
  let hiddenInternalLinks = 0;
  for (const a of Array.from(document.querySelectorAll("a[href]")).slice(0, MAX)) {
    let u;
    try { u = new URL(a.getAttribute("href"), location.href); } catch { continue; }
    if (!same(u.href)) continue;
    if (hidden(a)) hiddenInternalLinks++;
  }
  const targets = Array.from(document.querySelectorAll("a, button, [role=button], input[type=submit]")).slice(0, MAX);
  const rects = [];
  for (const t of targets) {
    if (hidden(t)) continue;
    const r = t.getBoundingClientRect();
    rects.push({ x: r.left, y: r.top, w: r.width, h: r.height });
  }
  let smallTapTargets = 0;
  for (let i = 0; i < rects.length; i++) {
    const a = rects[i];
    if (a.w >= 48 && a.h >= 48) continue;
    let crowded = false;
    for (let j = 0; j < rects.length && !crowded; j++) {
      if (i === j) continue;
      const b = rects[j];
      const dx = Math.max(0, Math.max(a.x, b.x) - Math.min(a.x + a.w, b.x + b.w));
      const dy = Math.max(0, Math.max(a.y, b.y) - Math.min(a.y + a.h, b.y + b.h));
      if (dx < 8 && dy < 8) crowded = true;
    }
    if (crowded) smallTapTargets++;
  }
  const viewportOverflowPx = Math.max(0, document.documentElement.scrollWidth - vw);
  const smallTextRatio = textChars > 0 ? Math.round((smallChars / textChars) * 1000) / 1000 : 0;
  return { hiddenWordCount, hiddenInternalLinks, viewportOverflowPx, smallTapTargets, smallTextRatio, textChars };
})()
