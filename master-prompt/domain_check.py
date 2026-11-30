#!/usr/bin/env python3
"""domain_check.py — the Compromised-site / Circumventing-systems gate (added 30 Nov 2026 after 4elogic.com).

  pre  <domain>...           before building: registrar parking/redirects, age, Safe Browsing, Wayback (old trade)
  live <domain>... [--zip DIR]  after the site is uploaded: what Google's ad crawler sees vs a browser

Exit 1 if any RED. Writes nothing. No tracker is ever followed (redirects are reported, not walked past 1 hop
for parking hosts). Run `live` from this box; it uses plain UAs, not Google IPs, so it proves only what it shows.
"""
import json, re, subprocess, sys, urllib.request, urllib.error, ssl, hashlib, os

CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
ADSBOT = "AdsBot-Google (+http://www.google.com/adsbot.html)"
ADSBOT_M = ("Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 "
            "(compatible; AdsBot-Google-Mobile; +http://www.google.com/mobile/adsbot.html)")
GBOT = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
PARK_MARKS = ["parklogic", "coming-soon.sav.com", "sedoparking", "bodis", "parkingcrew", "afternic", "dan.com",
              "above.com", "domainmarket", "hugedomains", "undeveloped", "skenzo", "trafficz", "voodoo.com",
              "for sale", "buy this domain", "this domain may be for sale"]
CHALLENGE_MARKS = ["cf-chl", "challenge-platform", "just a moment", "attention required", "cf_chl_opt", "turnstile"]
REDIRECT_JS = re.compile(r"location\.(replace|assign)\(|location\.href\s*=|window\.location\s*=|http-equiv=.refresh", re.I)
RED, AMBER, OK = "RED", "AMBER", "OK"
ctx = ssl.create_default_context()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def fetch(url, ua=CHROME, follow=False, timeout=20):
    op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx)) if follow else \
        urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=ctx))
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,*/*"})
    try:
        r = op.open(req, timeout=timeout)
        return r.status, dict(r.headers), r.read(400000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), (e.read(200000) or b"").decode("utf-8", "ignore")
    except Exception as e:
        return 0, {}, str(e)


def dig(t, d):
    try:
        return subprocess.run(["dig", "+short", t, d], capture_output=True, text=True, timeout=15).stdout.split()
    except Exception:
        return []


def whois_created(d):
    try:
        out = subprocess.run(["whois", d], capture_output=True, text=True, timeout=25).stdout
    except Exception:
        return "", ""
    c = re.search(r"(?:Creation Date|created):\s*(\S+)", out, re.I)
    r = re.search(r"Registrar:\s*(.+)", out)
    return (c.group(1)[:10] if c else ""), (r.group(1).strip() if r else "")


def safe_browsing(d):
    _, _, b = fetch("https://transparencyreport.google.com/transparencyreport/api/v3/safebrowsing/status?site=" + d)
    try:
        return json.loads(b.split("\n", 1)[1])[0][1]   # 1 = no unsafe content, 2/3 = unsafe, 4/6 = no data
    except Exception:
        return None


def wayback(d):
    _, _, b = fetch(f"https://web.archive.org/cdx/search/cdx?url={d}&fl=timestamp&filter=statuscode:200&limit=-1", timeout=40)
    ts = b.strip().split("\n")[-1] if b.strip() else ""
    if not ts.isdigit():
        return "", ""
    _, _, page = fetch(f"https://web.archive.org/web/{ts}id_/http://{d}/", timeout=40)
    m = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return ts[:8], (m.group(1).strip()[:100] if m else "")


def pre(d):
    f = []
    ns, a = dig("NS", d), dig("A", d)
    created, reg = whois_created(d)
    st, hd, body = fetch(f"http://{d}/")
    low = body.lower() + " " + " ".join(ns).lower()
    parked = [m for m in PARK_MARKS if m in low]
    if parked:
        f.append((RED, f"PARKED/redirecting right now ({', '.join(parked)}) — take it off the registrar's parking TODAY "
                       "(point NS at Cloudflare, serve the plain holding page) and start the cool-off clock"))
    elif REDIRECT_JS.search(body) or (300 <= st < 400 and d not in hd.get("Location", "")):
        f.append((RED, f"redirects visitors away (HTTP {st} {hd.get('Location','')}) — must stop before ads"))
    if not ns:
        f.append((AMBER, "no nameservers (not delegated) — nothing can be crawled yet"))
    sb = safe_browsing(d)
    if sb in (2, 3):
        f.append((RED, f"Safe Browsing lists the domain as unsafe (status {sb}) — do not build until cleared"))
    elif sb in (4, 6, None):
        f.append((AMBER, f"Safe Browsing has no data for it (status {sb}) — re-check after the site is live"))
    ts, title = wayback(d)
    if title:
        f.append((AMBER, f"OLD SITE {ts}: \"{title}\" — never reuse that business's name/trade; if it was a restricted "
                         "vertical (repair, inspection, real estate, construction, finance, health…) pivot far from it"))
    if created:
        f.append((OK, f"registered {created} at {reg} — the parked months count as history Google already saw"))
    return f


def norm(html):
    html = re.sub(r"/cdn-cgi/l/email-protection#[0-9a-f]+", "", html)
    html = re.sub(r'data-cfemail="[0-9a-f]+"', "", html)
    return html


def live(d, zipdir=None):
    f = []
    st, hd, browser = fetch(f"https://{d}/")
    if st != 200:
        f.append((RED, f"https://{d}/ answers {st} to a browser"))
    for name, ua in (("AdsBot-Google", ADSBOT), ("AdsBot-Mobile", ADSBOT_M), ("Googlebot", GBOT)):
        s2, h2, b2 = fetch(f"https://{d}/", ua=ua)
        if s2 != st:
            f.append((RED, f"{name} gets HTTP {s2}, a browser gets {st} — reads as CLOAKING"))
        elif any(m in b2.lower() for m in CHALLENGE_MARKS):
            f.append((RED, f"{name} gets a bot CHALLENGE page — turn off Bot Fight Mode / Under Attack / challenge rules"))
        elif hashlib.md5(norm(b2).encode()).digest() != hashlib.md5(norm(browser).encode()).digest():
            f.append((RED, f"{name} gets DIFFERENT HTML from a browser — cloaking signal"))
    if any(m in browser.lower() for m in CHALLENGE_MARKS):
        f.append((RED, "a browser gets a bot challenge — Google's crawler will too"))
    if "email-protection" in browser or "email-decode.min.js" in browser:
        f.append((RED, "Cloudflare Email Obfuscation is rewriting the page (injected JS + hidden text) — wrap mails in "
                       "<!--email_off--> or switch Scrape Shield > Email Address Obfuscation OFF"))
    if "rocket-loader" in browser or "data-cfasync" in browser.replace('data-cfasync="false" src="/cdn-cgi/scripts', ""):
        f.append((RED, "Rocket Loader rewrites the scripts — switch it OFF"))
    if REDIRECT_JS.search(browser):
        f.append((RED, "page carries JavaScript that changes location — no JS redirects of any kind"))
    s, h, _ = fetch(f"http://{d}/")
    if not (300 <= s < 400 and h.get("Location", "").startswith(f"https://{d}")):
        f.append((RED, f"http://{d}/ answers {s} — must be ONE 301 to https (CF: Always Use HTTPS)"))
    s, h, _ = fetch(f"https://www.{d}/")
    if s == 200:
        f.append((AMBER, f"www.{d} serves a 200 copy — make it one 301 to the apex"))
    elif 300 <= s < 400 and not h.get("Location", "").startswith(f"https://{d}"):
        f.append((RED, f"www.{d} redirects off-site: {h.get('Location')}"))
    for p in (".htaccess", ".git/config", ".env", "wp-login.php", "_design/DIRECTION.md", "_qa/report.json"):
        s, _, b = fetch(f"https://{d}/{p}")
        if s == 200 and b.strip() and "<html" not in b[:300].lower():
            f.append((RED, f"/{p} is served to the public — delete it from the upload (host is not Apache if .htaccess shows)"))
    s, _, _ = fetch(f"https://{d}/zz-not-a-page-{os.getpid()}")
    if s == 200:
        f.append((RED, "a random URL answers 200 (soft 404) — must be 404"))
    ext = set(re.findall(r'(?:src|action)="(https?://[^/"]+)', browser))
    ext -= {"https://fonts.googleapis.com", "https://fonts.gstatic.com"}
    if ext:
        f.append((AMBER, f"page loads/posts to other domains: {', '.join(sorted(ext))}"))
    sb = safe_browsing(d)
    if sb in (2, 3):
        f.append((RED, f"Safe Browsing: unsafe (status {sb})"))
    if zipdir and os.path.isfile(os.path.join(zipdir, "index.html")):
        built = open(os.path.join(zipdir, "index.html"), encoding="utf-8", errors="ignore").read()
        a = re.sub(r"\s+", " ", norm(re.sub(r'<meta name="robots"[^>]*>', "", built)))
        b = re.sub(r"\s+", " ", norm(re.sub(r'<meta name="robots"[^>]*>', "", browser)))
        b = re.sub(r"<script[^>]*email-decode[^>]*></script>", "", b)
        if a != b:
            f.append((AMBER, "live index.html differs from our build (host or CF changed it) — diff it"))
    return f


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("pre", "live"):
        print(__doc__); sys.exit(2)
    mode, args = sys.argv[1], sys.argv[2:]
    zipdir = None
    if "--zip" in args:
        i = args.index("--zip"); zipdir = args[i + 1]; args = args[:i] + args[i + 2:]
    bad = 0
    for d in args:
        res = pre(d) if mode == "pre" else live(d, zipdir)
        worst = RED if any(r[0] == RED for r in res) else AMBER if any(r[0] == AMBER for r in res) else OK
        bad += worst == RED
        print(f"\n{d}: {worst}")
        for lvl, msg in res:
            print(f"  [{lvl}] {msg}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
