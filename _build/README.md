# srigokulkrishnan.com: how the site works

Every page is generated. Don't edit the `.html` files, `_headers`, `_redirects`, `sitemap.xml` or
`robots.txt` in the repo root by hand; the next build overwrites them.

```
python3 _build/build.py          # needs Python 3.9+, and Pillow for image sizes + WebP copies
python3 -m http.server 8000      # preview at http://127.0.0.1:8000 (the form needs `netlify dev`)
```

## Positioning

**AI-Native Product Designer & Design Engineer**: a product designer who builds. Design leads, and
engineering is the differentiator ("I design it, and I can build and ship it too"). Independent,
founder of Cosmonus Private Limited, based in Chennai and working with clients worldwide.

Every claim on the site must be traceable to a record: the résumé (`assets/img/Gokul.pdf`), the
product repositories, or a client's own words. No invented users, revenue, metrics or testimonials.

**Home page order:**
1. Hero, with a work mosaic
2. 01 Selected work
3. 02 About
4. 03 Track record
5. 04 Services, starting with the outcomes strip
6. 05 "Design, then build" (the product proof)
7. 06 Process
8. 07 Testimonials
9. 08 Writing
10. Call to action

The full timeline and skills are on the About page (`#experience`, `#skills`); there is no separate Experience page.

## Information architecture

| Page | File | Purpose |
|---|---|---|
| Home | `index.html` | 11 sections: availability, hero + profile, proof, services, products, layers, experience, method, testimonials, writing, CTA |
| Services | `services.html` + `services/<slug>.html` | Overview and one landing page per service (SEO + conversion) |
| Projects | `projects.html` (`/work` → 301) | Products, client work, design case studies |
| Case studies | `<slug>.html` | StayOnMap, Happenous and Cosmonus use the engineering format (summary, users, challenges, architecture, stack, features with status, decisions, testing, outcomes, lessons, roadmap) |
| Journal | `journal.html` (`/blog` → 301), `post-*.html`, `blog-post.html` | Writing (category filters) and Videos; post URLs unchanged |
| About | `aboutme.html` (`/experience` → 301 to `#experience`) | Story, philosophy, work with me, then the experience sections: timeline (`#experience`), founder journey, design → engineering, skills (`#skills`), AI stance, testimonials |
| Contact | `contact.html` | Discovery call + project enquiry form |

Funnel: search / LinkedIn / referrals → landing page → services, projects, writing → proof and
testimonials → discovery call or brief → written plan → engagement. Every page ends in the same CTA.

## Content management (`_build/content`)

- **`site.json`** holds all words and settings:
  - `settings.availability`: `enabled`, `text` and `cta` for the top bar. Set `enabled: false` when you're fully booked.
  - `settings.booking_url`: empty means "Book a call" opens the enquiry form with *Discovery call* preselected. Paste a Cal.com or Calendly URL and every booking button links there instead.
  - `settings.commercial`: `publish_prices` / `publish_durations`, both **false** until you approve them. While false, cards show `unpublished_label` and "Agreed in the written plan". The draft figures stay in `services[].price` and `.duration`.
  - `settings.analytics.plausible_domain`: empty means no analytics script.
  - `services`, `layers`, `stack`, `experience`, `method`, `proof`, `profile`, `testimonials`, `projects`, `enquiry` (form options), `writing` (categories and planned topics), `social`, `email`, `phone`.
- **`projects/<slug>.json`**: one case study each. Optional `summary` becomes the Executive summary.
- **`posts/<slug>.json`**: one article each. It's published as `post-<slug>.html`. Add `categories` from `site.json → writing.categories`.
- **Videos** (Journal → Videos) live in `site.json → videos`. Set `channel_url` once the YouTube channel exists. Add each episode to `items`:
  ```json
  { "title": "Why StayOnMap starts with a map", "date": "2027-01-10", "youtube": "VIDEO_ID",
    "summary": "One sentence on what the episode covers.", "duration": "12:34" }
  ```
  For a self-hosted file, use `"src": "./assets/video/ep1.mp4"` and an optional `"poster"` instead of `"youtube"`. While `items` is empty, the page shows a "coming soon" panel with your social links.
  - YouTube players load only when someone presses play, using the privacy-enhanced `youtube-nocookie.com`. The build adds YouTube to the security policy only once a YouTube episode exists.
  - Each episode is also added as `VideoObject` structured data and to `llms-full.txt`.

Content blocks in a section's `body`: `p`, `sub`, `list`, `quote`, `img` (+`caption`), `video`,
`gallery`, `swatches`, `steps`, `pairs`, `status` (`[feature, "live" | "gated" | "planned"]`) and
`diagram` (`[[tier, [nodes…]], …]`).

To add a project, add an entry to `projects` in `site.json`, then add `content/projects/<slug>.json`.
To add a service, add an entry to `services`; its landing page, nav, footer, form checkbox and schema follow automatically.
The build stops with an error if any referenced image is missing.

## Draft service pricing (not published)

| Service | Duration | From |
|---|---|---|
| Product Discovery & Strategy | 1–2 weeks | $750 |
| Product Design & Design Systems | 2–4 weeks | $1,500 |
| MVP & Product Engineering | 4–10 weeks | $5,000 |
| Web & Mobile Application Development | 4–12 weeks | $4,000 |
| AI Integration & Workflow Automation | 2–6 weeks | $2,000 |
| Product & Architecture Audit | 1–2 weeks | $1,000 |
| Fractional Product Engineering | monthly | $3,000 / month |

To publish, set `publish_prices` and/or `publish_durations` to `true` and rebuild. Published prices
are also added to each service's JSON-LD `Offer`. `_build/` is blocked from public access by
`_redirects`, so the draft figures can't be read on the live site.

## Design system (`assets/site/site.css`)

- **Frame layout:** one content column (max 1240px) with 1px vertical rails at its edges. Each section has a hairline above and below, with an empty 40px strip between sections. Inside a section, content is a grid of square cells divided by hairlines. The "Frame theme" block at the end of the CSS controls this.
- **Tokens:** a calm off-white palette (`--bg` #f8f7f4) with ink #171715, hairlines #dbd8d0 and one primary colour, jade: deep jade #007A52 for text and buttons (#3fcf95 in the dark theme), with classic jade #00A86B only in gradients, glows and the hero swash. No pink. The call-to-action block uses `--art-*` tokens, so the whole palette changes from the top of `site.css`. The site opens in the light theme; dark is only switched on with the header toggle and remembered per browser. All corners are square.
- **Art direction:** faint paper grain over the page, two slow jade glows behind the home hero, a hand-drawn swash under the hero's accent word, accent words in a jade gradient, a full jade call-to-action block, and buttons and cards that lift off an offset shadow on hover. All motion stops under `prefers-reduced-motion`.
- **Type:** Space Grotesk for headings, Inter for body text, Instrument Serif italic for accent words (`.serif` spans in the content, shown in the jade gradient), and JetBrains Mono for labels, specs, dates and tags. Section labels are small uppercase letter-spaced text.
- **Components:**
  - announcement bar, breadcrumbs
  - profile spec panel, proof cells
  - service index and service rows
  - product frames, layer diagram, timeline
  - method cells, testimonial cells, post rows, card cells
  - FAQ, form, and a light bordered call to action
- **Accessibility:**
  - one `h1` per page and a skip link
  - visible focus, and AA-contrast tokens in both themes
  - reduced motion respected
  - the mobile menu closes on Escape
  - form errors are announced and linked to their fields

## Lead capture (`netlify/functions/enquiry.mjs`)

1. The form posts to `/.netlify/functions/enquiry`. JavaScript is optional: with JS the page shows errors inline; without it the server redirects back with `?e=` codes.
2. The function enforces a 20 KB body limit, a honeypot (`company-url`) and a minimum fill time. A rate limit of 5 per 10 minutes per IP applies, but only per warm instance, so treat it as best effort.
3. It then runs server-side validation against `enquiry-options.json`, which the build generates from `site.json`.
4. Only validated fields are forwarded to Netlify Forms (form name `enquiry`). Netlify Forms stores them, runs its spam filter and sends notifications.
5. If forwarding fails, the visitor sees an error. They never see a false "thank you".

**After deploying:** in Netlify → Forms, confirm the `enquiry` form was detected and set up the
email notification. The old `project` form stops receiving submissions.

## SEO and AI search

**Search engines**
- Unique titles (≤ 65 characters) and descriptions (about 110–165).
- Canonical URLs without `.html`.
- `robots` meta with `max-image-preview:large`, plus Open Graph and Twitter cards.
- Breadcrumbs, both visible and as `BreadcrumbList`.
- JSON-LD on every page:
  - `Person`, with occupation, skills, languages, education and `sameAs`
  - `ProfessionalService`, with an offer catalogue
  - `Service` on each service page
  - `FAQPage` on Services
  - `SoftwareApplication` for StayOnMap and Happenous
  - `Organization` for Cosmonus
  - `CreativeWork`, `Blog` / `BlogPosting`, `ContactPage`, `ProfilePage`
- `sitemap.xml` includes image entries. `robots.txt` blocks only `/_build/` and `/netlify/`.
- Target intents are covered by the service pages: product engineering consultant India, MVP development consultant, AI integration / automation consultant, fractional product engineer, React and Node.js consultant.

**AI assistants and answer engines (ChatGPT, Claude, Perplexity, Google AI)**
- `llms.txt`: a short, factual summary with links (see llmstxt.org). `llms-full.txt` adds full service details, delivery phases, products, experience, FAQ and verbatim testimonials. Both are generated from `site.json`, so they never drift from the site. Draft prices are never included unless published.
- `robots.txt` explicitly welcomes the major AI crawlers (GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended and others). To opt out of AI training, remove them from `AI_CRAWLERS` in `build.py`.
- Content is written answer-first: each page states who, what and where in plain sentences that an assistant can quote.

**After deploying**
1. Add the site to Google Search Console and Bing Webmaster Tools.
2. Submit `/sitemap.xml`.
3. Check the structured data with Google's Rich Results Test.

## Motion

- One easing curve throughout.
- Elements fade and rise slightly as they scroll in, and siblings are staggered 60 ms apart.
- Pages cross-fade into each other (CSS view transitions, in supporting browsers).
- The service accordion and FAQ ease open, and hover states are consistent across the site.
- Nothing loops except one slow pulse on the availability dot.
- Everything is switched off under `prefers-reduced-motion`.
- Numbers are never animated, so crawlers always read the real figures.

## Security headers (`_headers`)

- Content-Security-Policy: scripts only from self, plus the hashed inline theme snippet (and Plausible when enabled).
- `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy` and `Permissions-Policy`.
- Long caching for `/assets/site/*`. CSS and JS URLs carry a content hash, so changes bust the cache.

## Analytics (recommended: Plausible)

1. Create the site in Plausible.
2. Set `settings.analytics.plausible_domain` and rebuild. The CSP is updated automatically.
3. These events are already tagged in the markup: `Discovery Call`, `Brief Click`, `Enquiry Submit`, `Services Click`, `Case Study Click`, `Live Product Click`, `Contact Click`, `WhatsApp Click`, `Announcement CTA`. Service page visits and case-study views come from pageviews by path.
4. Plausible records no cookies and no personal data.

Judge the site by qualified enquiries, not pageviews.

## Deployment

The site is hosted on Netlify, which serves the repo root (`netlify.toml`). Run the build, commit the
output and push. Check a deploy preview before merging to `master`. In particular, check that
`/services` and `/services/mvp` both resolve and that the enquiry form submits.

## Still open

- **Booking link:** add a Cal.com or Calendly URL.
- **Pricing and durations:** approve them, then publish.
- **Analytics:** create the Plausible account.
- **Facts to confirm:** dates and role at Bitfumes (currently grouped under freelance work); what happened between Apr 2024 and May 2026; whether "Lessons learned" in the case studies reads as you'd say it.
- **StayOnMap docs:** `docs/architecture.md` says the mobile app is "not yet published to app stores", but the case study links Google Play. Update whichever is out of date.
- **Images:** real architecture or interface screenshots for the engineering sections. Current images are product marketing shots.
- **Logos:** "The Desiggn" logo disappears in dark mode; it needs a dark-mode version.
- **Lighthouse:** not yet measured; run it against a deploy preview.
