# -*- coding: utf-8 -*-
"""Launch assets: favicons, Open Graph share image, sitemap, robots, 404."""
import os, sys, html
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/claude/work")
from catalog_data import U, CATNAME
from slugs import SLUGS

# Output dir is an argument so the review and live builds each get their own
# assets: robots.txt differs between them, and writing to the wrong one
# silently publishes a staging copy or hides the real site.
SITE = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/site"
if not os.path.isabs(SITE):
    SITE = os.path.join("/home/claude/work", SITE)
IMG = os.path.join(SITE, "img")
DOMAIN = "https://www.sterlingpumpsystems.com"
GROUND = (18, 22, 25)
ACCENT = (90, 162, 214)
FG = (232, 237, 241)
FG3 = (124, 138, 149)

# ── favicon: an S cut from the accent, on the graphite ground ───────────
svg = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" fill="#121619"/>'
    '<path d="M44 20c-3-4-8-6-13-6-7 0-12 4-12 10 0 5 4 8 11 10l4 1c4 1 6 2 6 5'
    ' 0 3-3 5-8 5-5 0-9-2-12-6l-5 6c4 5 10 8 17 8 8 0 14-4 14-11 0-6-4-9-12-11'
    'l-4-1c-4-1-5-2-5-4 0-2 2-4 6-4 4 0 7 2 9 5z" fill="#5aa2d6"/>'
    '<rect x="12" y="50" width="40" height="3" fill="#3b4954"/>'
    '</svg>'
)
open(os.path.join(SITE, "favicon.svg"), "w").write(svg)


def mark(size):
    """Raster fallback of the same mark, drawn at size."""
    im = Image.new("RGB", (size, size), GROUND)
    d = ImageDraw.Draw(im)
    u = size / 64.0
    # thick S built from two arcs and a bar, legible down to 16px
    d.ellipse([10*u, 10*u, 54*u, 36*u], outline=ACCENT, width=int(max(2, 6*u)))
    d.rectangle([10*u, 22*u, 54*u, 28*u], fill=GROUND)
    d.ellipse([10*u, 28*u, 54*u, 54*u], outline=ACCENT, width=int(max(2, 6*u)))
    d.rectangle([10*u, 36*u, 54*u, 42*u], fill=GROUND)
    d.rectangle([10*u, 30*u, 32*u, 34*u], fill=ACCENT)
    return im


ico = mark(64)
ico.save(os.path.join(SITE, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
mark(180).save(os.path.join(SITE, "apple-touch-icon.png"), "PNG", optimize=True)

# ── Open Graph share image, 1200x630 ────────────────────────────────────
W, H = 1200, 630
og = Image.new("RGB", (W, H), GROUND)
d = ImageDraw.Draw(og)
# the same diagonal hatch the hero carries, masked to the right
for x in range(-H, W + H, 11):
    d.line([(x, 0), (x + H, H)], fill=(24, 32, 39), width=2)
d.rectangle([0, 0, int(W * 0.56), H], fill=GROUND)

from PIL import ImageFont


def font(sz, bold=False):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
              else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


d.text((72, 92), "STERLING PUMP SYSTEMS", font=font(34, True), fill=FG)
d.text((72, 140), "HIGHLAND, MICHIGAN", font=font(19), fill=FG3)
d.line([(72, 196), (190, 196)], fill=ACCENT, width=4)
d.text((72, 236), "Industrial vacuum", font=font(58, True), fill=FG)
d.text((72, 306), "pump systems", font=font(58, True), fill=ACCENT)
d.text((72, 404), "Liquid ring  \u00b7  Rotary vane  \u00b7  Blowers", font=font(24), fill=FG3)
d.text((72, 442), "Packaged systems  \u00b7  Rebuilds  \u00b7  Custom builds", font=font(24), fill=FG3)
d.text((72, 520), "(248) 807-5405", font=font(30, True), fill=FG)
og.save(os.path.join(IMG, "share.jpg"), "JPEG", quality=86, optimize=True,
        progressive=True)

# ── sitemap ─────────────────────────────────────────────────────────────
pages = [("", "1.0"), ("catalog.html", "0.9"), ("rebuilds.html", "0.8"),
         ("custom-systems.html", "0.8"), ("who-we-are.html", "0.6"),
         ("contact.html", "0.7")]
pages += [("unit-%s.html" % SLUGS[i], "0.6") for i in range(len(U))]
urls = "".join(
    "  <url><loc>{}/{}</loc><changefreq>weekly</changefreq>"
    "<priority>{}</priority></url>\n".format(DOMAIN, html.escape(p), pr)
    for p, pr in pages)
open(os.path.join(SITE, "sitemap.xml"), "w").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + urls + "</urlset>\n")

# ── robots: live build invites crawlers and points at the sitemap ──────
live = os.environ.get("LIVE") == "1"
if live:
    open(os.path.join(SITE, "robots.txt"), "w").write(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % DOMAIN)
else:
    open(os.path.join(SITE, "robots.txt"), "w").write(
        "User-agent: *\nDisallow: /\n")

print("assets written: favicon.svg, favicon.ico, apple-touch-icon.png, "
      "img/share.jpg, sitemap.xml (%d urls), robots.txt" % len(pages))
