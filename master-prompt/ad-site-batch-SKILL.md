---
name: ad-site-batch
description: Build a batch of independent multi-page business websites for Google Ads from a bare list of domains — one site per domain, each its own brand, niche, design, copy and photographs, delivered as ZIPs on a noindex GitHub page. Invoke whenever Bob sends a list of domains and asks for websites/landers for ads, or asks to add sites to an existing batch. Encodes the 0722→1117 batches, the 21 Oct Google Ads suspensions, the 1126 Fable 5.2 DESIGN BAR (purpose + useful tool on every site) and the token/time budget that keeps a batch to one working day.
---

# Ad-site batch — build N sites from N domains

## ⭐⭐⭐ 1126 UPGRADE — Fable 5.2 design bar + PURPOSE (Bob 26 Nov: "reaching new heights … Google approvals for our clients")

**Current generation = `/root/workspace/site-batch-1126/`** (copy `tools/`, `STANDARD.md`, `BUILDER_PROMPT.md`; edit
`tools/sites<batch>.py` + `spec.json`; `sed` the batch number through tools). It supersedes 0911/1117 below.

1. **Builders run on Fable 5.2** (`Agent` with `model: "fable"` = claude-fable-5-2). One builder per site, all launched
   in ONE message (parallel), then one fix round if needed. Fable writes its own art direction first
   (`<site>/_design/DIRECTION.md`: concept, type scale, spacing, grid, colour roles with AA, icon spec, signature
   device, motion) — `_design/` is excluded from the ZIP.
2. **Every site must prove why it exists (PURPOSE):** first screen at 390 px and 1366 px says who it is for, what
   they get, the CTA, and a link to the tool. A visitor gets it in 5 seconds.
3. **Every site carries a USEFUL TOOL** (`tool` field in sites<batch>.py → brief): client-side, computes something a
   buyer of that trade really asks (desk kit planner, indigo vat calculator, tap-drill calculator, cat-wall planner,
   yoga prop finder), states its rule of thumb / standard formula in words, and hands its picks to the order form via
   URL params (form pre-fills). Numbers = the visitor's own input + a named standard rule, never invented stats.
4. **Signature device + rhythm:** the layout archetype must yield one memorable visual idea repeated with variation;
   ≥ 4 distinct section compositions on the home page, never two adjacent alike.
5. **Seven gates** (all must PASS): `qa_site · words · drive · rulings · redflag · trust · slop`.
   - `slop.py` (new) fails generic AI/marketing filler (elevate, seamless, unlock, curated, journey, world-class…).
   - `redflag.py` (extended 1126) also bans tax/customs/accountant/broker/trading/forex/SIM/mobile-plan/heal/pain/
     injury/anxiety/posture/detox/guarantee words, and the capital acronym **VAT** case-sensitively (a dyer's "vat"
     is fine). Positive-controlled.
6. **Self-critique loop** in the builder: score the home page 1–10 on purpose · distinctiveness · type hierarchy ·
   spacing · images · tool usefulness · CTA clarity · mobile polish; fix anything < 8. Scores go on the report.
7. **Conversion craft:** every page ends on a next step; order form with inline validation, running total,
   "what happens next", sending state, pre-fill from the tool.
8. 🛑 **Real Chrome only** — gates launch `/usr/bin/google-chrome` through the Playwright *library*
   (`executable_path=`); never install Playwright's bundled browsers (Bob 26 Nov). Put the line in every brief.
9. **Grey-area domain words get pivoted to a clearly harmless reading** and the risky word is banned from the copy:
   vatexp → indigo dye VATS (US-placed so no sales-tax line exists); brokerneko → brand shown as "Neko Perch";
   uft-engineering → hand-tool SHOP (engineering services need licensed engineers); zarnayyoga → yoga PROPS shop (a
   class studio sits next to personal training/health claims); waiwirelessasia → desk gear (never telecom).
10. **Result 1126:** 5 Fable builders in parallel, ~30 min + ~320k tokens each, all green first pass, no fix round. Run `shingles.py` as a HARD gate (each builder hit 87–175 shared legal/consent phrases with siblings). Builders must list every spec/shipping figure they invented for Bob to confirm. ~~Drawn SVG product plates~~ REJECTED by Bob 26 Nov → use Pexels (point 14).
11. Street + phone still come ONLY from Bob (`business.json`); ask him for them in the delivery reply.
12. 🛑 **UNIQUE HEADER PER SITE (Bob 26 Nov, hurt: "WHY DO ALL THE 5 WEBSITES HAVE SAME HEADERS?").** All 1126 headers
    were the same skeleton: logo tile + wordmark left, 3-bar burger, flat nav row, CTA right. Only the class names differed,
    so shingles/classes/footprint passed. In each brief, give every site a DIFFERENT header archetype from:
    - centred logo with a split menu
    - left side rail
    - two-tier utility bar
    - bottom-docked mobile bar
    - full-screen index behind a "Menu" word
    - tab strip
    - text-only wordmark
    - stacked masthead
    Give every site a DIFFERENT toggle (word / plus sign / label / tab, not three bars everywhere) and a different logo kind.
    Before delivery, compare the `<header>` DOM shapes and fail any two sites that match.
    🛑 The 1126 sites' menus are FROZEN (Bob: no changes to them).
13. 🛑 **NO PLACEHOLDERS, NOTHING EMPTY. This is a hardcoded standing rule.** No empty label, card, image slot or section, no
    "coming soon" and no TODO. A missing value means the design doesn't show it at all, never a stand-in.
14. **Photos come from the stock API first:** `imgfetch.py` source `pexels` (Bob's key at `/root/.config/site-builder/photos.json`;
    it works authenticated). It has real product shots that Openverse/Wikimedia lack (yoga blocks, cat shelves, chargers).
    Never ship a drawn SVG plate where a product photo belongs. Credit "Photo: <name> on Pexels".

**The deliverable is a noindex GitHub Pages page with one card per site: screenshot, live
preview, ZIP + md5, mailbox to create, and what we found on that domain.** Nothing is
delivered until that page serves 200 and every asset has been downloaded back and checked.

## 🛑 Budget — this is the rule the 0911 batch broke

| | per site | 10 sites |
|---|---|---|
| agents | **3** (build · review · fix) | 30 |
| tokens | ~350k/agent | **~10M, once** |
| wall clock | — | **4–6 h, one pass** |

**ONE review round. One fix round. Then ship.** 0911 ran five rounds over two days, burned
~16M tokens and 32 hours, and the sites had passed every gate after round two — the last
three rounds moved nothing a client would see. If a site still has defects after the fix
round, **ship it and list them on its card**; Bob would rather see ten sites with a known
snag each than wait a day for polish he did not ask for.

Corollaries:
- **Never run a "fresh-eyes verify" phase.** The gates are the verification.
- **Never re-review a site whose gates are green** unless Bob says it looks wrong.
- **Gate reports are the truth** (`_qa/report.json`, `drive.json`, `rulings.json`) — an agent
  re-reading its own pages to be sure is pure spend.
- Batch >12 sites: split into waves of ~10 and deliver each wave, don't hold them all.

## 🛑🛑 GOOGLE ADS SUSPENSIONS (21 Oct 2026): two sites banned the first day; never again

1. **foxbatinfotech: suspended.** Its "what we do NOT do" lines said "IT support" 18 times, "repair" 13 times,
   and "computers / printers / networks / help line" as well. **Google's classifier reads the WORDS, not the "not"**:
   a site full of denials of tech support reads as a tech-support site (a restricted vertical that needs certification).
   ⇒ **Never name a restricted vertical anywhere, not even to deny it.** The honest-limits line lists only harmless
   things (e.g. "no mobile apps, no hosting"). Run `redflag.py <site>` (copy it from this folder); it must PASS.
   Pick no niche whose domain word itself suggests a restricted vertical (infotech → tech support, care → care services,
   a county name → government). Pivot to a business that never needs the disclaimer.
2. **5sensesromania: Unacceptable Business Practices.** It was a shop with no prices, no cart, no address, no phone
   and no owner. ⇒ **Every ad site carries a TRACEABLE business:** legal/business name, address, phone, an About page,
   real prices and a buy or booking path, and shipping/returns/refund pages for retail. The details come from Bob,
   asked for up front and never invented. This overrides "No phone, no street address" below.

## Order of work

1. **Read the domains** (30 min, no agents). `dig NS/A/MX/TXT` every one — the result goes on
   the delivery card verbatim. A domain with live M365/Zoho MX and an Azure/Netlify A record
   is **someone's working business**; build it, flag it, and say Bob must confirm he holds it.
2. **Pick each niche yourself** (no agent). Rules, in order: Bob's no-LSA / no-certificate
   rule beats the client prompt's "safe niches" list; a restricted or trademarked reading of
   the name gets **pivoted, never skipped**; write one line per domain saying why. Reuse the
   0911 table in `site-batch-0911/CLAUDE.md` for worked examples.
3. **Registry + briefs** (`tools/registry.py`, `briefgen.py`). Assign — never let a builder
   choose — palette, type pair, **layout archetype**, class-name scheme, animation, city,
   mailbox, consent key, page filenames. Anything every builder decides alone converges into
   one wireframe; that is the mass-suspension footprint the batch exists to avoid.
4. **Fetch images centrally** before the builders start (`spec.json` → `imgfetch.py`), with the
   seen-hash file seeded from every earlier batch so no photo appears on two sites ever.
5. **Build: 1 agent per site**, working from `STANDARD.md` + its own brief only. It loops on
   the gates itself until all print PASS. That is the expensive agent — let it finish.
6. **Review: 1 agent per site**, adversarial, reads the pages and the screenshots.
   **Fix: 1 agent per site.** Stop.
7. **Package and publish yourself** — `package.py` → `preview.py` → `shots.py` →
   `delivery.py` → `publish.sh` → `verify_downloads.py`. Costs no agents and ~10 minutes.

## Copy the tooling, don't rewrite it

`/root/workspace/site-batch-1126/tools/` is the current generation (0911 was the first) — copy the folder, edit
`registry.py` and `spec.json`, and everything else works:
`kit.py` (fonts, images under a byte cap, favicons, OG card, robots/sitemap/htaccess) ·
`qa_site.py` (claims, contrast, overflow, meta, package rules) · `words.py` (word floors) ·
`drive.py` (browser: consent, hamburger, links, form, fonts, reduced motion) ·
`rulings.py` (the eight settled rulings) · `footprint.py` `shingles.py` `classes.py`
`layout.py` (cross-site sweeps) · `package.py` `preview.py` `shots.py` `delivery.py`
`publish.sh` `verify_downloads.py`.

Every gate is **positive-controlled** — seed a defect, prove it fails, or the gate is décor.

## Hard content rules (they are why these sites survive review)

- 12–13 pages: index + 3 content (one hosts the USEFUL TOOL) + conversion + About + 1–2 policy pages + privacy + terms + thanks + 404. CSS/JS inlined.
- **No fabricated proof of any kind**: no testimonial, rating, statistic, count, client logo,
  award, certification, founding year, founder, team member, registration number, price or
  guarantee. Testimonials → an FAQ. Stats bar → a facts strip in words.
- ~~No phone, no street address~~ OVERRIDDEN 21 Oct 2026: real name, address and phone from Bob (see the suspensions section).
- No real brand/company/product/person name anywhere, including code comments.
- Word floors: index 500 · content 600 each · conversion 250 · the five together 2,000.
- Images committed as WebP < 50 KB, open-licence, credited as **text** on the terms page.
- Form: FormSubmit, hidden `_subject`, off-screen `_honey`, **empty `_next`** filled by JS.
- `.htaccess` is three lines. No `set-domain.sh`. Canonical/OG are root-relative paths.
- Consent banner: one localStorage key, no tag installed, and privacy.html says exactly that.
- **404.html alone is root-relative**; it is served at any URL.
- Spell for the country the business sits in.
- Say somewhere what the business does **not** do. Honest limits read as credible.

## Delivery page must carry

One card per site (screenshot · preview link · ZIP + md5 · mailbox · typefaces · layout · why
this niche · the DNS finding), a download-all ZIP, and the standing instructions: create the
mailbox and click FormSubmit's activation mail; check you own the domain; stagger launches and
spread hosting; never cross-link; if you add analytics edit that site's privacy.html.

## What burns time, measured

- A workflow phase per extra review round = **1 agent per site per round**, ~16 min each, 4 at
  a time on this box. Two extra rounds on ten sites is a wasted day.
- A session-limit wall **stops everything silently** — if a batch must run overnight, leave a
  resume armed or tell Bob it is parked; 0911 lost 24 hours to nobody pressing resume.
- Agents re-fetching images, re-reading briefs, or re-verifying green gates are the top three
  token sinks in every batch transcript.
