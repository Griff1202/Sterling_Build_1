# -*- coding: utf-8 -*-
"""Static launch audit over every built page."""
import os, re, json, sys
from collections import Counter, defaultdict

SITE = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/site"
pages = sorted(f for f in os.listdir(SITE) if f.endswith(".html"))
have = set()
for root, _, names in os.walk(SITE):
    for n in names:
        have.add(os.path.relpath(os.path.join(root, n), SITE))

R = defaultdict(list)


def add(sev, item, detail=""):
    R[sev].append((item, detail))



# Unevaluated template artifacts. Python source has leaked into rendered pages
# twice now: the footer printed {owner}/{em}/{p1} on all 117 pages, and the
# proof bar printed " + str(len(UNITS)) + ". Neither is a broken link nor an
# SEO gap, so nothing else in this audit catches it. These must never survive
# into output.
LEAKS = [
    (r'\+ str\(',  'unevaluated concatenation'),
    (r'str\(len\(', 'unevaluated Python expression'),
    (r'\{(?:owner|em|p1|p2|eq|note|headline|qty|desc|title|cat|brand)\}',
     'unsubstituted format placeholder'),
    (r'%\((?:owner|em|p1|p2)\)s', 'unsubstituted percent placeholder'),
]

titles, descs, h1s = Counter(), Counter(), {}
broken, imgs_noalt, longtitle, nodesc, multi_h1, no_h1 = [], [], [], [], [], []
total_bytes = 0

for f in pages:
    s = open(os.path.join(SITE, f)).read()
    total_bytes += len(s)

    # scripts legitimately contain braces and code; only check rendered markup
    visible = re.sub(r'<script[^>]*>.*?</script>', '', s, flags=re.S | re.I)
    for pat, label in LEAKS:
        m = re.search(pat, visible)
        if m:
            add("BLOCKER", "template artifact in output",
                "%s: %r in %s" % (label, m.group(0)[:40], f))

    # links
    for ref in re.findall(r'(?:href|src)="([^"#:]+)"', s):
        ref = ref.split("#")[0]
        if ref and not ref.startswith("http") and ref not in have:
            broken.append((f, ref))

    # title
    m = re.search(r"<title>(.*?)</title>", s, re.S)
    t = m.group(1).strip() if m else ""
    titles[t] += 1
    if not t:
        add("BLOCKER", "missing <title>", f)
    elif len(t) > 60:
        longtitle.append((f, len(t), t))

    # meta description
    m = re.search(r'<meta name="description" content="(.*?)"', s, re.S)
    d = m.group(1).strip() if m else ""
    if not d:
        nodesc.append(f)
    else:
        descs[d] += 1

    # headings
    hs = re.findall(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    if not hs:
        no_h1.append(f)
    elif len(hs) > 1:
        multi_h1.append((f, len(hs)))
    else:
        h1s[f] = re.sub(r"<[^>]+>", "", hs[0]).strip()

    # images without alt
    for tag in re.findall(r"<img[^>]*>", s):
        if 'alt="' not in tag:
            imgs_noalt.append((f, tag[:70]))

    # launch-blocking leftovers
    if 'name="robots"' in s and "noindex" in s:
        add("LAUNCH", "noindex meta present", f)
    if "TQC working build" in s:
        add("LAUNCH", "TQC review ribbon present", f)
    if 'rel="canonical"' not in s:
        add("SEO", "no canonical URL", f)
    if 'property="og:' not in s:
        add("SEO", "no Open Graph tags", f)

# site-wide
for t, n in titles.items():
    if n > 1 and t:
        add("SEO", "duplicate <title> on %d pages" % n, t[:70])
for d, n in descs.items():
    if n > 1:
        add("SEO", "duplicate meta description on %d pages" % n, d[:70])
dupe_h1 = [v for v, n in Counter(h1s.values()).items() if n > 1]
for v in dupe_h1:
    add("SEO", "duplicate H1", v[:70])

if broken:
    for f, r in broken[:20]:
        add("BLOCKER", "broken reference", "%s -> %s" % (f, r))
for f, n, t in longtitle:
    add("SEO", "title over 60 chars (%d)" % n, f)
for f in nodesc:
    add("SEO", "no meta description", f)
for f in no_h1:
    add("A11Y", "no <h1>", f)
for f, n in multi_h1:
    add("A11Y", "%d <h1> elements" % n, f)
for f, tag in imgs_noalt[:10]:
    add("A11Y", "img without alt", "%s %s" % (f, tag))

for want, sev, why in [
    ("sitemap.xml", "SEO", "search engines cannot discover 116 pages efficiently"),
    ("robots.txt", "SEO", "no crawl directives"),
    ("404.html", "UX", "no custom not-found page"),
    ("favicon.ico", "UX", "no favicon"),
]:
    if want not in have:
        add(sev, "missing " + want, why)

img_dir = os.path.join(SITE, "img")
if os.path.isdir(img_dir):
    ib = sum(os.path.getsize(os.path.join(img_dir, f)) for f in os.listdir(img_dir))
    big = [(f, os.path.getsize(os.path.join(img_dir, f)))
           for f in os.listdir(img_dir)
           if os.path.getsize(os.path.join(img_dir, f)) > 180_000]
    for f, b in sorted(big, key=lambda x: -x[1])[:5]:
        add("PERF", "image over 180 KB (%d KB)" % (b // 1024), f)
else:
    ib = 0

print("=" * 72)
print("PAGES %d | HTML %.0f KB | IMAGES %.1f MB" % (len(pages), total_bytes/1024, ib/1048576))
print("=" * 72)
for sev in ("BLOCKER", "LAUNCH", "SEO", "A11Y", "PERF", "UX"):
    items = R.get(sev, [])
    if not items:
        continue
    grouped = Counter(i for i, _ in items)
    print("\n%s  (%d)" % (sev, len(items)))
    for item, n in grouped.most_common():
        ex = next(d for i, d in items if i == item)
        suffix = "  x%d" % n if n > 1 else ""
        print("  - %s%s" % (item, suffix))
        if ex and n == 1:
            print("      %s" % ex[:90])
        elif ex:
            print("      e.g. %s" % ex[:90])
print()
