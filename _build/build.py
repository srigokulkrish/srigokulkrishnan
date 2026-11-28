#!/usr/bin/env python3
"""Build every page of srigokulkrishnan.com from the JSON in _build/content.

    python3 _build/build.py

Words and settings live in _build/content (site.json, projects/*.json, posts/*.json); layout and
components live here; styles in assets/site/site.css. Output is plain HTML in the repo root plus
Netlify's _headers and _redirects, so the site stays static and Netlify serves it as-is.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import math
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
CONTENT = Path(__file__).resolve().parent / "content"
ORIGIN = "https://www.srigokulkrishnan.com"

try:
    from PIL import Image  # optional: width/height attributes and WebP copies
except ImportError:  # pragma: no cover
    Image = None

SITE = json.loads((CONTENT / "site.json").read_text())
CFG = SITE["settings"]
PROJECTS = list(SITE["projects"])
PBY = {p["slug"]: p for p in PROJECTS if p.get("slug")}
CASE = {s: json.loads((CONTENT / "projects" / f"{s}.json").read_text()) for s in PBY}
SERVICES = SITE["services"]
POSTS = []
for f in sorted((CONTENT / "posts").glob("*.json")):
    d = json.loads(f.read_text())
    d["slug"] = f.stem
    d["file"] = "blog-post.html" if f.stem == "ux-is-a-process" else f"post-{f.stem}.html"
    POSTS.append(d)
POSTS.sort(key=lambda p: p["date"], reverse=True)

MISSING: list[str] = []
e = html.escape


# ---------------------------------------------------------------- helpers
def url(path: str) -> str:
    """Root-absolute, encoded URL for a ./relative content path (several files have spaces)."""
    if path.startswith(("http://", "https://", "mailto:", "tel:", "#")):
        return path
    if path.startswith("./"):
        path = "/" + path[2:]
    return quote(path, safe="/.:-_~()?=&#%")


def asset_path(path: str) -> Path:
    return ROOT / path.lstrip("./").lstrip("/")


def dims(path: str) -> str:
    p = asset_path(path)
    if not p.exists():
        MISSING.append(path)
        return ""
    if Image is None or p.suffix.lower() in (".webm", ".mp4", ".svg"):
        return ""
    try:
        with Image.open(p) as im:
            return f' width="{im.width}" height="{im.height}"'
    except Exception:
        return ""


THUMBS = ROOT / "assets" / "site" / "img"


def thumb(path: str, width: int) -> str:
    """A resized WebP copy of an image for display (originals stay for the lightbox)."""
    src = asset_path(path)
    if Image is None or not src.exists() or src.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        return path
    name = re.sub(r"[^a-z0-9]+", "-", path.lstrip("./").lower().rsplit(".", 1)[0]).strip("-") + f"-{width}.webp"
    out = THUMBS / name
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        THUMBS.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            im = im.convert("RGBA") if im.mode in ("P", "LA", "RGBA") else im.convert("RGB")
            if im.width > width:
                im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
            im.save(out, "WEBP", quality=82, method=6)
    return f"./assets/site/img/{name}"


def img(path: str, alt: str = "", cls: str = "", eager: bool = False, width: int = 0) -> str:
    c = f' class="{cls}"' if cls else ""
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    shown = thumb(path, width) if width else path
    return f'<img src="{e(url(shown))}" alt="{e(alt)}"{dims(shown)}{c} {load}>'


def fmt_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def words(obj) -> int:
    if isinstance(obj, str):
        return len(obj.split())
    if isinstance(obj, list):
        return sum(words(x) for x in obj)
    if isinstance(obj, dict):
        return sum(words(v) for k, v in obj.items() if k not in ("img", "video", "cover", "date", "src"))
    return 0


def read_time(p: dict) -> int:
    return max(1, math.ceil(words(p["sections"]) / 220))


def version(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:10]


def csp_hash(script: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() + "'"


ARROW = '<span class="arrow" aria-hidden="true">↗</span>'
RARROW = '<span class="arrow" aria-hidden="true">→</span>'
ICON = {
    "sun": '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    "moon": '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 8h16M4 16h16"/></svg>',
    "close": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
}
WHATSAPP_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M17.47 14.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.65.07-.3-.15-1.26-.46-2.4-1.48-.89-.79-1.49-1.77-1.66-2.07-.17-.3-.02-.46.13-.61.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.61-.92-2.21-.24-.58-.49-.5-.67-.51l-.57-.01c-.2 0-.52.07-.8.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.21 3.07.15.2 2.1 3.2 5.08 4.49.71.31 1.26.49 1.69.63.71.23 1.36.19 1.87.12.57-.09 1.76-.72 2.01-1.41.25-.69.25-1.29.17-1.41-.07-.12-.27-.2-.57-.35zM12.05 21.5h-.01a9.43 9.43 0 0 1-4.8-1.31l-.35-.2-3.57.93.95-3.48-.22-.36a9.4 9.4 0 0 1-1.45-5.02c0-5.2 4.24-9.43 9.45-9.43 2.52 0 4.89.98 6.67 2.77a9.37 9.37 0 0 1 2.76 6.67c0 5.2-4.24 9.43-9.43 9.43zm8.03-17.46A11.27 11.27 0 0 0 12.05.72C5.78.72.68 5.82.67 12.08c0 2 .52 3.96 1.52 5.68L.57 23.65l6.03-1.58a11.33 11.33 0 0 0 5.44 1.39h.01c6.26 0 11.36-5.1 11.37-11.36 0-3.04-1.18-5.89-3.33-8.04z"/></svg>'


# ---------------------------------------------------------------- settings-driven pieces
BOOKING = CFG.get("booking_url", "").strip()
if not BOOKING and CFG.get("booking_channel") == "whatsapp":
    BOOKING = f"https://wa.me/{re.sub(r'[^0-9]', '', SITE['phone'])}?text={quote('Hi Gokul, I would like to book a free discovery call.')}"
CALL_HREF = BOOKING or "/contact.html?type=Discovery%20call#enquiry"
CALL_ATTR = ' target="_blank" rel="noopener"' if BOOKING else ""
BRIEF_HREF = "/contact.html#enquiry"
COM = CFG["commercial"]


def price(s: dict) -> str:
    return s["price"] if COM["publish_prices"] else COM["unpublished_label"]


def duration(s: dict) -> str:
    return s["duration"] if COM["publish_durations"] else "Agreed in the written plan"


def ev(name: str) -> str:
    """Plausible tagged-event class (harmless when analytics is off)."""
    return f"plausible-event-name={name.replace(' ', '+')}"


def wa_link(text: str = "Hi Gokul, I'd like to talk about a project.") -> str:
    return f"https://wa.me/{re.sub(r'[^0-9]', '', SITE['phone'])}?text={quote(text)}"


def call_btn(label: str = "Book a free discovery call", cls: str = "btn") -> str:
    return f'<a class="{cls} {ev("Discovery Call")}" href="{e(CALL_HREF)}"{CALL_ATTR}>{e(label)} {RARROW}</a>'


# ---------------------------------------------------------------- layout
NAV = [("Home", "/index.html"), ("Services", "/services.html"), ("Projects", "/projects.html"),
       ("Experience", "/experience.html"), ("Journal", "/journal.html"), ("About", "/aboutme.html")]
PAGES: list[str] = []
THEME_JS = "document.documentElement.classList.add('js');try{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}catch(e){}"
CSS_V, JS_V = version("assets/site/site.css"), version("assets/site/site.js")
FONTS = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Inter+Tight:wght@500;600;700&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500&display=swap"


def canonical(name: str) -> str:
    """Netlify serves /services for services.html, so canonical URLs drop the extension."""
    return f"{ORIGIN}/" if name == "index.html" else f"{ORIGIN}/{quote(name.removesuffix('.html'))}"


def person_ld() -> dict:
    return {
        "@type": "Person", "@id": f"{ORIGIN}/#person", "name": SITE["name"], "url": f"{ORIGIN}/",
        "jobTitle": SITE["role"], "email": f"mailto:{SITE['email']}",
        "image": f"{ORIGIN}{url(SITE['about']['photo'])}",
        "address": {"@type": "PostalAddress", "addressLocality": "Chennai", "addressRegion": "Tamil Nadu", "addressCountry": "IN"},
        "worksFor": {"@type": "Organization", "name": "Cosmonus Private Limited", "url": "https://www.cosmonus.com", "foundingDate": "2026-07-11"},
        "alumniOf": {"@type": "CollegeOrUniversity", "name": SITE["education"][1]},
        "description": f"{SITE['role']} based in Chennai, India. Founder of Cosmonus Private Limited. Designs web and mobile products, and builds and ships them end to end.",
        "hasOccupation": {"@type": "Occupation", "name": "Product designer", "occupationLocation": {"@type": "City", "name": "Chennai"},
                          "skills": "UX research, UX and UI design, design systems, prototyping, brand identity, React, React Native, Node.js, PostgreSQL, AI integration"},
        "knowsLanguage": ["English", "Tamil", "Hindi"],
        "knowsAbout": ["Product design", "UX design", "UI design", "Design systems", "Brand identity", "Design engineering", "Product engineering", "Full-stack development", "React", "React Native",
                       "Node.js", "PostgreSQL", "PostGIS", "AI integration", "Workflow automation", "Geospatial applications"],
        "sameAs": [u for _, u in SITE["social"]],
    }


def service_ld() -> dict:
    return {"@type": "ProfessionalService", "@id": f"{ORIGIN}/#service", "name": f"{SITE['name']}: product engineering consulting",
            "url": f"{ORIGIN}/services", "founder": {"@id": f"{ORIGIN}/#person"}, "email": SITE["email"],
            "address": {"@type": "PostalAddress", "addressLocality": "Chennai", "addressCountry": "IN"}, "areaServed": "Worldwide",
            "image": f"{ORIGIN}{url(SITE['about']['photo'])}",
            "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Services", "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"], "url": f"{ORIGIN}/services/{s['slug']}"}} for s in SERVICES]}}


def crumbs_ld(trail: list[tuple[str, str]]) -> dict:
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": canonical(h.lstrip("/"))} for i, (n, h) in enumerate(trail, 1)]}


def crumbs(trail: list[tuple[str, str]]) -> str:
    parts = [f'<li><a href="{e(h)}">{e(n)}</a></li>' for n, h in trail[:-1]]
    parts.append(f'<li aria-current="page">{e(trail[-1][0])}</li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(parts)}</ol></nav>'


def announce() -> str:
    a = CFG["availability"]
    if not a.get("enabled"):
        return ""
    return (f'<div class="announce"><div class="wrap"><span class="pulse" aria-hidden="true"></span><p>{e(a["text"])}</p>'
            f'<a class="{ev("Announcement CTA")}" href="{BRIEF_HREF}">{e(a["cta"])} {RARROW}</a></div></div>')


def analytics() -> str:
    d = CFG["analytics"].get("plausible_domain", "").strip()
    if not d:
        return ""
    return f'\n  <script defer data-domain="{e(d)}" src="https://plausible.io/js/script.outbound-links.tagged-events.js"></script>'


def verify_meta() -> str:
    v = CFG.get("site_verification", {})
    out = ""
    if v.get("google"):
        out += f'\n  <meta name="google-site-verification" content="{e(v["google"])}">'
    if v.get("bing"):
        out += f'\n  <meta name="msvalidate.01" content="{e(v["bing"])}">'
    return out


def layout(title: str, description: str, body: str, current: str = "", image: str = "", whatsapp: bool = True,
           name: str = "", full_title: str = "", jsonld: list | None = None, index: bool = True, og_type: str = "website") -> str:
    full = full_title or (f"{title} · {SITE['name']}" if len(title) <= 44 else title)
    og_img = f'\n  <meta property="og:image" content="{ORIGIN}{e(url(image))}">' if image else ""
    head_extra = ""
    if name:
        head_extra += f'\n  <link rel="canonical" href="{canonical(name)}">\n  <meta property="og:url" content="{canonical(name)}">'
        if index:
            PAGES.append((name, image))
    head_extra += ('\n  <meta name="robots" content="noindex">' if not index
                   else '\n  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">')
    if jsonld:
        graph = json.dumps({"@context": "https://schema.org", "@graph": jsonld}, ensure_ascii=False).replace("</", "<\\/")
        head_extra += f'\n  <script type="application/ld+json">{graph}</script>'
    nav = "".join(f'<a href="{h}"{" aria-current=\"page\"" if h == current else ""}>{l}</a>' for l, h in NAV)
    nav += f'<a class="nav-cta {ev("Discovery Call")}" href="{e(CALL_HREF)}"{CALL_ATTR}>Book a call</a>'
    socials = "".join(f'<li><a href="{u}" rel="me noopener" target="_blank">{n}</a></li>' for n, u in SITE["social"])
    services = "".join(f'<li><a href="/services/{s["slug"]}.html">{e(s["name"])}</a></li>' for s in SERVICES)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(full)}</title>
  <meta name="description" content="{e(description)}">
  <meta name="author" content="{e(SITE['name'])}">{verify_meta()}
  <meta name="theme-color" content="#f7f6f2" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#0f0f0e" media="(prefers-color-scheme: dark)">
  <meta property="og:type" content="{og_type}">
  <meta property="og:title" content="{e(full)}">
  <meta property="og:description" content="{e(description)}">{og_img}
  <meta property="og:site_name" content="{e(SITE['name'])}">
  <meta property="og:locale" content="en_IN">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{e(full)}">
  <meta name="twitter:description" content="{e(description)}">{head_extra}
  <link rel="alternate" type="text/plain" href="/llms.txt" title="Site summary for AI assistants">
  <link rel="icon" href="/assets/img/favicon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="{FONTS}">
  <link rel="stylesheet" href="/assets/site/site.css?v={CSS_V}">
  <script>{THEME_JS}</script>{analytics()}
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  {announce()}
  <header class="site-header">
    <div class="wrap">
      <a class="wordmark" href="/index.html" aria-label="{e(SITE['name'])}, home">{e(SITE['name'])}<span>Product designer who builds</span></a>
      <nav class="nav" id="nav" aria-label="Main">{nav}</nav>
      <div class="header-actions">
        <a class="btn btn--sm btn--accent header-cta {ev('Discovery Call')}" href="{e(CALL_HREF)}"{CALL_ATTR}>Book a call</a>
        <button class="icon-btn theme-toggle" type="button" aria-label="Switch light or dark theme">{ICON['sun']}{ICON['moon']}</button>
        <button class="icon-btn menu-btn" type="button" aria-label="Menu" aria-controls="nav" aria-expanded="false">{ICON['menu']}</button>
      </div>
    </div>
  </header>
  <main id="main">
{body}
  </main>
  <footer class="site-footer">
    <div class="wrap">
      <div class="footer-grid">
        <div>
          <p class="footer-big">{e(SITE['hero']['statement'])}</p>
          <p class="muted footer-role">{e(SITE['role'])}.<br>{e(SITE['role_secondary'])}.</p>
          <div class="btns">{call_btn('Book a call', 'btn btn--sm')}<a class="btn btn--sm btn--ghost {ev('Contact Click')}" href="mailto:{SITE['email']}">{e(SITE['email'])}</a></div>
        </div>
        <div><h2>Site</h2><ul>{''.join(f'<li><a href="{h}">{l}</a></li>' for l, h in NAV)}<li><a href="/contact.html">Contact</a></li></ul></div>
        <div><h2>Elsewhere</h2><ul>{socials}<li><a href="https://www.cosmonus.com" target="_blank" rel="noopener">Cosmonus</a></li></ul></div>
      </div>
      <div class="footer-base"><span>© {date.today().year} {e(SITE['name'])}</span><span>{e(SITE['reach'])}</span></div>
    </div>
  </footer>
  <dialog class="lightbox" aria-label="Image preview">
    <button class="icon-btn" type="button" aria-label="Close">{ICON['close']}</button>
    <img src="" alt=""><p></p>
  </dialog>
  {wa_button() if whatsapp else ""}
  <script src="/assets/site/site.js?v={JS_V}" defer></script>
</body>
</html>
"""


def wa_button() -> str:
    return (f'<a class="wa-fab {ev("WhatsApp Click")}" href="{e(wa_link())}" target="_blank" rel="noopener" '
            f'aria-label="Message me on WhatsApp">{WHATSAPP_SVG}<span>WhatsApp</span></a>')


def write(name: str, page: str) -> None:
    out = ROOT / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print("  wrote", name)


# ---------------------------------------------------------------- shared pieces
def head(kicker: str, title: str, hid: str, link: str = "", lead: str = "", n: str = "") -> str:
    ld = f'<p class="section-lead">{e(lead)}</p>' if lead else ""
    k = f'<span class="kicker kicker--num"><b>{n}</b>{e(kicker)}</span>' if n else f'<span class="kicker">{e(kicker)}</span>'
    return (f'<div class="section-head reveal"><div>{k}'
            f'<h2 id="{hid}">{title}</h2>{ld}</div>{link}</div>')


def page_hero(kicker: str, title: str, lead: str = "", trail: list | None = None, extra: str = "") -> str:
    return f"""<section class="hero hero--page"><div class="wrap">
  {crumbs(trail) if trail else ''}
  <span class="kicker reveal">{e(kicker)}</span>
  <h1 class="reveal">{title}</h1>
  {f'<p class="lead reveal">{e(lead)}</p>' if lead else ''}
  {extra}
</div></section>"""


def project_href(p: dict) -> str:
    return f"/{p['slug']}.html" if p.get("slug") else p["url"]


def card(p: dict) -> str:
    ext = not p.get("slug")
    target = ' target="_blank" rel="noopener"' if ext else ""
    return f"""<a class="card reveal" href="{e(url(project_href(p)))}"{target}>
  <div class="card-media">{img(p['card'], f"{p['title']}: {p['summary']}", width=1200)}</div>
  <div class="card-body">
    <span class="card-kind">{e(p['kind'])}</span>
    <span class="card-title">{e(p['title'])}{ARROW}</span>
    <p class="card-summary">{e(p['summary'])}</p>
  </div>
</a>"""


def chips(items: list[str]) -> str:
    return '<ul class="chips">' + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>"


def product_feature(slug: str, flip: bool = False) -> str:
    p, d = PBY[slug], CASE[slug]
    site = next((h for _, h in d.get("links", []) if "play.google" not in h), "")
    domain = re.sub(r"^https?://(www\.)?", "", site).rstrip("/")
    live = [f for f, s in next(b["status"] for sec in d["sections"] for b in sec["body"] if "status" in b) if s == "live"][:4]
    meta = dict(d["meta"])
    return f"""<article class="product{' product--flip' if flip else ''} reveal">
  <a class="product-media" href="/{slug}.html" tabindex="-1" aria-hidden="true"><span class="frame-bar"><span class="frame-url">{e(domain)}</span><span class="badge badge--live">{e(meta.get('Status', ''))}</span></span>{img(p['card'], '', width=1400)}</a>
  <div class="product-body">
    <span class="card-kind">{e(p['kind'])}</span>
    <h3><a href="/{slug}.html">{e(p['title'])}</a></h3>
    <p>{e(p['summary'])}</p>
    <dl class="spec spec--tight"><div><dt>Shipped</dt><dd>{e(' · '.join(live))}</dd></div><div><dt>Stack</dt><dd>{e(' · '.join(p.get('engineering', [])))}</dd></div><div><dt>Built</dt><dd>{e(meta.get('Built', ''))}</dd></div></dl>
    <a class="btn btn--ghost {ev('Case Study Click')}" href="/{slug}.html">Read the case study {RARROW}</a>
  </div>
</article>"""


def product_card(slug: str, media: bool = True) -> str:
    p, d = PBY[slug], CASE[slug]
    meta = dict(d["meta"])
    site = next((h for _, h in d.get("links", []) if "play.google" not in h), "")
    domain = re.sub(r"^https?://(www\.)?", "", site).rstrip("/")
    live = [f for f, st in next(b["status"] for sec in d["sections"] for b in sec["body"] if "status" in b) if st == "live"][:3]
    where = " · ".join(x for x in (meta.get("Platforms") or meta.get("Platform"), meta.get("Market")) if x)
    visit = (f'<a class="btn btn--sm btn--ghost {ev("Live Product Click")}" href="{e(site)}" target="_blank" rel="noopener">Visit {e(domain)} {ARROW}</a>'
             if site else "")
    pic = f'''<a class="pcard-media" href="/{slug}.html" tabindex="-1" aria-hidden="true"><span class="frame-bar"><span class="frame-url">{e(domain)}</span><span class="badge badge--live">{e(meta.get('Status', ''))}</span></span>{img(p['card'], '', width=1400)}</a>''' if media else ""
    return f"""<article class="pcard reveal">
  {pic}
  <div class="pcard-body">
    <p class="card-kind">{e(where)}</p>
    <h3><a href="/{slug}.html">{e(p['title'])}</a></h3>
    <p class="pcard-sum">{e(p['summary'])}</p>
    <p class="pcard-label">Live today</p>
    <ul class="ticks ticks--one">{"".join(f"<li>{e(x)}</li>" for x in live)}</ul>
    {chips(p.get('engineering', []))}
    <p class="pcard-built">{e(meta.get('Built', ''))}</p>
    <div class="pcard-actions"><a class="btn btn--sm {ev('Case Study Click')}" href="/{slug}.html">Read the case study {RARROW}</a>{visit}</div>
  </div>
</article>"""


WHY = [
    ("One person, idea to production", "The person who designs your product also engineers and deploys it, so nothing gets lost between design and code."),
    ("Built to the same standard", "Both products run in production with tests, CI and error monitoring. Your product gets the same engineering discipline."),
    ("You own everything", "Code in your repository, designs in your workspace, and documentation at handover. No lock-in."),
]


def why_strip() -> str:
    return ('<div class="why"><p class="why-title">What this means for your project</p><ul>'
            + "".join(f'<li class="reveal"><h3>{e(t)}</h3><p>{e(d)}</p></li>' for t, d in WHY) + "</ul></div>")


def service_card(i: int, s: dict) -> str:
    return f"""<article class="svc reveal" id="svc-{s['slug']}">
  <header><span class="num">{i:02d}</span><h3><a href="/services/{s['slug']}.html">{e(s['name'])}</a></h3></header>
  <dl class="spec">
    <div><dt>Problem</dt><dd>{e(s['problem'])}</dd></div>
    <div><dt>For</dt><dd>{e(s['for'])}</dd></div>
    <div><dt>You get</dt><dd>{e(s['receive'])}</dd></div>
    <div><dt>Timeline</dt><dd>{e(duration(s))}</dd></div>
    <div><dt>Cost</dt><dd>{e(price(s))} <span class="muted">· {e(s['model'])}</span></dd></div>
  </dl>
  <a class="svc-next" href="/services/{s['slug']}.html">Scope, deliverables and next step {RARROW}</a>
</article>"""


def service_index() -> str:
    rows = []
    for i, s in enumerate(SERVICES, 1):
        rows.append(f"""<li class="sx reveal"><details>
  <summary><span class="num">{i:02d}</span><span class="sx-name">{e(s['name'])}</span><span class="sx-for">{e(s['for'])}</span><span class="sx-model">{e(s['model'])}</span><span class="sx-toggle" aria-hidden="true"></span></summary>
  <div class="sx-body">
    <dl class="spec"><div><dt>Problem</dt><dd>{e(s['problem'])}</dd></div><div><dt>You get</dt><dd>{e(s['receive'])}</dd></div>
    <div><dt>Timeline</dt><dd>{e(duration(s))}</dd></div><div><dt>Cost</dt><dd>{e(price(s))}</dd></div></dl>
    <div class="sx-actions"><a class="btn btn--sm" href="/services/{s['slug']}.html">Scope and deliverables {RARROW}</a>{call_btn('Discuss this', 'btn btn--sm btn--ghost')}</div>
  </div>
</details></li>""")
    return f'<ol class="sx-list">{"".join(rows)}</ol>'


def layers_diagram() -> str:
    rows = "".join(
        f"""<li class="layer reveal"><div class="layer-name"><span class="num">L{i}</span><strong>{e(n)}</strong></div>
<div class="layer-text"><p>{e(d)}</p><p class="layer-eg"><span>In StayOnMap</span>{e(x)}</p></div>{chips(t)}</li>""" for i, (n, d, t, x) in enumerate(SITE["layers"], 1))
    return f"""<figure class="layers" aria-labelledby="layers-cap">
  <div class="layer-wrap"><span class="layer-owner" aria-hidden="true">One owner, end to end</span><ol class="layer-stack">{rows}</ol></div>
  <figcaption id="layers-cap">Five layers, one owner. Each layer constrains the next: a product decision changes the data model, and an infrastructure limit changes the interface. Working across all five is what lets decisions move in both directions without a handover.</figcaption>
</figure>"""


def timeline(full: bool = False, limit: int = 0) -> str:
    items = []
    for x in (SITE["experience"][:limit] if limit else SITE["experience"]):
        pts = "".join(f"<li>{e(p)}</li>" for p in x["points"]) if full and x["points"] else ""
        org = f'<a href="{e(x["link"])}">{e(x["org"])}</a>' if x["link"] else e(x["org"])
        items.append(f"""<li class="tl-item reveal"><div class="tl-when">{e(x['when'])}{f"<span>{e(x['where'])}</span>" if x['where'] else ''}</div>
<div class="tl-body"><h3>{org}</h3><p class="tl-role">{e(x['role'])}</p>{f"<p>{e(x['text'])}</p>" if x['text'] else ''}{f'<ul>{pts}</ul>' if pts else ''}</div></li>""")
    return f'<ol class="timeline">{"".join(items)}</ol>'


def method_table(compact: bool = False) -> str:
    if compact:
        rows = "".join(f'<li class="stage stage--compact reveal"><span class="num">{i:02d}</span><h3>{e(n)}</h3><p>{e(w)}</p></li>'
                       for i, (n, w, x, dl) in enumerate(SITE["method"], 1))
        return f'<ol class="stages stages--compact">{rows}</ol>'
    rows = "".join(
        f"""<li class="stage reveal"><span class="num">{i:02d}</span><div><h3>{e(n)}</h3><p class="stage-what">{e(w)}</p></div>
<p>{e(x)}</p>{chips(dl)}</li>""" for i, (n, w, x, dl) in enumerate(SITE["method"], 1))
    return f'<ol class="stages">{rows}</ol>'


def quotes_block(title: str = "What clients say about working with me", n: str = "", limit: int = 0, link: bool = False) -> str:
    items = "".join(
        f"""<figure class="quote reveal"><blockquote>{e(q)}</blockquote>
<figcaption>{img(a, f'Portrait of {n}', width=120)}<div><strong>{e(n)}</strong><span>{e(r)}</span>{f'<span class="quote-project">{e(rest[0])}</span>' if rest and rest[0] else ''}</div></figcaption></figure>"""
        for q, n, r, a, *rest in (SITE["testimonials"][:limit] if limit else SITE["testimonials"]))
    return f"""<section class="section" aria-labelledby="kind-words"><div class="wrap">
  {head("Testimonials", title, "kind-words", f'<a class="btn btn--ghost" href="/aboutme.html#kind-words">All testimonials {RARROW}</a>' if link else "", n=n)}
  <div class="quotes">{items}</div>
</div></section>"""


def post_rows(posts, filterable: bool = False) -> str:
    out = []
    for p in posts:
        cats = p.get("categories", [])
        tags = f' data-tags="{e("|".join(cats))}"' if filterable else ""
        out.append(f"""<a class="post-row reveal" href="/{p['file']}"{tags}>
  <div class="thumb">{img(p['cover'], '', width=800)}</div>
  <div><div class="post-meta"><span class="cat">{e(cats[0] if cats else '')}</span><span class="sep"></span><time datetime="{p['date']}">{fmt_date(p['date'])}</time><span class="sep"></span><span>{read_time(p)} min read</span></div>
  <h3>{e(p['title'])}</h3><p>{e(p['summary'])}</p></div>
</a>""")
    return '<div class="post-list">' + "".join(out) + "</div>"


def cta(title: str = "Have something worth building?",
        lead: str = "Whether you are validating an idea, building your first product or improving an existing system, I can help you figure out the right approach and execute it.") -> str:
    return f"""<section class="section"><div class="wrap"><div class="cta reveal">
  <span class="kicker">Work with me</span>
  <h2>{e(title)}</h2>
  <p class="cta-lead">{e(lead)}</p>
  <div class="btns">{call_btn()}<a class="btn btn--ghost {ev('Brief Click')}" href="{BRIEF_HREF}">Send me your project brief</a></div>
  <ul class="cta-points"><li>Your first call is free</li><li>A personal reply to every brief</li><li>A written plan and fixed price before any work starts</li><li>You own the code and designs</li></ul>
  <p class="cta-mail">Or email <a class="{ev('Contact Click')}" href="mailto:{SITE['email']}">{e(SITE['email'])}</a> · {e(SITE['reach'])}</p>
</div></div></section>"""


# ---------------------------------------------------------------- content blocks
def figure(src: str, caption: str = "", alt: str = "") -> str:
    cap = f"<figcaption>{e(caption)}</figcaption>" if caption else ""
    return f'<figure class="figure"><button class="frame" type="button" data-zoom="{e(url(thumb(src, 2400)))}" aria-label="Enlarge image">{img(src, alt or caption, width=1600)}</button>{cap}</figure>'


STATUS = {"live": "Live", "gated": "Built · switched off", "planned": "Planned"}


def blocks(body: list, layout_hint: str = "") -> str:
    out, i = [], 0
    if layout_hint == "gallery":
        figs = "".join(figure(b["img"], b.get("caption", "")) for b in body if "img" in b)
        return f'<div class="masonry">{figs}</div>'
    while i < len(body):
        b = body[i]
        if "img" in b:
            run = []
            while i < len(body) and "img" in body[i]:
                run.append(body[i]); i += 1
            if len(run) == 1:
                out.append(figure(run[0]["img"], run[0].get("caption", "")))
            else:
                cols = " gallery--3" if len(run) % 3 == 0 and len(run) > 2 else ""
                out.append(f'<div class="gallery gallery--natural{cols}">' + "".join(figure(r["img"], r.get("caption", "")) for r in run) + "</div>")
            continue
        if "p" in b:
            out.append(f"<p>{e(b['p'])}</p>")
        elif "sub" in b:
            out.append(f"<h3>{e(b['sub'])}</h3>")
        elif "list" in b:
            items = []
            for li in b["list"]:
                m = re.match(r"^([^:]{2,48}):\s+(.+)$", li)
                items.append(f"<li><strong>{e(m.group(1))}:</strong> {e(m.group(2))}</li>" if m else f"<li>{e(li)}</li>")
            out.append("<ul>" + "".join(items) + "</ul>")
        elif "quote" in b:
            out.append(f"<blockquote>{e(b['quote'])}</blockquote>")
        elif "video" in b:
            out.append(f'<div class="case-cover"><video src="{e(url(b["video"]))}" autoplay muted loop playsinline></video></div>')
        elif "gallery" in b:
            g3 = " gallery--3" if len(b["gallery"]) % 3 == 0 else ""
            out.append(f'<div class="gallery{g3}">' + "".join(figure(g["img"], g.get("caption", "")) for g in b["gallery"]) + "</div>")
        elif "swatches" in b:
            out.append('<div class="swatches">' + "".join(
                f'<div class="swatch"><i style="background:{e(h)}"></i><div>{e(n)}<br><code>{e(h.upper())}</code></div></div>'
                for n, h in b["swatches"]) + "</div>")
        elif "steps" in b:
            out.append('<ol class="steps">' + "".join(f'<li class="step"><strong>{e(t)}</strong><span>{e(d)}</span></li>' for t, d in b["steps"]) + "</ol>")
        elif "pairs" in b:
            wide = " pairs--wide" if any(len(d) > 40 for _, d in b["pairs"]) else ""
            out.append(f'<dl class="pairs{wide}">' + "".join(f"<div><dt>{e(t)}</dt><dd>{e(d)}</dd></div>" for t, d in b["pairs"]) + "</dl>")
        elif "status" in b:
            out.append('<ul class="status">' + "".join(
                f'<li><span>{e(f)}</span><span class="badge badge--{s}">{STATUS[s]}</span></li>' for f, s in b["status"]) + "</ul>")
        elif "diagram" in b:
            tiers = "".join(f'<li><span class="tier-name">{e(n)}</span><ul>{"".join(f"<li>{e(x)}</li>" for x in nodes)}</ul></li>'
                            for n, nodes in b["diagram"])
            out.append(f'<figure class="arch"><ol class="arch-tiers">{tiers}</ol><figcaption>System overview. Requests flow top to bottom; each tier only talks to the one below it.</figcaption></figure>')
        i += 1
    return "\n".join(out)


# ---------------------------------------------------------------- pages
GET_ICONS = {
    "plan": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="M10 13h6M10 17h4"/></svg>',
    "screen": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="13" rx="1"/><path d="M8 21h8M12 17v4"/><path d="M7 9h6M7 12h4"/></svg>',
    "cloud": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M7 18a4 4 0 0 1-.6-7.96A6 6 0 0 1 18 9.5a4.25 4.25 0 0 1-.5 8.5z"/><path d="M12 11v6M9.5 13.5 12 11l2.5 2.5"/></svg>',
    "key": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14.5 8.5l2 2"/></svg>',
}


def build_index() -> None:
    h, a = SITE["hero"], SITE["about"]
    socials = "".join(f'<li><a href="{u}" rel="me noopener" target="_blank">{n}</a></li>' for n, u in SITE["social"])
    profile = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in SITE["profile"] if k in ("Experience", "Location", "Company", "Focus", "Platforms"))
    outcomes = "".join(f'<li><span class="get-icon" aria-hidden="true">{GET_ICONS[ic]}</span><h3>{e(t)}</h3><p>{e(x)}</p></li>' for t, x, ic in h["outcomes"])
    flow = "".join(f"<li>{e(x)}</li>" for x in h["deliverables"])
    proof = "".join(f'<li class="proof-item reveal"><span class="proof-n">{e(n)}</span><span class="proof-l">{e(l)}</span><p>{e(t)}</p></li>'
                    for n, l, t in SITE["proof"])
    logos = "".join(img(src, name) for name, src in SITE["clients"])
    body = f"""<section class="hero"><div class="wrap hero-grid">
  <div class="hero-copy">
    <span class="kicker reveal">{e(h['eyebrow'])}</span>
    <h1 class="reveal">{e(h['title']).replace(' ship ', ' <span class="serif">ship</span> ')}</h1>
    <p class="lead reveal">{e(h['lead'])}</p>
    <div class="btns reveal"><a class="btn {ev('Services Click')}" href="/services.html">Explore my services {RARROW}</a><a class="btn btn--ghost" href="/projects.html">View my work</a></div>
    <ul class="hero-trust reveal" aria-label="At a glance"><li><b>2</b> products live</li><li><b>9+</b> years</li><li>Clients in <b>India &amp; UK</b></li></ul>
  </div>
  <aside class="get reveal" aria-labelledby="get-h">
    <header class="get-head"><p class="get-kicker">What you get</p><h2 class="get-title" id="get-h">When we work together</h2></header>
    <ul class="get-grid">{outcomes}</ul>
    <div class="get-flow"><p class="get-flow-label">From idea to handover</p><ol>{flow}</ol></div>
    <a class="get-more {ev('Services Click')}" href="/services.html"><span>See all seven services and how they're delivered</span>{RARROW}</a>
  </aside>
</div></section>

<section class="section section--rule" aria-labelledby="about">
  <div class="wrap">
    <div class="about-home">
      <div class="about-home-photo reveal">{img(a['photo'], f"Portrait of {SITE['name']}", width=900)}</div>
      <div class="about-home-text reveal">
        <span class="kicker kicker--num"><b>01</b>About</span>
        <h2 id="about">A product designer who <span class="serif">builds</span>.</h2>
        {''.join(f'<p>{e(x)}</p>' for x in a['short'])}
        <dl class="spec">{profile}</dl>
        <div class="btns"><a class="btn btn--ghost" href="/aboutme.html">More about me {RARROW}</a><a class="btn btn--ghost" href="/experience.html">Full experience {RARROW}</a></div>
        <ul class="hero-social" aria-label="Social profiles">{socials}</ul>
      </div>
    </div>
  </div>
</section>

<section class="section" aria-labelledby="proof">
  <div class="wrap">
    {head("Track record", "Built with experience. Proven through <span class=\"serif\">execution</span>.", "proof", n="02")}
    <ul class="proof">{proof}</ul>
    <div class="logos reveal"><span>Brands and teams I've worked with</span><div>{logos}</div></div>
  </div>
</section>

<section class="section section--band" aria-labelledby="services">
  <div class="wrap">
    {head("Services", "How I can help you <span class=\"serif\">build</span>.", "services", f'<a class="btn btn--ghost" href="/services.html">Compare all services {RARROW}</a>', "Seven fixed-scope engagements. Open one for the details.", n="03")}
    {service_index()}
  </div>
</section>

<section class="section" aria-labelledby="products">
  <div class="wrap">
    {head("Featured products", "I don't just design products. I build and <span class=\"serif\">ship</span> them.", "products", lead="Two products I own end to end, from first sketch to production server.", n="04")}
    <div class="pcards">{product_card('stayonmap')}{product_card('happenous')}</div>
    {why_strip()}
    <p class="pcards-more reveal"><a class="btn {ev('Case Study Click')}" href="/projects.html">Explore the engineering behind these products {RARROW}</a></p>
  </div>
</section>

<section class="section" aria-labelledby="layers">
  <div class="wrap">
    {head("Capabilities", "From interface to <span class=\"serif\">infrastructure</span>.", "layers", lead="Five layers of a product, and what each one looks like in a system I've shipped.", n="05")}
    {layers_diagram()}
  </div>
</section>

<section class="section" aria-labelledby="journey">
  <div class="wrap">
    {head("Experience", "A <span class=\"serif\">multidisciplinary</span> journey.", "journey", f'<a class="btn btn--ghost" href="/experience.html">Full experience {RARROW}</a>', n="06")}
    {timeline(limit=3)}
  </div>
</section>

<section class="section section--band" aria-labelledby="method">
  <div class="wrap">
    {head("Method", "How I take an idea to <span class=\"serif\">production</span>.", "method", n="07")}
    {method_table(compact=True)}
  </div>
</section>

{quotes_block(n="08", limit=3, link=True)}

<section class="section" aria-labelledby="notes">
  <div class="wrap">
    {head("Journal", "Notes from building <span class=\"serif\">real</span> products.", "notes", f'<a class="btn btn--ghost" href="/journal.html">Open the journal {RARROW}</a>', "A video series on building my startups, and writing on design and building.", n="09")}
    {post_rows(POSTS[:2])}
  </div>
</section>
{cta()}"""
    desc = ("Product designer who builds, based in Chennai. I help founders worldwide design, build and ship "
            "web apps, mobile apps, MVPs and AI integrations.")
    write("index.html", layout(SITE["name"], desc, body, "/index.html", SITE["about"]["photo"], name="index.html",
                               full_title=f"{SITE['name']} · Product Designer Who Builds, Chennai",
                               jsonld=[person_ld(), service_ld(),
                                       {"@type": "WebSite", "@id": f"{ORIGIN}/#website", "url": f"{ORIGIN}/", "name": SITE["name"], "publisher": {"@id": f"{ORIGIN}/#person"}}]))


HOW = [
    ("Free discovery call", "We talk through the problem, the goal and the constraints. The first call is free."),
    ("Written plan", "Scope, milestones and a fixed price. Nothing starts until you agree to it."),
    ("Build & hand over", "Weekly progress, code in your repository, and a documented handover."),
]


def svc_rows() -> str:
    return '<ol class="svc-rows">' + "".join(
        f"""<li class="reveal"><a class="svc-row" href="/services/{s['slug']}.html"><span class="num">{i:02d}</span>
<span class="svc-row-main"><strong>{e(s['name'])}</strong><span>{e(s['for'])}</span></span>
<span class="svc-row-meta">{e(s['model'])}</span>{RARROW}</a></li>""" for i, s in enumerate(SERVICES, 1)) + "</ol>"


def how_steps() -> str:
    return '<ol class="how">' + "".join(f'<li class="reveal"><span class="num">{i:02d}</span><h3>{e(t)}</h3><p>{e(d)}</p></li>'
                                       for i, (t, d) in enumerate(HOW, 1)) + "</ol>"


def build_services() -> None:
    body = f"""{page_hero("Services", "Product engineering, <span class=\"serif\">scoped</span> up front.",
                    "Seven ways to work together. Every engagement starts with a written plan and a fixed price.",
                    [("Home", "/index.html"), ("Services", "/services.html")],
                    f'<div class="btns reveal">{call_btn()}<a class="btn btn--ghost" href="{BRIEF_HREF}">Send a project brief</a></div>')}
<section class="section section--flush" aria-label="All services"><div class="wrap">{svc_rows()}</div></section>
<section class="section" aria-labelledby="how"><div class="wrap">
  {head("How it works", "Three steps to a start date", "how")}
  {how_steps()}
</div></section>
<section class="section" aria-labelledby="faq"><div class="wrap narrow-l">
  {head("Questions", "Before you get in touch", "faq")}
  {faq()}
</div></section>
{cta()}"""
    write("services.html", layout("Services", "Product engineering services from Chennai for clients worldwide: discovery, MVPs, web and mobile apps, AI integration, product design, audits and fractional help.",
                                  body, "/services.html", "./assets/img/happenous/card-activities.jpg", name="services.html",
                                  full_title=f"Product Engineering & MVP Services · {SITE['name']}",
                                  jsonld=[person_ld(), service_ld(), crumbs_ld([("Home", "/index.html"), ("Services", "/services.html")]),
                                          {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}]))


FAQ = [
    ("Do you work with clients outside India?", "Yes. I'm based in Chennai and work remotely with clients worldwide, subject to availability. Calls are scheduled around your timezone and progress is shared in writing every week."),
    ("Who will actually do the work?", "I do. You work directly with me from discovery to deployment. If a project needs a specialist I don't cover, I'll say so before it starts."),
    ("How do you use AI?", "As a tool for speed, not a substitute for judgement. I use Claude Code and agentic workflows to implement, review and document faster. Architecture, code review, testing and what goes to production are my responsibility."),
    ("Is the first call free?", "Yes. The first discovery call is free. We talk through what you're building and whether I'm the right fit, with no obligation to go further."),
    ("How is pricing decided?", "After a discovery call I send a written plan with scope, milestones and a fixed price for that scope. Retainers have their capacity and boundaries written down."),
    ("Who owns the code and designs?", "You do. Code lives in your repository and designs in your workspace from the start, and everything is handed over with documentation."),
]


def faq() -> str:
    return '<div class="faq">' + "".join(f"<details class=\"reveal\"><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in FAQ) + "</div>"


def build_service(i: int, s: dict) -> None:
    others = [x for x in SERVICES if x is not s]
    trail = [("Home", "/index.html"), ("Services", "/services.html"), (s["name"], f"/services/{s['slug']}.html")]
    proof = " · ".join(f'<a href="/{x}.html">{e(PBY[x]["title"])}</a>' for x in s["proof"] if x in PBY)
    monthly = s["slug"] == "fractional"
    handover = "".join(f'<li class="reveal"><span class="tick" aria-hidden="true">✓</span>{e(x)}</li>' for x in s["handover"])
    phases = "".join(f"""<li class="reveal"><span class="num">{n:02d}</span><h3>{e(t)}</h3><p>{e(d)}</p><p class="phase-out"><span>Output</span>{e(o)}</p></li>"""
                     for n, (t, d, o) in enumerate(s["phases"], 1))
    incl = "".join(f"<li>{e(x)}</li>" for x in s["deliverables"])
    excl = "".join(f"<li>{e(x)}</li>" for x in s["excluded"])
    note = f'<p class="note">{e(s["scope_note"])}</p>' if s.get("scope_note") else ""
    body = f"""{page_hero(f"Service {i:02d}", e(s['name']).replace("&amp;", '<span class="serif">&amp;</span>'), s['problem'], trail,
                    f'<p class="svc-for reveal"><span>For</span>{e(s["for"])}</p><div class="btns reveal">{call_btn()}<a class="btn btn--ghost {ev("Brief Click")}" href="/contact.html?type={quote(s["name"])}#enquiry">Send a brief for this</a></div>')}
<section class="section" aria-labelledby="get">
  <div class="wrap">
    {head("Deliverables", "What you <span class=\"serif\">walk away</span> with", "get", lead=s['receive'])}
    <ul class="handover">{handover}</ul>
  </div>
</section>
<section class="section" aria-labelledby="delivery">
  <div class="wrap">
    {head("Delivery", "How it's <span class=\"serif\">delivered</span>", "delivery", lead="Each phase ends with something you can review before the next one starts." if not monthly else "Set up once, then run month by month.")}
    <ol class="phases">{phases}</ol>
  </div>
</section>
<section class="section" aria-labelledby="scope">
  <div class="wrap">
    {head("Scope", "What's in, what's <span class=\"serif\">out</span>", "scope")}
    <div class="scope">
      <div class="scope-col reveal"><p class="scope-label">Included</p><ul class="ticks ticks--one">{incl}</ul>{note}</div>
      <div class="scope-col reveal"><p class="scope-label">Not included</p><ul class="crosses">{excl}</ul></div>
      <div class="scope-col scope-terms reveal"><p class="scope-label">Engagement</p>
        <dl class="spec">
          <div><dt>Model</dt><dd>{e(s['model'])}</dd></div>
          <div><dt>Timeline</dt><dd>{e(duration(s))}</dd></div>
          <div><dt>Cost</dt><dd>{e(price(s))}</dd></div>
          <div><dt>Updates</dt><dd>{'Monthly review' if monthly else 'Weekly progress, in writing'}</dd></div>
          <div><dt>Ownership</dt><dd>Everything is yours on handover</dd></div>
        </dl>
        {call_btn('Book a discovery call', 'btn btn--block')}
      </div>
    </div>
    {f'<p class="svc-proof reveal"><span>Done before in</span>{proof}</p>' if proof else ''}
  </div>
</section>
<section class="section" aria-label="Other services"><div class="wrap">
  <p class="kicker">Other services</p>
  <ul class="pill-links">{''.join(f'<li><a href="/services/{x["slug"]}.html">{e(x["name"])}</a></li>' for x in others)}</ul>
</div></section>
{cta()}"""
    ld = {"@type": "Service", "name": s["name"], "serviceType": s["name"], "description": f"{s['for']} {s['receive']}",
          "provider": {"@id": f"{ORIGIN}/#person"}, "areaServed": "Worldwide", "url": canonical(f"services/{s['slug']}.html")}
    if COM["publish_prices"]:
        amount = re.sub(r"[^0-9]", "", s["price"].split("/")[0])
        ld["offers"] = {"@type": "Offer", "priceCurrency": COM["currency"], "price": amount, "description": s["price"]}
    write(f"services/{s['slug']}.html", layout(s["name"], s["seo"], body, "/services.html", "./assets/img/stayonmap/card-map.jpg",
                                               name=f"services/{s['slug']}.html", full_title=f"{s['name']} · {SITE['name']}",
                                               jsonld=[person_ld(), ld, crumbs_ld(trail)]))


GROUPS = [
    ("products", "Products I've designed and shipped", "Research, brand, UI and design system, then engineered end to end and running in production."),
    ("client", "Client and company work", "Brand, web and product work for companies and founders, including my own company."),
    ("exercise", "UX case studies", "Research-led UX case studies and timed design sprints that show how I approach a problem. They are not production software."),
]


def build_projects() -> None:
    sections = []
    for key, label, lead in GROUPS:
        items = [p for p in PROJECTS if p.get("group") == key]
        inner = (f'<div class="pcards">{"".join(product_card(p["slug"]) for p in items)}</div>' if key == "products"
                 else f'<div class="grid grid--4">{"".join(card(p) for p in items)}</div>')
        sections.append(f"""<section class="section" aria-labelledby="g-{key}"><div class="wrap">
  {head(label.split(' ')[0] if key != 'products' else 'Production', label, f'g-{key}', lead=lead)}
  {inner}
</div></section>""")
    trail = [("Home", "/index.html"), ("Projects", "/projects.html")]
    body = f"""{page_hero("Projects", "Products, platforms and <span class=\"serif\">brands</span>.",
                    "Two products I designed, engineered and shipped myself, the company I founded to build them, client work, and design case studies that show how I approach a problem.", trail)}
{''.join(sections)}
{cta()}"""
    write("projects.html", layout("Projects", "Product engineering case studies by Sri Gokul Krishnan: StayOnMap and Happenous (architecture, stack, decisions), Cosmonus, Fluid.Work and UX case studies.",
                                  body, "/projects.html", "./assets/img/stayonmap/card-map.jpg", name="projects.html",
                                  full_title=f"Projects & Product Engineering Case Studies · {SITE['name']}",
                                  jsonld=[person_ld(), crumbs_ld(trail)]))


def build_experience() -> None:
    trail = [("Home", "/index.html"), ("Experience", "/experience.html")]
    stack = "".join(f'<div class="cap reveal"><h3>{e(n)}</h3><p class="cap-tools">{e(t)}</p><p>{e(w)}</p></div>' for n, t, w in SITE["stack"])
    d2e = "".join(f'<li class="reveal"><h3>{e(t)}</h3><p>{e(d)}</p></li>' for t, d in SITE["design_to_engineering"])
    ed = SITE["education"]
    body = f"""{page_hero("Experience", "A <span class=\"serif\">multidisciplinary</span> journey.",
                    "Nine years across brand, UX, product design and engineering, now applied end to end as a founder and consultant.", trail)}
<section class="section section--flush" aria-labelledby="timeline"><div class="wrap">
  {head("Professional timeline", "Where I've worked", "timeline")}
  {timeline(full=True)}
  <p class="edu reveal"><span class="kicker">Education</span> {e(ed[0])} · {e(ed[1])} · {e(ed[2])}</p>
</div></section>
<section class="section" aria-labelledby="founder"><div class="wrap split">
  {head("Founder journey", "Why I build my own products", "founder")}
  <div class="prose reveal">
    <p>Designing for clients taught me how products succeed and fail, but always from one side of the handover. In 2026 I decided to own the whole thing: StayOnMap from May, Happenous from September, and Cosmonus Private Limited, incorporated on 11 July 2026, to hold them.</p>
    <p>Running a bootstrapped product company is the reason my consulting is commercially minded. Every decision about scope, infrastructure and tooling is also a decision about cost, and I bring that discipline to client work.</p>
    <p><a href="/cosmonus.html">More about Cosmonus {RARROW}</a></p>
  </div>
</div></section>
<section class="section" aria-labelledby="d2e"><div class="wrap">
  {head("Design → engineering", "How design experience shapes my engineering", "d2e")}
  <ul class="three">{d2e}</ul>
</div></section>
<section class="section" aria-labelledby="caps"><div class="wrap">
  {head("Skills & capabilities", "Tools, and where I actually use them", "caps", lead="Every tool listed here is in use in a production codebase I own. No logo walls.")}
  <div class="caps">{stack}</div>
</div></section>
<section class="section" aria-labelledby="ai"><div class="wrap split">
  {head("AI-native, human-accountable", "How I use AI", "ai")}
  <div class="prose reveal">{''.join(f'<p>{e(p)}</p>' for p in SITE['ai_stance'])}</div>
</div></section>
{cta()}"""
    write("experience.html", layout("Experience", f"{SITE['name']}'s timeline from freelance design in 2017 to founding Cosmonus: AstusX, Kripya Solution, StayOnMap and Happenous, plus skills and stack.",
                                    body, "/experience.html", SITE["about"]["photo"], name="experience.html",
                                    full_title=f"Experience & Skills · {SITE['name']}",
                                    jsonld=[person_ld(), crumbs_ld(trail)]))


def options(items, selected: str = "") -> str:
    return "".join(f'<option value="{e(t)}"{" selected" if t == selected else ""}>{e(t)}</option>' for t in items)


def build_contact() -> None:
    q = SITE["enquiry"]
    trail = [("Home", "/index.html"), ("Contact", "/contact.html")]
    svc_boxes = "".join(f'<label class="check"><input type="checkbox" name="services" value="{e(s["name"])}"> {e(s["name"])}</label>' for s in SERVICES)
    if BOOKING:
        call = f'<p>{e(CFG["booking_note"])}</p><div class="btns">{call_btn("Book on WhatsApp", "btn btn--wa")}</div>'
    else:
        call = f'<p>{e(CFG["booking_note"])}</p><div class="btns"><a class="btn {ev("Discovery Call")}" href="/contact.html?type=Discovery%20call#enquiry" data-preselect="Discovery call">Request a discovery call {RARROW}</a></div>'
    body = f"""{page_hero("Contact", "Let's talk about <span class=\"serif\">what you're building</span>.",
                    "Book a discovery call or send a project brief. I read every brief myself and reply personally.", trail)}
<section class="section section--flush"><div class="wrap contact-grid">
  <div>
    <section class="contact-block reveal" id="call" aria-labelledby="call-h">
      <span class="kicker">01 · Discovery call</span>
      <h2 id="call-h">Book a free discovery call</h2>
      {call}
    </section>
    <section class="contact-block reveal" id="enquiry" aria-labelledby="enq-h">
      <span class="kicker">02 · Project enquiry</span>
      <h2 id="enq-h">Send me your project brief</h2>
      <div class="form-errors" role="alert" tabindex="-1" hidden></div>
      <form class="form {ev('Enquiry Submit')}" name="enquiry" method="POST" action="/.netlify/functions/enquiry" data-netlify="true" netlify-honeypot="company-url" data-enquiry novalidate>
        <input type="hidden" name="form-name" value="enquiry">
        <input type="hidden" name="started" value="">
        <p class="hp"><label>Leave this empty <input name="company-url" tabindex="-1" autocomplete="off"></label></p>
        <div class="field-row">
          <label class="field"><span>Name <em>*</em></span><input name="name" autocomplete="name" required maxlength="100"></label>
          <label class="field"><span>Email <em>*</em></span><input type="email" name="email" autocomplete="email" required maxlength="254"></label>
        </div>
        <div class="field-row">
          <label class="field"><span>Project type</span><select name="project-type" id="project-type">{options(q['project_types'], 'Not sure yet')}</select></label>
          <label class="field"><span>Estimated budget</span><select name="budget">{options(q['budgets'], 'Not decided yet')}</select></label>
        </div>
        <label class="field"><span>Project description <em>*</em></span><textarea name="description" rows="5" required minlength="20" maxlength="5000" placeholder="What are you building, who is it for, and what would a great result look like?"></textarea></label>
        <details class="more-fields">
          <summary>Add more detail <small>optional</small></summary>
          <div class="more-body">
            <div class="field-row">
              <label class="field"><span>Company</span><input name="company" autocomplete="organization" maxlength="120"></label>
              <label class="field"><span>Website</span><input type="url" name="website" inputmode="url" placeholder="https://" maxlength="200"></label>
            </div>
            <div class="field-row">
              <label class="field"><span>Current product stage</span><select name="stage">{options(q['stages'])}</select></label>
              <label class="field"><span>Expected timeline</span><select name="timeline">{options(q['timelines'])}</select></label>
            </div>
            <fieldset class="field"><legend>Services you're interested in</legend><div class="checks">{svc_boxes}</div></fieldset>
            <label class="field"><span>The business problem</span><textarea name="problem" rows="3" maxlength="1000" placeholder="What isn't working today, or what opportunity are you chasing?"></textarea></label>
          </div>
        </details>
        <button class="btn" type="submit">Send project brief {RARROW}</button>
        <p class="form-note">Only used to reply to you. Never shared.</p>
      </form>
    </section>
  </div>
  <aside class="contact-side reveal" aria-label="Other ways to reach me">
    <p class="profile-title">Direct</p>
    <dl class="spec">
      <div><dt>Email</dt><dd><a class="{ev('Contact Click')}" href="mailto:{SITE['email']}">{e(SITE['email'])}</a></dd></div>
      <div><dt>WhatsApp</dt><dd><a class="{ev('WhatsApp Click')}" href="{e(wa_link())}" target="_blank" rel="noopener">Message me</a></dd></div>
      <div><dt>Location</dt><dd>{e(SITE['location'])} · remote worldwide</dd></div>
    </dl>
    <h2 class="side-title">What happens next</h2>
    <ol class="next-steps">
      <li><strong>I read your brief</strong><span>and reply personally, with any questions.</span></li>
      <li><strong>We talk it through</strong><span>on a free call, scheduled around your timezone.</span></li>
      <li><strong>You get a written plan</strong><span>with scope, milestones and a fixed price, before any work starts.</span></li>
    </ol>
  </aside>
</div></section>"""
    write("contact.html", layout("Contact", "Book a discovery call or send a project brief: product engineering, MVPs, web and mobile apps, AI integration and audits. Based in Chennai, working worldwide.",
                                 body, "/contact.html", name="contact.html", whatsapp=False,
                                 full_title=f"Book a Discovery Call · {SITE['name']}",
                                 jsonld=[person_ld(), crumbs_ld(trail), {"@type": "ContactPage", "url": canonical("contact.html")}]))


def build_thanks() -> None:
    body = f"""<section class="wrap notfound">
  <span class="kicker">Brief received</span>
  <h1>Thank <span class="serif">you</span>.</h1>
  <p class="lead">Your project brief has reached me. I'll read it and reply by email with questions and a suggested next step.</p>
  <div class="btns"><a class="btn" href="/projects.html">Look at more work</a><a class="btn btn--ghost" href="/journal.html">Read the journal</a></div>
</section>"""
    write("thanks.html", layout("Thank you", "Your project brief was sent.", body, name="thanks.html", index=False, whatsapp=False))


def build_about() -> None:
    a = SITE["about"]
    trail = [("Home", "/index.html"), ("About", "/aboutme.html")]
    socials = "".join(f'<li><a href="{u}" rel="me noopener" target="_blank">{n}</a></li>' for n, u in SITE["social"])
    body = f"""{page_hero("About", "Designer, engineer and <span class=\"serif\">founder</span>.", "", trail)}
<section class="section section--flush"><div class="wrap about-grid">
  <div class="prose reveal">{''.join(f'<p>{e(p)}</p>' for p in a['intro'])}
    <blockquote>{e(SITE['philosophy'])}</blockquote>
    <h2>Work with me</h2>
    <p>I take on a small number of engagements at a time so each one gets my full attention. <a href="/services.html">See the services</a>, <a href="{e(CALL_HREF)}"{CALL_ATTR}>book a discovery call</a>, or email <a href="mailto:{SITE['email']}">{e(SITE['email'])}</a>.</p>
    <ul class="contact-list">{socials}</ul>
  </div>
  <div class="about-photo reveal">{img(a['photo'], f"Portrait of {SITE['name']}", eager=True, width=900)}</div>
</div></section>
{quotes_block()}
{cta()}"""
    write("aboutme.html", layout("About", f"About {SITE['name']}: AI-native product designer and full-stack engineer in Chennai, founder of Cosmonus and builder of StayOnMap and Happenous.",
                                 body, "/aboutme.html", a["photo"], name="aboutme.html",
                                 jsonld=[person_ld(), crumbs_ld(trail), {"@type": "ProfilePage", "url": canonical("aboutme.html"), "mainEntity": {"@id": f"{ORIGIN}/#person"}}]))


APPS = {
    "stayonmap": {"url": "https://www.stayonmap.com", "os": "Web, Android", "install": "https://play.google.com/store/apps/details?id=com.stayonmap.app"},
    "happenous": {"url": "https://happenous.com", "os": "Android", "install": "https://play.google.com/store/apps/details?id=com.happenous.app"},
}
COSMONUS_LD = {"@type": "Organization", "@id": f"{ORIGIN}/#cosmonus", "name": "Cosmonus Private Limited", "url": "https://www.cosmonus.com",
               "foundingDate": "2026-07-11", "founder": {"@id": f"{ORIGIN}/#person"},
               "address": {"@type": "PostalAddress", "addressLocality": "Chennai", "addressCountry": "IN"}}


def build_project(p: dict) -> None:
    d = CASE[p["slug"]]
    meta = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in d.get("meta", []))
    links = []
    for ln in d.get("links", []):
        label, href = (ln if isinstance(ln, list) else ["View prototype", ln])
        links.append(f'<a class="btn{" btn--ghost" if links else ""} {ev("Live Product Click")}" href="{e(href)}" target="_blank" rel="noopener">{e(label)} {ARROW}</a>')
    hero = d.get("hero") or p["card"]
    cover = (f'<video src="{e(url(hero))}" autoplay muted loop playsinline aria-label="{e(p["title"])} preview"></video>' if hero.endswith((".webm", ".mp4"))
             else img(hero, f"{p['title']} product screens", eager=True, width=2000))
    secs = list(d["sections"])
    if d.get("summary"):
        secs.insert(0, {"heading": "Executive summary", "body": [{"p": d["summary"]}]})
    toc = "".join(f'<li><a href="#s{n:02d}"><span>{n:02d}</span>{e(x["heading"])}</a></li>' for n, x in enumerate(secs, 1))
    sections = "".join(f"""<section class="case-section" id="s{n:02d}">
  <h2 class="reveal"><span class="num">{n:02d}</span>{e(s['heading'])}</h2>
  <div class="prose reveal">{blocks(s['body'], s.get('layout', ''))}</div>
</section>""" for n, s in enumerate(secs, 1))
    note = ('<p class="note reveal">Design case study: this shows research and UX process. It is not production software.</p>'
            if p.get("group") == "exercise" else "")
    slugs = [x for x in PROJECTS if x.get("slug")]
    nxt = slugs[(slugs.index(p) + 1) % len(slugs)]
    trail = [("Home", "/index.html"), ("Projects", "/projects.html"), (p["title"], f"/{p['slug']}.html")]
    body = f"""<article>
<header class="case-hero"><div class="wrap">
  {crumbs(trail)}
  <h1 class="reveal">{e(d['title'])}</h1>
  <p class="tagline reveal">{e(d.get('tagline') or p['summary'])}</p>
  <dl class="meta reveal">{meta}</dl>
  {f'<div class="btns reveal">{"".join(links)}</div>' if links else ''}
  {note}
</div></header>
<div class="wrap"><div class="case-cover reveal">{cover}</div>
{f'<nav class="toc reveal" aria-label="On this page"><p class="kicker">On this page</p><ol>{toc}</ol></nav>' if len(secs) > 6 else ''}</div>
<div class="wrap">{sections}</div>
</article>
<div class="wrap"><a class="next-project reveal" href="/{nxt['slug']}.html"><span class="kicker">Next project</span><span class="big">{e(nxt['title'])} →</span></a></div>
{cta("Want something like this built for your company?")}"""
    ld = {"@type": "CreativeWork", "name": d["title"], "headline": d.get("tagline") or p["summary"], "description": p["summary"],
          "url": canonical(f"{p['slug']}.html"), "image": f"{ORIGIN}{url(p['card'])}", "creator": {"@id": f"{ORIGIN}/#person"}}
    extra = []
    if p["slug"] in APPS:
        a = APPS[p["slug"]]
        extra.append({"@type": "SoftwareApplication", "name": p["title"], "url": a["url"], "operatingSystem": a["os"],
                      "applicationCategory": "LifestyleApplication", "description": p["summary"], "image": f"{ORIGIN}{url(p['card'])}",
                      "author": {"@id": f"{ORIGIN}/#person"}, "publisher": {"@id": f"{ORIGIN}/#cosmonus"}, **({"installUrl": a["install"]} if a.get("install") else {})})
        ld["about"] = {"@type": "SoftwareApplication", "name": p["title"], "url": a["url"]}
    if p["slug"] == "cosmonus":
        extra.append(COSMONUS_LD)
    write(f"{p['slug']}.html", layout(p["title"], f"{p['title']} case study: {p['summary']}", body, "/projects.html", p["card"],
                                      name=f"{p['slug']}.html", full_title=f"{p['title']} case study · {SITE['name']}",
                                      jsonld=[person_ld(), ld, crumbs_ld(trail)] + extra))


VIDEOS = SITE.get("videos", {"items": []})
YT = [v for v in VIDEOS.get("items", []) if v.get("youtube")]


def video_card(n: int, v: dict) -> str:
    dur = f'<span class="sep"></span><span>{e(v["duration"])}</span>' if v.get("duration") else ""
    meta = f'<div class="post-meta"><span class="cat">Episode {n:02d}</span><span class="sep"></span><time datetime="{e(v["date"])}">{fmt_date(v["date"])}</time>{dur}</div>'
    if v.get("youtube"):
        vid = e(v["youtube"])
        frame = (f'<a class="vplay" href="https://www.youtube.com/watch?v={vid}" data-yt="{vid}" target="_blank" rel="noopener" aria-label="Play: {e(v["title"])}">'
                 f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy" decoding="async" width="480" height="360">'
                 f'<span class="vplay-btn" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="currentColor"/></svg></span></a>')
    else:
        poster = f' poster="{e(url(v["poster"]))}"' if v.get("poster") else ""
        frame = f'<video src="{e(url(v["src"]))}" controls preload="none" playsinline{poster}></video>'
    return f"""<article class="vcard reveal"><div class="vframe">{frame}</div>
  <div class="vbody">{meta}<h3>{e(v['title'])}</h3><p>{e(v.get('summary', ''))}</p></div></article>"""


def videos_block() -> str:
    items = VIDEOS.get("items", [])
    if items:
        return '<div class="vgrid">' + "".join(video_card(len(items) - i, v) for i, v in enumerate(sorted(items, key=lambda x: x["date"], reverse=True))) + "</div>"
    follow = "".join(f'<a href="{u}" rel="me noopener" target="_blank">{n}</a>' for n, u in SITE["social"] if "youtube.com" not in u)
    return f"""<div class="vempty reveal">
  <div class="vempty-art" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="currentColor"/></svg></div>
  <div class="vempty-body"><p class="get-kicker">Coming soon</p><h3>The first episodes are on their way.</h3><p>{e(VIDEOS.get('intro', ''))}</p>
  {f'<div class="btns"><a class="btn {ev("YouTube Click")}" href="{e(VIDEOS["channel_url"])}" target="_blank" rel="noopener">Subscribe on YouTube {ARROW}</a></div>' if VIDEOS.get("channel_url") else ""}
  <p class="vempty-follow"><span>Also on</span>{follow}</p></div>
</div>"""


def build_journal() -> None:
    used = [c for c in SITE["writing"]["categories"] if any(c in p.get("categories", []) for p in POSTS)]
    filt = ('<div class="filters reveal" role="group" aria-label="Filter writing by category"><button class="chip" type="button" data-filter="all" aria-pressed="true">All</button>'
            + "".join(f'<button class="chip" type="button" data-filter="{e(c)}" aria-pressed="false">{e(c)}</button>' for c in used) + "</div>")
    n_vid = len(VIDEOS.get("items", []))
    trail = [("Home", "/index.html"), ("Journal", "/journal.html")]
    jump = (f'<nav class="jump reveal" aria-label="Journal sections"><a href="#videos">Videos <span>{n_vid if n_vid else "soon"}</span></a>'
            f'<a href="#writing">Writing <span>{len(POSTS)}</span></a></nav>')
    body = f"""{page_hero("Journal", "Building in <span class=\"serif\">public</span>.",
                    "Notes and videos from designing and building StayOnMap, Happenous and Cosmonus, and what I learn along the way.", trail, jump)}
<section class="section" id="videos" aria-labelledby="videos-h"><div class="wrap">
  {head("Videos", e(VIDEOS.get('title', 'Building my startups')) + ", on <span class=\"serif\">video</span>.", "videos-h", n="01")}
  {videos_block()}
</div></section>
<section class="section" id="writing" aria-labelledby="writing-h"><div class="wrap">
  {head("Writing", "Notes from building <span class=\"serif\">real</span> products.", "writing-h", n="02")}
  {filt}{post_rows(POSTS, filterable=True)}
</div></section>
{cta()}"""
    ld = [person_ld(), crumbs_ld(trail), {"@type": "Blog", "name": f"{SITE['name']} · Journal", "url": canonical("journal.html"), "author": {"@id": f"{ORIGIN}/#person"}}]
    for v in YT:
        ld.append({"@type": "VideoObject", "name": v["title"], "description": v.get("summary", v["title"]), "uploadDate": v["date"],
                   "thumbnailUrl": f"https://i.ytimg.com/vi/{v['youtube']}/hqdefault.jpg", "embedUrl": f"https://www.youtube-nocookie.com/embed/{v['youtube']}",
                   "url": f"https://www.youtube.com/watch?v={v['youtube']}", "creator": {"@id": f"{ORIGIN}/#person"}})
    write("journal.html", layout("Journal", f"The journal of {SITE['name']}: writing and videos on designing and building StayOnMap, Happenous and Cosmonus, and building in public.",
                                 body, "/journal.html", POSTS[0]["cover"], name="journal.html", full_title=f"Journal: Writing & Videos · {SITE['name']}", jsonld=ld))

def build_post(p: dict) -> None:
    secs = []
    for s in p["sections"]:
        h2 = f"<h2>{e(s['heading'])}</h2>" if s["heading"] else ""
        secs.append(h2 + blocks(s["body"]))
    others = [x for x in POSTS if x is not p][:2]
    tags = "".join(f'<span class="tag">{e(t)}</span>' for t in p.get("tags", []))
    trail = [("Home", "/index.html"), ("Journal", "/journal.html"), (p["title"], f"/{p['file']}")]
    body = f"""<article>
<header class="article-head"><div class="wrap narrow">
  {crumbs(trail)}
  <h1 class="reveal">{e(p['title'])}</h1>
  <p class="lead reveal">{e(p['summary'])}</p>
  <div class="post-meta reveal"><span>{e(SITE['name'])}</span><span class="sep"></span><time datetime="{p['date']}">{fmt_date(p['date'])}</time><span class="sep"></span><span>{read_time(p)} min read</span></div>
</div></header>
<div class="wrap"><div class="article-cover reveal">{img(p['cover'], '', eager=True, width=2000)}</div>
<div class="article prose">{''.join(secs)}<div class="tags">{tags}</div>
<aside class="article-cta"><p><strong>Building something similar?</strong> I help founders and teams design, engineer and ship products like this.</p><div class="btns">{call_btn('Book a discovery call', 'btn btn--sm')}<a class="btn btn--sm btn--ghost" href="/services.html">See services</a></div></aside>
</div></div>
</article>
<section class="section"><div class="wrap">{head("Keep reading", "More notes", "more")}{post_rows(others)}</div></section>"""
    ld = {"@type": "BlogPosting", "headline": p["title"], "description": p["summary"], "datePublished": p["date"], "dateModified": p["date"],
          "url": canonical(p["file"]), "mainEntityOfPage": canonical(p["file"]), "image": f"{ORIGIN}{url(p['cover'])}",
          "author": {"@id": f"{ORIGIN}/#person"}, "publisher": {"@id": f"{ORIGIN}/#person"},
          "keywords": ", ".join(p.get("tags", [])), "articleSection": ", ".join(p.get("categories", [])), "wordCount": words(p["sections"])}
    write(p["file"], layout(p["title"], p["summary"], body, "/journal.html", p["cover"], name=p["file"], og_type="article",
                            jsonld=[person_ld(), ld, crumbs_ld(trail)]))


def build_404() -> None:
    body = """<section class="wrap notfound">
  <span class="kicker">Page not found</span>
  <h1>4<span class="serif">0</span>4</h1>
  <p class="lead">That page doesn't exist, or it moved. Try the home page, the services, or my work.</p>
  <div class="btns"><a class="btn" href="/index.html">Back home</a><a class="btn btn--ghost" href="/services.html">Services</a><a class="btn btn--ghost" href="/projects.html">Projects</a></div>
</section>"""
    write("404.html", layout("Page not found", "This page doesn't exist.", body, index=False))


# ---------------------------------------------------------------- Netlify files
def build_netlify() -> None:
    write("_redirects", """# Generated by _build/build.py
# Old URLs keep working (301 = permanent, passes search ranking).
/work                 /projects            301!
/work.html            /projects            301!
/blog                 /journal             301!
/blog.html            /journal             301!
/traffic%20monitoring.html  /traffic-monitoring  301!
/traffic%20monitoring       /traffic-monitoring  301!
# Source, build and tooling folders are not part of the site (draft prices live in _build).
/_build/*             /404                 404!
/netlify/*            /404                 404!
/.vscode/*            /404                 404!
/.claude/*            /404                 404!
""")
    plaus = "https://plausible.io" if CFG["analytics"].get("plausible_domain") else ""
    yt_img, yt_frame = ("https://i.ytimg.com", "frame-src https://www.youtube-nocookie.com") if YT else ("", "frame-src 'none'")
    csp = "; ".join([
        "default-src 'self'",
        f"script-src 'self' {csp_hash(THEME_JS)} {plaus}".strip(),
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
        "font-src 'self' https://fonts.gstatic.com",
        f"img-src 'self' data: {yt_img}".strip(),
        yt_frame,
        "media-src 'self'",
        f"connect-src 'self' {plaus}".strip(),
        "form-action 'self'",
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "object-src 'none'",
        "upgrade-insecure-requests",
    ])
    write("_headers", f"""# Generated by _build/build.py
/*
  Content-Security-Policy: {csp}
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()
  Cross-Origin-Opener-Policy: same-origin
/assets/site/*
  Cache-Control: public, max-age=31536000, immutable
/assets/img/*
  Cache-Control: public, max-age=604800
""")
    # The enquiry function validates against the same lists the form shows.
    q = SITE["enquiry"]
    opts = {"projectTypes": q["project_types"], "stages": q["stages"], "budgets": q["budgets"], "timelines": q["timelines"],
            "services": [s["name"] for s in SERVICES]}
    out = ROOT / "netlify" / "functions" / "enquiry-options.json"
    out.write_text(json.dumps(opts, indent=2, ensure_ascii=False) + "\n")
    print("  wrote netlify/functions/enquiry-options.json")


# Search and AI-answer crawlers: allowed. They index pages to show and cite them in answers.
SEARCH_BOTS = ["Googlebot", "Bingbot", "Applebot", "DuckDuckBot", "OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "Claude-User",
               "PerplexityBot", "Perplexity-User"]
# AI training crawlers: blocked (owner decision, 2026-11-29). Google-Extended and Applebot-Extended only control
# training; blocking them does not remove the site from Google Search, AI Overviews or Apple search.
TRAINING_BOTS = ["GPTBot", "ClaudeBot", "anthropic-ai", "Google-Extended", "Applebot-Extended", "CCBot", "meta-externalagent",
                 "Bytespider", "cohere-training-data-crawler", "Amazonbot"]


def live_features(slug: str) -> list[str]:
    d = CASE[slug]
    return [f for f, st in next(b["status"] for sec in d["sections"] for b in sec["body"] if "status" in b) if st == "live"]


def build_llms() -> None:
    """llms.txt (llmstxt.org): a plain summary AI assistants and answer engines can read and cite.
    Only published facts go here; draft prices are never included unless publish_prices is on."""
    name, h = SITE["name"], SITE["hero"]
    svc = "\n".join(f"- [{s['name']}]({ORIGIN}/services/{s['slug']}): {s['for']}" for s in SERVICES)
    prods = "\n".join(f"- [{PBY[x]['title']} case study]({canonical(x + '.html')}): {PBY[x]['summary']}" for x in ("stayonmap", "happenous", "cosmonus"))
    posts = "\n".join(f"- [{p['title']}]({canonical(p['file'])}): {p['summary']}" for p in POSTS)
    short = f"""# {name}

> {name} is an {SITE['role'].lower().replace('ai-native', 'AI-native')} based in Chennai, India, and the founder of Cosmonus Private Limited. {name} works with founders and businesses worldwide to design, engineer and ship web and mobile products, from product discovery to production deployment.

- Design practice: 9+ years across brand, UX, product and design-system work (since 2017), plus end-to-end engineering of two shipped products (2026).
- Products designed, built and shipped end to end: StayOnMap (web and Android, live in seven Indian states) and Happenous (Android, live on Google Play in twenty Indian cities).
- Stack in production: React, Vite, Expo / React Native, Node.js, Express, TypeScript, Prisma, PostgreSQL, PostGIS, Redis, Socket.IO, Google Cloud.
- Works AI-natively (Claude Code, agentic workflows, LLM integrations) while keeping architecture, review, testing and releases human-owned.
- Engagements start with a discovery call and a written plan with a fixed price. Clients own all code and designs.
- Contact: {SITE['email']} · {ORIGIN}/contact
- Profiles: {' · '.join(f'{n}: {u}' for n, u in SITE['social'])}

## Services
{svc}

## Products and case studies
{prods}

## Pages
- [Home]({ORIGIN}/): overview, services, products, experience, testimonials
- [Services]({ORIGIN}/services): all engagements and how they run
- [Projects]({ORIGIN}/projects): products, client work and design case studies
- [Experience]({ORIGIN}/experience): professional timeline, skills and stack
- [Journal]({ORIGIN}/journal): writing and videos on building StayOnMap, Happenous and Cosmonus
- [About]({ORIGIN}/aboutme)
- [Contact]({ORIGIN}/contact): book a discovery call or send a project brief

## Writing
{posts}

## Optional
- [Full detail for AI assistants]({ORIGIN}/llms-full.txt)
"""
    write("llms.txt", short)

    parts = [short.split("## Services")[0].strip(), "## Services in detail"]
    for s in SERVICES:
        parts.append(f"""### {s['name']}
URL: {ORIGIN}/services/{s['slug']}
For: {s['for']}
Problem: {s['problem']}
Outcome: {s['receive']}
Engagement model: {s['model']}
Timeline: {duration(s)}
Cost: {price(s)}
Deliverables: {', '.join(s['deliverables'])}
Handover: {', '.join(s['handover'])}
Delivery phases: {' → '.join(f"{t} ({o})" for t, _, o in s['phases'])}
Not included: {'; '.join(s['excluded'])}""")
    if VIDEOS.get("items"):
        parts.append("## Videos\n" + "\n".join(f"- {v['title']} ({v['date']}): {v.get('summary', '')}" for v in VIDEOS["items"]))
    parts.append("## Products")
    for x in ("stayonmap", "happenous"):
        meta = dict(CASE[x]["meta"])
        parts.append(f"""### {PBY[x]['title']}
URL: {APPS[x]['url']} · Case study: {canonical(x + '.html')}
Summary: {CASE[x]['summary']}
Status: {meta.get('Status', '')} · Platforms: {meta.get('Platforms') or meta.get('Platform', '')} · Market: {meta.get('Market', '')}
Live features: {'; '.join(live_features(x))}
Stack: {', '.join(PBY[x].get('engineering', []))}""")
    parts.append("## Experience")
    parts += [f"- {x['when']}: {x['role']}, {x['org']}." + (f" {x['text']}" if x['text'] else "") for x in SITE["experience"]]
    parts.append(f"- Education: {', '.join(SITE['education'])}")
    parts.append("## How AI is used\n" + " ".join(SITE["ai_stance"]))
    parts.append("## Frequently asked questions\n" + "\n".join(f"Q: {q}\nA: {a}" for q, a in FAQ))
    parts.append("## Client testimonials (verbatim)\n" + "\n".join(f'- "{q}" ({n}, {r})' for q, n, r, *_ in SITE["testimonials"]))
    write("llms-full.txt", "\n\n".join(parts) + "\n")


def build_seo_files() -> None:
    today = date.today().isoformat()
    rows = []
    for n, image in PAGES:
        im = f"\n    <image:image><image:loc>{ORIGIN}{e(url(image))}</image:loc></image:image>" if image else ""
        rows.append(f"  <url><loc>{canonical(n)}</loc><lastmod>{today}</lastmod>{im}</url>\n")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + "".join(rows) + "</urlset>\n")
    allow = "".join(f"User-agent: {b}\n" for b in SEARCH_BOTS)
    block = "".join(f"User-agent: {b}\n" for b in TRAINING_BOTS)
    write("robots.txt", f"""# Search engines and AI search/answer assistants are welcome; see /llms.txt for a plain summary.
# AI training crawlers are not.
{allow}Allow: /
Disallow: /_build/
Disallow: /netlify/

{block}Disallow: /

User-agent: *
Allow: /
Disallow: /_build/
Disallow: /netlify/

Sitemap: {ORIGIN}/sitemap.xml
""")


if __name__ == "__main__":
    print("Building site")
    build_index()
    build_services()
    for i, s in enumerate(SERVICES, 1):
        build_service(i, s)
    build_projects()
    build_experience()
    build_contact()
    build_thanks()
    build_about()
    for p in PROJECTS:
        if p.get("slug"):
            build_project(p)
    build_journal()
    for p in POSTS:
        build_post(p)
    build_404()
    build_netlify()
    build_llms()
    build_seo_files()
    for old in ("work.html", "traffic monitoring.html", "blog.html"):
        if (ROOT / old).exists():
            (ROOT / old).unlink()
            print("  removed", old, "(301 in _redirects)")
    if MISSING:
        print("\nMissing files referenced by content:")
        for m in sorted(set(MISSING)):
            print("  ", m)
        raise SystemExit(1)
    print("Done.")
