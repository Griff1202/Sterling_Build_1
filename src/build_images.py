"""Assemble the final image set, keyed by the unique slug for each unit.

Two sources: photographs pulled in October (already processed, named by the old
slug) and the December additions. Raw downloads are named by eBay item id, which
is unique, so two listings of the same model can never overwrite each other.
"""
import json, os, subprocess, shutil, sys
from PIL import Image, ImageOps

sys.path.insert(0, "/home/claude/work")
from catalog_data import U
from slugs import SLUGS

OLD = "/home/claude/work/img"          # October processed images
RAWN = "/home/claude/work/raw_new"     # December raw downloads
OUT = "/home/claude/work/site/img"
PANEL = (26, 32, 38)

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
os.makedirs(RAWN, exist_ok=True)

newimgs = json.load(open("/home/claude/work/newimgs.json"))
manifest = {}

for i, u in enumerate(U):
    slug = SLUGS[i]
    old_slug, iid = u[12], u[11]

    # 1. reuse October images where we already hold this unit
    if old_slug and os.path.exists(os.path.join(OLD, old_slug + "-card.jpg")):
        shutil.copy(os.path.join(OLD, old_slug + "-card.jpg"),
                    os.path.join(OUT, slug + "-card.jpg"))
        gal = []
        for n in (1, 2, 3):
            src = os.path.join(OLD, "%s-%d.jpg" % (old_slug, n))
            if os.path.exists(src):
                dst = "%s-%d.jpg" % (slug, n)
                shutil.copy(src, os.path.join(OUT, dst))
                gal.append(dst)
        manifest[slug] = {"card": slug + "-card.jpg", "gallery": gal}
        continue

    # 2. otherwise download, if December found images for this listing
    ids = newimgs.get(iid or "")
    if not ids:
        continue
    kept = []
    for n, gid in enumerate(ids[:3]):
        raw = os.path.join(RAWN, "%s-%d.jpg" % (iid, n + 1))
        if not os.path.exists(raw):
            url = "https://i.ebayimg.com/images/g/%s/s-l1600.jpg" % gid
            r = subprocess.run(["curl", "-sS", "--max-time", "30", "-o", raw, url],
                               capture_output=True)
            if r.returncode != 0 or not os.path.exists(raw) or os.path.getsize(raw) < 4000:
                if os.path.exists(raw):
                    os.remove(raw)
                continue
        try:
            Image.open(raw).verify()
        except Exception:
            os.remove(raw); continue
        kept.append(raw)
    if not kept:
        continue

    def gap(p):
        w, h = Image.open(p).size
        return abs((w / h) - (4 / 3))
    lead = min(kept, key=gap)

    im = ImageOps.exif_transpose(Image.open(lead)).convert("RGB")
    im.thumbnail((580, 435), Image.LANCZOS)
    canvas = Image.new("RGB", (600, 450), PANEL)
    canvas.paste(im, ((600 - im.width) // 2, (450 - im.height) // 2))
    canvas.save(os.path.join(OUT, slug + "-card.jpg"), "JPEG", quality=80,
                optimize=True, progressive=True)

    gal = []
    for n, p in enumerate([lead] + [x for x in kept if x != lead]):
        g = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        g.thumbnail((880, 880), Image.LANCZOS)
        name = "%s-%d.jpg" % (slug, n + 1)
        g.save(os.path.join(OUT, name), "JPEG", quality=74, optimize=True,
               progressive=True)
        gal.append(name)
    manifest[slug] = {"card": slug + "-card.jpg", "gallery": gal}

json.dump(manifest, open("/home/claude/work/manifest.json", "w"), indent=0)
total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
print("units with photos: %d of %d" % (len(manifest), len(U)))
print("image files: %d | %.1f MB" % (len(os.listdir(OUT)), total / 1048576))
