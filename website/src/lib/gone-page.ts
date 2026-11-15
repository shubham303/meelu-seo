import { site } from "@/lib/site";

const logo = `<svg width="34" height="24" viewBox="3.25 9.5 41.25 29" fill="none" aria-hidden="true"><circle cx="30" cy="24" r="14.5" fill="#4f46e5"/><circle cx="17" cy="24" r="11" fill="none" stroke="#0f172a" stroke-width="5.5"/></svg>`;

const styles = `
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;flex-direction:column;font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;color:#0f172a;background:#fff;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.wrap{width:100%;max-width:1200px;margin:0 auto;padding:0 16px}
header{border-bottom:1px solid #f1f5f9}
header .wrap{height:64px;display:flex;align-items:center;justify-content:space-between;gap:8px}
.brand{display:inline-flex;align-items:center;gap:8px;font-size:20px;font-weight:800;letter-spacing:-.02em}
nav{display:flex;align-items:center;gap:4px;font-size:14px;color:#475569}
nav a{padding:8px 10px;border-radius:8px;white-space:nowrap}
@media(max-width:480px){nav a.wide{display:none}}
nav a:hover{background:#f1f5f9;color:#0f172a}
nav a.cta{margin-left:4px;background:#4f46e5;color:#fff;border-radius:12px;font-weight:500}
nav a.cta:hover{background:#4338ca;color:#fff}
main{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:20px;padding:96px 16px;text-align:center}
h1{margin:0;font-size:30px;font-weight:700;letter-spacing:-.02em}
.links{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;font-size:14px}
.links a{padding:9px 14px;border-radius:8px;border:1px solid #e2e8f0}
.links a:hover{background:#f1f5f9}
.links a.primary{background:#4f46e5;border-color:#4f46e5;color:#fff;font-weight:500}
.links a.primary:hover{background:#4338ca}
footer{border-top:1px solid #e2e8f0;background:#f8fafc;font-size:13px;color:#64748b}
footer .wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;padding-top:24px;padding-bottom:24px}
footer .legal{display:flex;flex-wrap:wrap;gap:16px}
footer a:hover{color:#0f172a}
`;

export function gonePage(): string {
  const year = new Date().getFullYear();
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Page removed · ${site.name}</title>
<link rel="icon" href="/favicon.ico">
<style>${styles}</style>
</head>
<body>
<header><div class="wrap">
<a class="brand" href="${site.url}" aria-label="${site.name} home">${logo}meelu</a>
<nav><a href="${site.url}/pricing">Pricing</a><a href="${site.docsUrl}">Docs</a><a class="wide" href="${site.url}/blog">Blog</a><a class="cta" href="${site.appUrl}/signup">Get started</a></nav>
</div></header>
<main>
<h1>This page has been removed.</h1>
<div class="links"><a class="primary" href="${site.url}">Go to the home page</a><a href="${site.url}/pricing">See pricing</a><a href="${site.docsUrl}">Read the docs</a></div>
</main>
<footer><div class="wrap">
<span>© ${year} ${site.name}</span>
<span class="legal"><a href="${site.url}/privacy">Privacy policy</a><a href="${site.url}/terms">Terms</a><a href="mailto:${site.email}">${site.email}</a></span>
</div></footer>
</body>
</html>`;
}
