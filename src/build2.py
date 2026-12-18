# -*- coding: utf-8 -*-
"""Sterling Pump Systems — full site build.

Sources, and nothing beyond them:
  (a) sterlingpumpsystems.com — home, who-we-are, contact, equipment (13 Oct 2026)
  (b) eBay store `sterlingpumpsystems` — 48 listings captured 03 Sep 2026
Specs are derived only from listing titles. Anything not stated is marked pending,
never invented.
"""
import html, os, json, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Output dir is an argument. It used to be hardcoded, which meant the live
# build had to be produced by sed-ing a copy of this file, and assets.py
# silently wrote into the wrong tree for a day. Pass it explicitly.
OUT = sys.argv[1] if len(sys.argv) > 1 else "site"
if not os.path.isabs(OUT):
    OUT = os.path.join(HERE, OUT)
os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
MANIFEST = json.load(open(os.path.join(HERE, "manifest.json")))

PHONE_1 = "(248) 807-5405"
PHONE_2 = "(248) 981-2066"
EMAIL = "aaapump1@gmail.com"
ADDRESS = "184 W Wardlow Road, Highland, MI 48357"
SNAPSHOT = "08 Dec 2026"
OWNER = "Sterling Pump Parts and Services"
DOMAIN = "https://www.sterlingpumpsystems.com"
LIVE = os.environ.get("LIVE") == "1"   # 1 = launch build, else review build

# ───────────────────────────────────────────────────────────── data

sys.path.insert(0, "/home/claude/work")
from catalog_data import U as _ROWS, CATNAME
from slugs import SLUGS

UNITS = []
for _i, _r in enumerate(_ROWS):
    (_c, _brand, _model, _title, _cfm, _hp, _mat, _hg, _cond, _cfg, _price,
     _ebay, _oldslug, _qty) = _r
    UNITS.append({
        "n": _i + 1, "cat": CATNAME[_c], "brand": _brand, "model": _model,
        "desc": _title, "price": _price, "iid": _ebay or "", "slug": SLUGS[_i],
        "cfm": _cfm, "hp": _hp, "material": _mat, "hg": _hg,
        "condition": _cond, "config": _cfg, "qty": _qty,
        "title": None,   # filled below, once specs are known
        "meta": _title + ". Held in Highland, Michigan by Sterling Pump Systems. "
                "Call or email for pricing and lead time.",
    })

CATS = ["Liquid Ring Vacuum Pumps", "Rotary Vane Vacuum Pumps",
        "Blowers & Vacuum Boosters", "Vacuum Systems & Skids",
        "Process & Transfer Pumps", "Motors & Drives"]
CAT_SLUG = {
    "Liquid Ring Vacuum Pumps": "liquid-ring-vacuum-pumps",
    "Rotary Vane Vacuum Pumps": "rotary-vane-vacuum-pumps",
    "Blowers & Vacuum Boosters": "blowers-vacuum-boosters",
    "Vacuum Systems & Skids": "vacuum-systems",
    "Process & Transfer Pumps": "process-transfer-pumps",
    "Motors & Drives": "motors-drives",
}
CAT_BLURB = {
    "Liquid Ring Vacuum Pumps":
        "Water- and oil-sealed liquid ring pumps from SIHI, Travaini, Dekker, Kinney "
        "and NASH. The workhorse of wet and corrosive vacuum service.",
    "Rotary Vane Vacuum Pumps":
        "Busch and Becker rotary vane pumps, bare and skid mounted. Dry running, "
        "deeper ultimate vacuum, common in packaging and handling.",
    "Blowers & Vacuum Boosters":
        "Roots, Aerzen, Edwards and Ulvac rotary lobe blowers and mechanical boosters. "
        "High volume at low differential, or stacked on a backing pump.",
    "Vacuum Systems & Skids":
        "Complete packaged systems: pump, separator, heat exchanger and controls "
        "assembled and piped on a skid.",
    "Process & Transfer Pumps":
        "Lobe, centrifugal, chopper and shear mixing pumps for product transfer, "
        "slurry and sanitary service.",
    "Motors & Drives":
        "TEFC and explosion proof electric motors and gear reducers, matched to the "
        "pumps on the floor or sold on their own.",
}

# ───────────────────────────────────── facet derivation (titles only)

CFM_BANDS = [("Under 100 CFM", 0, 100), ("100 to 500 CFM", 100, 500),
             ("500 to 1,000 CFM", 500, 1000), ("1,000 CFM and up", 1000, 10 ** 9)]
HP_BANDS = [("Under 10 HP", 0, 10), ("10 to 25 HP", 10, 25),
            ("25 to 75 HP", 25, 75), ("75 HP and up", 75, 10 ** 9)]



def band_of(value, bands):
    if value is None:
        return None
    for label, lo, hi in bands:
        if lo <= value < hi:
            return label
    return None


def derive(u):
    """Specs are stated by the source, not inferred. Only the bands are computed."""
    u["cfm_band"] = band_of(u["cfm"], CFM_BANDS)
    u["hp_band"] = band_of(u["hp"], HP_BANDS)
    u["hg_band"] = ('%d" HgV' % u["hg"]) if u["hg"] else None
    return u


UNITS = [u for u in UNITS if u["cat"] in CATS]

for u in UNITS:
    derive(u)


def _headline(u):
    """How an industrial buyer reads a unit: capacity, make, model, then what
    distinguishes it. "Custom" is not a brand, so it is left out."""
    bits = []
    if u["cfm"]:
        bits.append("{:,} CFM".format(u["cfm"]))
    if u["brand"] != "Custom":
        bits.append(u["brand"])
    bits.append(u["model"])
    if u["material"]:
        bits.append(u["material"])
    if u["config"] == "Packaged system or skid":
        bits.append("System")
    elif u["config"] == "Pump with motor" and u["hp"]:
        bits.append("{:g} HP".format(u["hp"]))
    return " ".join(bits)


def _distinguisher(u):
    """Something from the source description that separates two near-identical
    listings: a pressure rating, a seal type, a year, the condition."""
    d = u["desc"]
    for pat in (r"(\d+\s*PSI)", r"(\d{3,4}\s*gallon)", r"(year\s*\d{4})",
                r"(Viton[^,]*)", r"(Kalrez[^,]*)", r"(flushing[^,]*)",
                r"(oil bath[^,]*)", r"(high temp)", r"(two stage)"):
        m = re.search(pat, d, re.I)
        if m:
            return m.group(1).strip()
    if u["condition"]:
        return u["condition"]
    if u["hg"]:
        return '%d" HgV' % u["hg"]
    return None


SUFFIX = " | Sterling Pump Systems"


def _title_for(h):
    t = h + SUFFIX
    if len(t) <= 60:
        return t
    return h[:60 - len(SUFFIX)].rstrip(" ,-") + SUFFIX


# Headline and title must each be unique across the catalog: the same model is
# listed in several specs, and truncating to 60 characters can re-collide two
# headlines that were distinct.
_titles, _heads = {}, {}
for u in UNITS:
    h = _headline(u)
    if h in _heads:
        ex = _distinguisher(u)
        h = "{} ({})".format(h, ex) if ex else "{} ({})".format(h, _heads[h] + 1)
    _heads[h] = _heads.get(h, 0) + 1
    u["headline"] = h

    t = _title_for(h)
    if t in _titles:
        ex = _distinguisher(u) or str(_titles[t] + 1)
        room = 60 - len(SUFFIX) - len(ex) - 3
        t = "{} ({}){}".format(h[:max(10, room)].rstrip(" ,-"), ex, SUFFIX)
    _titles[t] = _titles.get(t, 0) + 1
    u["title"] = t


for u in UNITS:
    derive(u)

PAGE = {u["slug"]: "unit-" + u["slug"] + ".html" for u in UNITS}
BRANDS = sorted({u["brand"] for u in UNITS})


UNSPEC = "Not specified"


def money(v):
    return "${:,.0f}".format(v)


def esc(s):
    return html.escape(str(s))


# ───────────────────────────────────────────────────────────── chrome

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
         'family=Archivo:wght@400;500;600;800&family=IBM+Plex+Mono:wght@400;500;600'
         '&display=swap">')

CSS = """
/* Graphite ground, 1140px rail, monospace only on machine data,
   one steel blue for state and primary action. */
:root{
  --ground:#121619; --panel:#1a2026; --panel-2:#212931; --raise:#283139;
  --line:#2d3841; --line-2:#3b4954;
  --fg:#e8edf1; --fg-2:#aab6c0; --fg-3:#7c8a95;
  --accent:#5aa2d6; --accent-dim:#2b4f69; --accent-deep:#3d7ea8;
  --ok:#51b47a; --sold:#6f7d88;
  --display:'Archivo',"Helvetica Neue",Arial,sans-serif;
  --mono:'IBM Plex Mono',ui-monospace,SFMono-Regular,Menlo,monospace;
  color-scheme:dark;
}
*{box-sizing:border-box}
/* .card sets display:flex, which outranks the UA stylesheet's [hidden]{display:none}.
   Without this the filter sets .hidden on a card and nothing visibly happens. */
[hidden]{display:none!important}
/* Netlify injects a fixed-position badge iframe (#nl-badge-frame, z-index
   2147483645) into every page on the Free plan. Hiding it is a workaround,
   not a setting: the badge is a condition of that plan, and the supported
   way to remove it is the $9/mo Personal plan, where it becomes a switch
   under Project configuration > General. If the badge ever reappears,
   Netlify changed the markup -- re-check the element id before editing this,
   and consider just paying for the plan. */
#nl-badge-frame{display:none!important}
body{margin:0;background:var(--ground);color:var(--fg);
  font-family:var(--display);font-size:16px;line-height:1.55;-webkit-font-smoothing:antialiased}
img{max-width:100%}
a{color:inherit}
h1,h2,h3{text-wrap:balance;margin:0;line-height:1.1;font-weight:800;letter-spacing:-.015em}
p{margin:0}
.rail{width:100%;max-width:1140px;margin:0 auto;padding-inline:20px}
.skip{position:absolute;left:-9999px}
.skip:focus{left:20px;top:8px;position:fixed;z-index:99;background:var(--accent);
  color:#07121a;padding:10px 16px;border-radius:2px}
a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{
  outline:2px solid var(--accent);outline-offset:2px}

.ribbon{background:var(--accent-dim);color:#dcecf7;font-family:var(--mono);
  font-size:11.5px;letter-spacing:.03em;padding:7px 0}
.ribbon .rail{display:flex;gap:14px;flex-wrap:wrap;align-items:center;
  justify-content:space-between}
.ribbon b{color:#fff;font-weight:600}

.mast{border-bottom:1px solid var(--line);background:var(--ground);
  position:sticky;top:env(safe-area-inset-top,0px);z-index:40}
.mast .rail{display:flex;align-items:center;gap:22px;min-height:70px;flex-wrap:wrap}
.word{font-weight:800;font-size:17px;letter-spacing:.04em;text-decoration:none;
  line-height:1.1;flex-shrink:0}
.word span{display:block;font-weight:500;font-size:10px;letter-spacing:.17em;
  color:var(--fg-3);margin-top:3px}
nav.main{display:flex;gap:17px;flex-wrap:wrap;margin-left:auto}
nav.main a{font-size:13.5px;color:var(--fg-2);text-decoration:none;font-weight:500;
  padding:4px 0;border-bottom:2px solid transparent}
nav.main a:hover,nav.main a.on{color:var(--fg);border-bottom-color:var(--accent)}
.callbtn{font-size:14px;font-weight:600;background:var(--accent);color:#07121a;
  padding:9px 16px;border-radius:2px;text-decoration:none;white-space:nowrap;
  font-variant-numeric:tabular-nums}
.callbtn small{display:block;font-size:9.5px;font-weight:500;letter-spacing:.06em;opacity:.72}

.eyebrow{font-size:11.5px;letter-spacing:.13em;text-transform:uppercase;
  color:var(--accent);font-weight:600}
.lede{color:var(--fg-2);font-size:17px;max-width:62ch}
.sec{padding-block:64px;border-top:1px solid var(--line)}
.sec-head{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;
  flex-wrap:wrap;margin-bottom:28px}
.sec-head h2{font-size:clamp(22px,3vw,30px)}
.more{font-size:13.5px;font-weight:600;color:var(--accent);text-decoration:none;
  white-space:nowrap}
.more:hover{text-decoration:underline}
.pagehead{padding-block:40px 0}
.pagehead h1{font-size:clamp(27px,4.2vw,42px);margin-block:12px 16px}

.hero{padding-block:72px 56px;position:relative;overflow:hidden}
.hero::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:repeating-linear-gradient(135deg,rgba(90,162,214,.05) 0 2px,transparent 2px 11px);
  -webkit-mask-image:linear-gradient(100deg,transparent 46%,#000 100%);
  mask-image:linear-gradient(100deg,transparent 46%,#000 100%)}
.hero .rail{position:relative;z-index:1}
.hero h1{font-size:clamp(31px,5.2vw,54px);max-width:19ch;margin-block:16px 20px}
.hero h1 em{font-style:normal;color:var(--accent)}
.hero-cta{display:flex;gap:12px;flex-wrap:wrap;margin-top:28px;align-items:center}
.btn{font-size:14.5px;font-weight:600;padding:13px 22px;border-radius:2px;
  text-decoration:none;display:inline-block;border:1px solid transparent}
.btn-a{background:var(--accent);color:#07121a;font-variant-numeric:tabular-nums}
.btn-b{border-color:var(--line-2);color:var(--fg)}
.btn-b:hover{border-color:var(--accent);color:var(--accent)}

.board{margin-top:48px;border:1px solid var(--line);background:var(--panel)}
.board-top{display:flex;justify-content:space-between;align-items:center;gap:14px;
  flex-wrap:wrap;padding:12px 18px;border-bottom:1px solid var(--line);
  background:var(--panel-2)}
.board-top .eyebrow{color:var(--fg-2)}
.board-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr))}
.bcell{padding:16px 18px;border-right:1px solid var(--line);
  border-bottom:1px solid var(--line);text-decoration:none;display:block}
.bcell:hover{background:var(--panel-2)}
.bcell .lbl{font-size:14.5px;font-weight:600;color:var(--fg);min-width:0;line-height:1.25}
.bcell .brands{font-family:var(--mono);font-size:10.5px;color:var(--fg-3);margin-top:9px;
  line-height:1.65;min-width:0;overflow-wrap:anywhere}

.grid{display:grid;gap:1px;background:var(--line);border:1px solid var(--line)}
.g3{grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}
.card{background:var(--panel);display:flex;flex-direction:column;text-decoration:none;
  min-width:0}
.card:hover{background:var(--panel-2)}
.shot{aspect-ratio:4/3;max-width:100%;
  background:repeating-linear-gradient(45deg,#1e252b 0 6px,#222a31 6px 12px);
  display:flex;align-items:flex-end;padding:10px;border-bottom:1px solid var(--line)}
.shot span{font-family:var(--mono);font-size:10px;letter-spacing:.09em;color:var(--fg-3);
  text-transform:uppercase}
.shot.has-img{padding:0;background:var(--panel);position:relative}
.shot.has-img img{width:100%;height:100%;object-fit:contain;display:block}
.card-body{padding:15px 16px 17px;display:flex;flex-direction:column;gap:7px;flex:1;
  min-width:0}
.card .brand{font-size:11.5px;letter-spacing:.11em;color:var(--accent);font-weight:600;
  text-transform:uppercase}
.card h3{font-size:16.5px;font-weight:600;letter-spacing:-.01em}
.card .sub{font-size:13px;color:var(--fg-2);flex:1}
.specline{font-family:var(--mono);font-size:11.5px;color:var(--fg-3);
  display:flex;gap:8px;flex-wrap:wrap}
.specline b{color:var(--fg-2);font-weight:500}
.card .foot{display:flex;justify-content:space-between;align-items:center;gap:10px;
  margin-top:4px;padding-top:11px;border-top:1px solid var(--line)}
.quotecue{font-size:12.5px;font-weight:600;color:var(--accent);letter-spacing:.01em}
.chip{font-size:10.5px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;
  padding:3px 8px;border:1px solid var(--line-2);color:var(--fg-3);white-space:nowrap}

.three{display:grid;gap:1px;background:var(--line);border:1px solid var(--line);
  grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}
.tc{background:var(--panel);padding:26px 22px;display:flex;flex-direction:column;
  gap:11px;min-width:0}
.tc h3{font-size:19px}
.tc p{font-size:14px;color:var(--fg-2)}
.tc .mark{font-family:var(--mono);font-size:11px;letter-spacing:.14em;color:var(--fg-3)}

.proof{background:var(--panel);border-block:1px solid var(--line)}
.proof .rail{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
  gap:26px;padding-block:30px}
.pstat{min-width:0}
.pstat b{display:block;font-family:var(--mono);font-size:25px;font-weight:600;
  color:var(--fg);font-variant-numeric:tabular-nums;line-height:1.1}
.pstat span{font-size:12.5px;color:var(--fg-3);display:block;margin-top:5px}

.contact{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1px;
  background:var(--line);border:1px solid var(--line)}
.ccell{background:var(--panel);padding:24px 22px;min-width:0}
.ccell h4{font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;
  color:var(--fg-3);margin:0 0 12px;font-weight:600}
.ccell .big{font-family:var(--mono);font-size:21px;font-weight:600;letter-spacing:.01em;
  display:block;overflow-wrap:anywhere;margin-bottom:6px}
.ccell .small{font-family:var(--mono);font-size:14px;color:var(--fg-2);
  overflow-wrap:anywhere}
.ccell p{font-size:14px;color:var(--fg-2)}
.hours{font-family:var(--mono);font-size:13.5px;color:var(--fg-2);line-height:1.9}
.hours b{color:var(--fg);font-weight:500;display:inline-block;min-width:4.4em}

footer{border-top:1px solid var(--line);background:var(--panel);padding-block:44px 34px;
  font-size:13.5px;color:var(--fg-2)}
footer .rail{display:grid;gap:30px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}
footer h4{font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;
  color:var(--fg-3);margin:0 0 12px;font-weight:600}
footer a{color:var(--fg-2);text-decoration:none;display:block;padding:3px 0}
footer a:hover{color:var(--accent)}
.colophon{border-top:1px solid var(--line);margin-top:34px;padding-top:18px;
  font-family:var(--mono);font-size:11px;color:var(--fg-3)}
.colophon .owner{color:var(--fg-2);font-size:12px;margin-bottom:10px;
  font-family:var(--display)}

/* ── catalog ── */
.cat-wrap{display:grid;grid-template-columns:248px 1fr;gap:28px;align-items:start;
  padding-block:30px}
.filters{position:sticky;top:calc(90px + env(safe-area-inset-top,0px));
  border:1px solid var(--line);background:var(--panel);min-width:0;
  max-height:calc(100vh - 110px);overflow-y:auto}
.fgroup{padding:15px 16px;border-bottom:1px solid var(--line)}
.fgroup:last-child{border-bottom:0}
.fgroup h4{font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;
  color:var(--fg-3);margin:0 0 4px;font-weight:600;
  display:flex;justify-content:space-between;align-items:center}
.fgroup .hint{font-size:11px;color:var(--fg-3);font-weight:400;letter-spacing:0;
  text-transform:none;margin-bottom:9px;display:block}
.fopt{display:flex;align-items:center;gap:9px;font-size:13.5px;color:var(--fg-2);
  padding:4px 0;cursor:pointer}
.fopt input{accent-color:var(--accent);margin:0;flex-shrink:0}
.fopt:hover{color:var(--fg)}
.fopt.off{opacity:.33;cursor:default}
.fopt.off:hover{color:var(--fg-2)}
.search{width:100%;background:var(--ground);border:1px solid var(--line-2);color:var(--fg);
  font-family:var(--mono);font-size:13px;padding:10px 12px;border-radius:2px}
.resbar{display:flex;justify-content:space-between;align-items:center;gap:14px;
  flex-wrap:wrap;margin-bottom:16px;font-size:13.5px;color:var(--fg-3);
  font-variant-numeric:tabular-nums}
.resbar select{background:var(--panel);color:var(--fg);border:1px solid var(--line-2);
  font-size:13px;padding:6px 10px;border-radius:2px}
.clearbtn{background:none;border:1px solid var(--line-2);color:var(--fg-2);
  font-size:12.5px;font-weight:500;padding:6px 12px;border-radius:2px;cursor:pointer}
.clearbtn:hover{border-color:var(--accent);color:var(--accent)}
.empty{padding:50px 20px;text-align:center;color:var(--fg-3);border:1px solid var(--line);
  background:var(--panel)}
.activebar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.pill{font-size:12px;background:var(--accent-dim);color:#dcecf7;border:0;
  padding:5px 10px;border-radius:2px;cursor:pointer;font-family:var(--display)}
.pill:hover{background:var(--accent-deep)}
.pill::after{content:" ×";font-weight:700}
@media (max-width:880px){.cat-wrap{grid-template-columns:1fr}
  .filters{position:static;max-height:none}}

/* ── unit page ── */
.crumb{font-family:var(--mono);font-size:11.5px;color:var(--fg-3);padding-block:20px 0}
.crumb a{color:var(--fg-3);text-decoration:none}
.crumb a:hover{color:var(--accent)}
.unit{display:grid;grid-template-columns:1.05fr .95fr;gap:38px;padding-block:24px 50px;
  align-items:start}
@media (max-width:900px){.unit{grid-template-columns:1fr;gap:28px}}
.gallery{display:grid;gap:8px;grid-template-columns:repeat(3,1fr);min-width:0}
.gallery .shot{border:1px solid var(--line);aspect-ratio:1}
.gallery .shot:first-child{grid-column:1/-1;aspect-ratio:4/3}
.unit h1{font-size:clamp(24px,3.4vw,35px);margin-block:10px 14px}
.quotebar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:13px 16px;
  border:1px solid var(--accent-dim);background:rgba(90,162,214,.07);margin-block:18px}
.quotebar .st{font-size:12.5px;letter-spacing:.1em;text-transform:uppercase;
  color:var(--accent);font-weight:700}
.quotebar .meta{font-size:13px;color:var(--fg-2);margin-left:auto;font-family:var(--mono)}
.specs{width:100%;border-collapse:collapse;font-size:14px;margin-block:8px 0}
.specs th,.specs td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);
  vertical-align:top}
.specs th{font-size:12.5px;letter-spacing:.05em;text-transform:uppercase;
  color:var(--fg-3);font-weight:600;width:42%}
.specs td{font-family:var(--mono);font-size:13.5px}
.specs td.tbd{color:var(--fg-3);font-style:italic}
.xref{border:1px solid var(--line);background:var(--panel);padding:18px;margin-block:26px}
.xref h3{font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;
  color:var(--accent);font-weight:600;margin-bottom:10px}
.xref p{font-size:14.5px;color:var(--fg-2)}
.xref .tags{display:flex;gap:7px;flex-wrap:wrap;margin-top:12px}
.ctabox{border:1px solid var(--line-2);background:var(--panel);padding:20px;
  margin-block:26px}
.ctabox .num{font-family:var(--mono);font-size:23px;font-weight:600;letter-spacing:.02em}
.ctabox p{font-size:13.5px;color:var(--fg-3);margin-top:6px}
.pending{border:1px dashed var(--line-2);padding:14px 16px;margin-block:22px;
  font-size:13.5px;color:var(--fg-3)}

/* ── prose pages ── */
.prose{max-width:68ch;padding-block:8px 20px}
.prose h2{font-size:clamp(20px,2.6vw,27px);margin-block:38px 14px}
.prose h3{font-size:18px;margin-block:26px 8px;font-weight:600}
.prose p{color:var(--fg-2);margin-bottom:16px;font-size:16.5px}
.prose ul{color:var(--fg-2);padding-left:20px;margin-bottom:18px}
.prose li{margin-bottom:9px}
.quote{border-left:2px solid var(--accent);padding:4px 0 4px 20px;margin-block:26px;
  font-size:18px;color:var(--fg)}
.twocol{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:34px}
"""

NAV = [("Home", "index.html"), ("Equipment", "catalog.html"),
       ("Rebuilds", "rebuilds.html"), ("Custom Systems", "custom-systems.html"),
       ("Who We Are", "who-we-are.html"), ("Contact", "contact.html")]


def mast(active=""):
    links = "".join('<a href="{}"{}>{}</a>'.format(
        h, ' class="on"' if t == active else "", t) for t, h in NAV)
    return """
<a class="skip" href="#main">Skip to content</a>
<header class="mast"><div class="rail">
  <a class="word" href="index.html">STERLING PUMP SYSTEMS<span>HIGHLAND, MICHIGAN</span></a>
  <nav class="main" aria-label="Main">{}</nav>
  <a class="callbtn" href="contact.html">{}<small>MON&ndash;FRI 9 TO 5</small></a>
</div></header>""".format(links, PHONE_1)


def ribbon(url, note=""):
    if LIVE:
        return ""
    return """
<div class="ribbon"><div class="rail">
  <span><b>TQC working build</b> &nbsp;Not live. {}</span>
  <span>{}</span>
</div></div>""".format(
        note or ("Copy, photography and contact details are Sterling's own. "
                 "Catalog from their SurplusRecord and eBay listings, " +
                 SNAPSHOT + ". Pricing and availability deliberately not shown."), url)


eqlinks = "".join('<a href="catalog.html#{}">{}</a>'.format(CAT_SLUG[c], c) for c in CATS)
REVIEW_NOTE = "" if LIVE else (
    "Working build prepared by The Quill Company. Catalog and specifications from "
    "Sterling's SurplusRecord dealer listings, cross-referenced against their eBay "
    "store, " + SNAPSHOT + ". Photography from their own listings.")

FOOTER = """
<footer><div class="rail">
  <div>
    <h4>Sterling Pump Systems</h4>
    <p>184 W Wardlow Road<br>Highland, MI 48357</p>
    <p style="margin-top:12px;font-family:var(--mono);font-size:14px">{p1}<br>{p2}</p>
    <p style="margin-top:8px;font-family:var(--mono);font-size:13px;overflow-wrap:anywhere">{em}</p>
  </div>
  <div><h4>Equipment</h4>{eq}</div>
  <div><h4>Services</h4>
    <a href="catalog.html">Bare pumps</a><a href="rebuilds.html">Rebuilds</a>
    <a href="custom-systems.html">Custom vacuum systems</a>
    <a href="custom-systems.html">System design</a></div>
  <div><h4>Company</h4>
    <a href="who-we-are.html">Who we are</a><a href="contact.html">Contact</a>
    <p style="font-size:13.5px;margin-top:10px">Chemical processing, woodworking, and
    food and drink production. Custom solutions for businesses across North America.</p></div>
  <div class="colophon rail" style="grid-column:1/-1;padding-inline:0">
    <div class="owner">&copy; 2026 {owner}. All rights reserved.
    Sterling Pump Systems is a trading name of {owner}, Highland, Michigan.</div>
    {note}
  </div>
</div></footer>""".format(p1=PHONE_1, p2=PHONE_2, em=EMAIL, eq=eqlinks,
                          owner=OWNER, note=REVIEW_NOTE)


def head_meta(title, desc, path):
    """Canonical, social cards and icons. Review builds also carry noindex."""
    canon = DOMAIN + "/" + path.replace("index.html", "")
    og = [
        ('<link rel="canonical" href="{}">'.format(esc(canon))),
        ('<meta property="og:type" content="website">'),
        ('<meta property="og:site_name" content="Sterling Pump Systems">'),
        ('<meta property="og:title" content="{}">'.format(esc(title))),
        ('<meta property="og:description" content="{}">'.format(esc(desc))),
        ('<meta property="og:url" content="{}">'.format(esc(canon))),
        ('<meta property="og:image" content="{}/img/share.jpg">'.format(DOMAIN)),
        ('<meta property="og:image:width" content="1200">'),
        ('<meta property="og:image:height" content="630">'),
        ('<meta name="twitter:card" content="summary_large_image">'),
        ('<meta name="twitter:title" content="{}">'.format(esc(title))),
        ('<meta name="twitter:description" content="{}">'.format(esc(desc))),
        ('<meta name="twitter:image" content="{}/img/share.jpg">'.format(DOMAIN)),
        ('<link rel="icon" href="favicon.svg" type="image/svg+xml">'),
        ('<link rel="icon" href="favicon.ico" sizes="32x32">'),
        ('<link rel="apple-touch-icon" href="apple-touch-icon.png">'),
        ('<meta name="theme-color" content="#121619">'),
        ('<meta name="author" content="{}">'.format(esc(OWNER))),
    ]
    if not LIVE:
        og.insert(0, '<meta name="robots" content="noindex,nofollow">')
    return "".join(og)


def doc(title, body, desc="", path=""):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,'
            'viewport-fit=cover"><title>{}</title>{}'
            '<meta name="description" content="{}">{}<style>{}</style></head>'
            '<body>{}</body></html>').format(
                esc(title), FONTS, esc(desc), head_meta(title, desc, path),
                CSS, body)


# ───────────────────────────────────────────────────── shared components

def specline(u):
    bits = []
    if u["cfm"]:
        bits.append("<b>{:,}</b> CFM".format(u["cfm"]))
    if u["hp"]:
        bits.append("<b>{:g}</b> HP".format(u["hp"]))
    if u["hg"]:
        bits.append('<b>%d"</b> HgV' % u["hg"])
    if u["material"]:
        bits.append(u["material"])
    if not bits:
        return ""
    return '<div class="specline">' + " · ".join(bits) + "</div>"


def _searchable(u):
    """Search text plus a digits-normalised copy, so "2200" finds "2,200 CFM"
    and "lph55316" finds "LPH-55316"."""
    base = " ".join([u["brand"], u["model"], u["desc"], u["cat"]]).lower()
    loose = re.sub(r"[,\-\s/]", "", base)
    return base + " " + loose


def card(u):
    ph = MANIFEST.get(u["slug"])
    alt = "{} {}".format(u["brand"], u["model"])
    shot = ('<div class="shot has-img"><img src="img/{}" alt="{}" loading="lazy" '
            'width="600" height="450"></div>'.format(ph["card"], esc(alt))
            if ph else '<div class="shot"><span>Photo pending</span></div>')
    data = {"cat": u["cat"], "brand": u["brand"],
            "cfm": u["cfm_band"] or UNSPEC, "hp": u["hp_band"] or UNSPEC,
            "mat": u["material"] or UNSPEC, "cfg": u["config"] or UNSPEC,
            "hg": u["hg_band"] or UNSPEC,
            "q": _searchable(u)}
    attrs = " ".join('data-{}="{}"'.format(k, esc(v)) for k, v in data.items())
    return """<a class="card" href="{href}" {attrs}>{shot}
  <div class="card-body">
    <div class="brand">{brand}</div>
    <h3>{model}</h3>
    <div class="sub">{desc}</div>
    {spec}
    <div class="foot"><span class="quotecue">Request a quote &rarr;</span></div>
  </div></a>""".format(href=PAGE[u["slug"]], attrs=attrs, shot=shot,
                       brand=esc(u["brand"]), model=esc(u["model"]),
                       desc=esc(u["desc"]), spec=specline(u))


# ───────────────────────────────────────────────────────────── homepage

counts = {c: sum(1 for u in UNITS if u["cat"] == c) for c in CATS}
# Brands handled per category, never a unit count: a count is a stock claim and
# goes stale the moment something sells.
cat_brands = {c: sorted({u["brand"] for u in UNITS if u["cat"] == c}) for c in CATS}
board = "".join(
    '<a class="bcell" href="catalog.html#{}"><div class="lbl">{}</div>'
    '<div class="brands">{}</div></a>'.format(
        CAT_SLUG[c], esc(c), esc(" \u00b7 ".join(cat_brands[c][:5])))
    for c in CATS)
featured = sorted(UNITS, key=lambda x: -x["price"])[:6]

home_body = ribbon("sterlingpumpsystems.com") + mast("Home") + """
<main id="main">
<section class="hero"><div class="rail">
  <div class="eyebrow">Industrial vacuum pump system supplier &middot; Highland, Michigan</div>
  <h1>One of the largest inventories of <em>bare liquid ring pumps</em> in North America.</h1>
  <p class="lede">Sterling designs and builds vacuum and pump systems, supplies bare
  replacement pumps from inventory, and rebuilds existing pumps and systems
  in house. New, remanufactured and fully custom builds, made to your specification.</p>
  <div class="hero-cta">
    <a class="btn btn-a" href="contact.html">""" + PHONE_1 + """</a>
    <a class="btn btn-b" href="catalog.html">Browse the catalog &rarr;</a>
  </div>
  <div class="board">
    <div class="board-top">
      <div class="eyebrow">What we carry</div>
      <div class="eyebrow">Call or email for pricing and lead time</div>
    </div>
    <div class="board-grid">""" + board + """</div>
  </div>
</div></section>

<div class="proof"><div class="rail">
  <div class="pstat"><b>100%</b><span>Positive feedback across 858 ratings</span></div>
  <div class="pstat"><b>""" + str(len(UNITS)) + """</b><span>Units in the catalog</span></div>
  <div class="pstat"><b>2014</b><span>Selling industrial pumps online since</span></div>
  <div class="pstat"><b>""" + str(len(BRANDS)) + """</b><span>Brands carried across the catalog</span></div>
</div></div>

<section class="sec"><div class="rail">
  <div class="sec-head"><div><div class="eyebrow">What we do</div>
    <h2 style="margin-top:10px">Three ways Sterling solves a vacuum problem</h2></div></div>
  <div class="three">
    <div class="tc"><div class="mark">01</div>
      <h3>Bare pumps from inventory</h3>
      <p>One of the largest inventories of bare liquid ring vacuum pumps in North
      America, held for quick delivery. Low lead times, and a quote back the same
      week on most units.</p>
      <a class="more" href="catalog.html">Browse the catalog &rarr;</a></div>
    <div class="tc"><div class="mark">02</div>
      <h3>Rebuilds</h3>
      <p>An in-house team that rebuilds existing pumps and systems, with attention to
      craftsmanship and dependable turnaround. Bring us the pump you already have.</p>
      <a class="more" href="rebuilds.html">How a rebuild runs &rarr;</a></div>
    <div class="tc"><div class="mark">03</div>
      <h3>Custom builds</h3>
      <p>Custom-engineered vacuum systems built to your specification. We can work from
      your existing design or develop a full in-house system design.</p>
      <a class="more" href="custom-systems.html">Custom systems &rarr;</a></div>
  </div>
</div></section>

<section class="sec"><div class="rail">
  <div class="sec-head"><div><div class="eyebrow">From the catalog</div>
    <h2 style="margin-top:10px">Selected units</h2></div>
    <a class="more" href="catalog.html">All """ + str(len(UNITS)) + """ units &rarr;</a></div>
  <div class="grid g3">""" + "".join(card(u) for u in featured) + """</div>
</div></section>

<section class="sec"><div class="rail">
  <div class="twocol">
    <div>
      <div class="eyebrow">The Sterling difference</div>
      <h2 style="margin-block:12px 16px;font-size:clamp(22px,3vw,30px)">Precision, safety
      and engineering on every build</h2>
      <p class="lede">Every vacuum pump system goes through a quality control inspection
      covering welding and pipe fitting. That is the step that decides whether a system
      holds up in service or comes back.</p>
      <div class="hero-cta"><a class="btn btn-b" href="who-we-are.html">Who we are &rarr;</a></div>
    </div>
    <div>
      <h4 style="font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;
      color:var(--fg-3);margin:0 0 16px;font-weight:600">Industries served</h4>
      <div style="display:grid;gap:18px">
        <div><b style="font-size:15px">Chemical processing</b>
        <p style="font-size:14px;color:var(--fg-2);margin-top:4px">Engineered vacuum
        systems for demanding environments, handling chemicals and process materials
        safely and efficiently.</p></div>
        <div><b style="font-size:15px">Woodworking</b>
        <p style="font-size:14px;color:var(--fg-2);margin-top:4px">Durable vacuum and
        pump systems for dust collection and material handling.</p></div>
        <div><b style="font-size:15px">Food and drink</b>
        <p style="font-size:14px;color:var(--fg-2);margin-top:4px">Hygienic pump systems
        built to meet strict sanitation standards.</p></div>
      </div>
    </div>
  </div>
</div></section>
</main>""" + FOOTER

HOME_DESC = ("Industrial vacuum pump system supplier in Highland, Michigan. "
             "One of the largest inventories of bare liquid ring pumps in North "
             "America, plus in-house rebuilds and custom-built vacuum systems.")
open(os.path.join(OUT, "index.html"), "w").write(
    '<title>Sterling Pump Systems</title>' + FONTS
    + '<meta name="description" content="' + esc(HOME_DESC) + '">'
    + head_meta("Sterling Pump Systems", HOME_DESC, "index.html")
    + '<style>' + CSS + '</style>' + home_body)

# ───────────────────────────────────────────────────────────── catalog


FACETS = [
    ("cat", "Equipment type", "The pump technology. Start here.", False,
     [(c, counts[c]) for c in CATS]),
    ("brand", "Brand", "For a direct replacement or cross-reference.", False,
     [(b, sum(1 for u in UNITS if u["brand"] == b)) for b in BRANDS]),
    ("cfm", "Capacity", "How a vacuum pump is sized.", True,
     [(lbl, sum(1 for u in UNITS if u["cfm_band"] == lbl)) for lbl, _, _ in CFM_BANDS]),
    ("hg", "Vacuum level", "Rated vacuum in inches of mercury.", True,
     [(lbl, sum(1 for u in UNITS if u["hg_band"] == lbl))
      for lbl in sorted({u["hg_band"] for u in UNITS if u["hg_band"]}, reverse=True)]),
    ("mat", "Material", "Decides what service the pump can go into.", True,
     [(m, sum(1 for u in UNITS if u["material"] == m))
      for m in ("Stainless steel", "Carbon steel")]),
    ("cfg", "Configuration", "Bare pump, pump and motor, or a complete skid.", True,
     [(c, sum(1 for u in UNITS if u["config"] == c))
      for c in ("Bare pump", "Pump with motor", "Packaged system or skid",
                "Motor or drive")]),
    ("hp", "Motor power", "Where a motor is included and rated.", True,
     [(lbl, sum(1 for u in UNITS if u["hp_band"] == lbl)) for lbl, _, _ in HP_BANDS]),
]

# A sparse facet must never silently swallow units. Each one gets an explicit
# "Not specified" bucket and a line saying how thin the data is, so a buyer knows
# filtering may hide a unit that actually fits.
fgroups = ""
for key, label, hint, sparse, opts in FACETS:
    opts = [(o, n) for o, n in opts if n]
    if not opts:
        continue
    stated = sum(n for _, n in opts)
    if sparse:
        gap = len(UNITS) - stated
        if gap:
            opts = opts + [(UNSPEC, gap)]
        hint = "{} Stated on {} of {} listings.".format(hint, stated, len(UNITS))
    rows = "".join(
        '<label class="fopt" data-opt="{k}|{v}"><input type="checkbox" class="f" '
        'data-k="{k}" value="{v}"><span>{v}</span></label>'.format(
            k=key, v=esc(o)) for o, n in opts)
    fgroups += ('<div class="fgroup"><h4>{}</h4>{}{}</div>'.format(
        esc(label), '<span class="hint">{}</span>'.format(esc(hint)) if hint else "", rows))

cat_body = ribbon("sterlingpumpsystems.com/equipment") + mast("Equipment") + """
<main id="main">
<div class="rail pagehead">
  <div class="eyebrow">Equipment</div>
  <h1>Equipment catalog</h1>
  <p class="lede">Held in Highland, Michigan. Filter by technology first, then narrow
  by brand, capacity or material. Call or email with the model you are after and we come
  back with pricing and lead time.</p>
</div>
<div class="rail cat-wrap">
  <aside class="filters" aria-label="Filters">
    <div class="fgroup"><h4>Search</h4>
      <input class="search" id="q" type="search" placeholder="Model, brand, CFM..."
      autocomplete="off" aria-label="Search the catalog"></div>
    """ + fgroups + """
    <div class="fgroup"><button class="clearbtn" id="clear" type="button">Reset all filters</button></div>
  </aside>
  <div style="min-width:0">
    <div class="resbar">
      <span id="count" aria-live="polite"></span>
      <label>Sort <select id="sort">
        <option value="feat">Catalog order</option>
        <option value="cfm">Capacity, high to low</option>
        <option value="az">Brand A to Z</option></select></label>
    </div>
    <div class="activebar" id="active"></div>
    <div class="grid g3" id="results">""" + "".join(card(u) for u in UNITS) + """</div>
    <div class="empty" id="empty" hidden>Nothing matches that combination. Reset the
    filters, or call the shop, because we source units beyond what is shown here.</div>
  </div>
</div></main>""" + FOOTER + """
<script>
(function(){
  var wrap=document.getElementById('results');
  var order=Array.prototype.slice.call(wrap.children);
  var q=document.getElementById('q'), sort=document.getElementById('sort');
  var countEl=document.getElementById('count'), empty=document.getElementById('empty');
  var active=document.getElementById('active');
  var boxes=Array.prototype.slice.call(document.querySelectorAll('.f'));
  var KEYS=['cat','brand','cfm','hg','mat','cfg','hp'];
  var CFM={"Under 100 CFM":50,"100 to 500 CFM":300,"500 to 1,000 CFM":750,"1,000 CFM and up":2000};

  function selected(){
    var s={};
    boxes.forEach(function(b){ if(b.checked){ (s[b.dataset.k]=s[b.dataset.k]||[]).push(b.value); } });
    return s;
  }
  function apply(){
    var sel=selected(), term=(q.value||'').trim().toLowerCase(), mode=sort.value, n=0;
    var list=order.slice();
    if(mode==='az') list.sort(function(a,b){return a.dataset.brand.localeCompare(b.dataset.brand);});
    if(mode==='cfm') list.sort(function(a,b){
      return (CFM[b.dataset.cfm]||0)-(CFM[a.dataset.cfm]||0);});
    list.forEach(function(c){
      var ok=true;
      for(var k in sel){ if(sel[k].indexOf(c.dataset[k])<0){ ok=false; break; } }
      if(ok && term && c.dataset.q.indexOf(term)<0) ok=false;
      c.hidden=!ok; if(ok) n++;
      wrap.appendChild(c);
    });
    countEl.textContent = n===order.length ? '' : (n+(n===1?' match':' matches'));
    empty.hidden=n>0;
    paintOptions(sel, term);
    active.innerHTML='';
    boxes.filter(function(b){return b.checked;}).forEach(function(b){
      var p=document.createElement('button');
      p.className='pill'; p.type='button'; p.textContent=b.value;
      p.addEventListener('click',function(){ b.checked=false; apply(); });
      active.appendChild(p);
    });
  }
  function matches(card, sel, skipKey, term){
    for(var k in sel){
      if(k===skipKey) continue;
      if(sel[k].indexOf(card.dataset[k])<0) return false;
    }
    if(term && card.dataset.q.indexOf(term)<0) return false;
    return true;
  }
  function paintOptions(sel, term){
    KEYS.forEach(function(k){
      var reachable={};
      order.forEach(function(c){
        if(matches(c, sel, k, term)) reachable[c.dataset[k]]=true;
      });
      boxes.forEach(function(b){
        if(b.dataset.k!==k) return;
        var dead = !reachable[b.value] && !b.checked;
        b.disabled = dead;
        if(b.parentNode) b.parentNode.classList.toggle('off', dead);
      });
    });
  }

  boxes.forEach(function(b){ b.addEventListener('change',apply); });
  q.addEventListener('input',apply);
  sort.addEventListener('change',apply);
  document.getElementById('clear').addEventListener('click',function(){
    boxes.forEach(function(b){b.checked=false;});
    q.value=''; sort.value='feat'; apply();
  });
  var h=(location.hash||'').replace('#','');
  var map=""" + json.dumps({CAT_SLUG[c]: c for c in CATS}) + """;
  if(h && map[h]){ boxes.forEach(function(b){
    if(b.dataset.k==='cat' && b.value===map[h]) b.checked=true; }); }
  apply();
})();
</script>"""

open(os.path.join(OUT, "catalog.html"), "w").write(doc(
    "Equipment Catalog | Sterling Pump Systems", cat_body, path="catalog.html",
    desc="Liquid ring, rotary vane and blower vacuum pumps, process pumps and motors "
    "from Sterling Pump Systems, Highland, Michigan. Filter by type, brand, capacity, "
    "vacuum level and material."))

# ───────────────────────────────────────────────────────── unit pages

XREF = {
    "SIHI": ["Travaini", "Dekker", "Kinney", "NASH"],
    "Travaini": ["SIHI", "Dekker", "Kinney"],
    "Dekker": ["SIHI", "Travaini", "Kinney"],
    "Kinney": ["SIHI", "Travaini", "Dekker"],
    "NASH": ["SIHI", "Dekker", "Kinney"],
    "Busch": ["Becker", "Edwards", "Alcatel", "Gast"],
    "Becker": ["Busch", "Edwards", "Gast"],
    "Edwards": ["Roots", "Alcatel", "Busch"],
    "Roots": ["Howden", "Dresser", "Sutorbilt", "Gardner Denver"],
    "Roots / Dresser": ["Howden", "Sutorbilt", "Gardner Denver"],
    "Aerzen": ["Roots", "Gardner Denver", "Tuthill"],
    "Ulvac": ["Roots", "Edwards"],
    "Fristam": ["Waukesha", "Ampco"],
    "Q-Pumps": ["Waukesha", "Fristam"],
}


def spec_rows(u):
    """Only what the listing states. Everything else is openly pending."""
    rows = [("Brand", u["brand"]), ("Model", u["model"]),
            ("Equipment type", u["cat"].rstrip("s"))]
    rows.append(("Rated capacity", "{:,} CFM".format(u["cfm"]) if u["cfm"] else None))
    rows.append(("Vacuum level at rating",
                 '{}" HgV'.format(u["hg"]) if u["hg"] else None))
    rows.append(("Motor power", "{:g} HP".format(u["hp"]) if u["hp"] else None))
    rows.append(("Material of construction", u["material"]))
    rows.append(("Configuration", u["config"]))
    rows.append(("Condition", u["condition"]))
    rows.append(("Voltage / phase", None))
    rows.append(("Inlet / outlet size", None))
    rows.append(("Location", "Highland, MI"))
    out = ""
    for k, v in rows:
        if v:
            out += "<tr><th>{}</th><td>{}</td></tr>".format(esc(k), esc(v))
        else:
            out += ('<tr><th>{}</th><td class="tbd">Pending tag plate</td></tr>'
                    .format(esc(k)))
    return out


def unit_page(u):
    ph = MANIFEST.get(u["slug"])
    if ph:
        gallery = "".join(
            '<div class="shot has-img"><img src="img/{}" alt="{} {}, photo {} of {}"{} '
            'width="900" height="675"></div>'.format(
                f, esc(u["brand"]), esc(u["model"]), i + 1, len(ph["gallery"]),
                "" if i == 0 else ' loading="lazy"')
            for i, f in enumerate(ph["gallery"]))
    else:
        gallery = ('<div class="shot"><span>Photo &mdash; full unit</span></div>'
                   '<div class="shot"><span>Tag plate</span></div>'
                   '<div class="shot"><span>Coupling end</span></div>')

    xr = XREF.get(u["brand"], [])
    xref_block = ""
    if xr:
        xref_block = """
    <div class="xref"><h3>Replaces / cross-references</h3>
      <p>Buyers cross-shop this against equivalent units from {names}. If you are
      replacing one of those, call with the model number and we will tell you whether
      this is a fit.</p>
      <div class="tags">{tags}</div></div>""".format(
            names=esc(", ".join(xr[:-1]) + " and " + xr[-1] if len(xr) > 1 else xr[0]),
            tags="".join('<span class="chip">{}</span>'.format(esc(t)) for t in xr))

    related = [x for x in UNITS if x["cat"] == u["cat"] and x["slug"] != u["slug"]][:3]
    schema = {"@context": "https://schema.org", "@type": "Product",
              "name": "{} {}".format(u["brand"], u["model"]),
              "brand": {"@type": "Brand", "name": u["brand"]},
              "sku": u["iid"], "description": u["meta"],
              "category": u["cat"],
              "manufacturer": {"@type": "Organization",
                               "name": "Sterling Pump Systems LLC"}}

    body = ribbon("sterlingpumpsystems.com/{}/{}".format(CAT_SLUG[u["cat"]], u["slug"]),
                  "Photography from Sterling's listings. Specifications marked pending "
                  "come off the tag plate.") + mast("Equipment") + """
<main id="main">
<div class="rail crumb"><a href="index.html">Home</a> /
  <a href="catalog.html">Equipment</a> /
  <a href="catalog.html#{cslug}">{cat}</a> / {model}</div>
<div class="rail unit">
  <div class="gallery">{gallery}</div>
  <div style="min-width:0">
    <div class="eyebrow">{brand}</div>
    <h1>{headline}</h1>
    <p style="color:var(--fg-2);font-size:15.5px">{desc}</p>
    {qty}
    <div class="quotebar">
      <span class="st">Request a quote</span>
      <span class="meta">Highland, Michigan</span>
    </div>
    <table class="specs">{specs}</table>
    <div class="pending">Rows marked pending come straight off the tag plate. A
    photograph of the plate on this unit fills them in one pass.</div>
    {xref}
    <div class="ctabox">
      <div class="num">{p1}</div>
      <p>Call or email with this model number and we come back with pricing and
      lead time.</p>
      <div class="hero-cta" style="margin-top:16px">
        <a class="btn btn-a" href="contact.html">Contact</a>
        <a class="btn btn-b" href="catalog.html#{cslug}">More {cat}</a></div>
    </div>
  </div>
</div>
<section class="sec"><div class="rail">
  <div class="sec-head"><h2 style="font-size:23px">Others in {cat}</h2>
    <a class="more" href="catalog.html#{cslug}">See all &rarr;</a></div>
  <div class="grid g3">{rel}</div>
</div></section></main>""".format(
        cslug=CAT_SLUG[u["cat"]], cat=esc(u["cat"]), model=esc(u["model"]),
        brand=esc(u["brand"]), desc=esc(u["desc"]), headline=esc(u["headline"]),
        qty=('<p style="color:var(--fg-3);font-size:13.5px;margin-top:8px">'
             'Sterling lists {} of these.</p>'.format(u["qty"])) if u["qty"] > 1 else "",
        specs=spec_rows(u), xref=xref_block, gallery=gallery, p1=PHONE_1,
        rel="".join(card(x) for x in related))

    body += FOOTER
    body += '<script type="application/ld+json">' + json.dumps(schema) + '</script>'
    return doc(u["title"], body, u["meta"], path=PAGE[u["slug"]])


for u in UNITS:
    open(os.path.join(OUT, PAGE[u["slug"]]), "w").write(unit_page(u))

# ──────────────────────────────────────────────────────── nav pages

def page(slug, nav, title, eyebrow, h1, lede, inner, desc):
    body = (ribbon("sterlingpumpsystems.com/" + slug) + mast(nav) +
            '<main id="main"><div class="rail pagehead"><div class="eyebrow">' +
            eyebrow + '</div><h1>' + h1 + '</h1><p class="lede">' + lede +
            '</p></div><div class="rail">' + inner + '</div></main>' + FOOTER)
    open(os.path.join(OUT, slug + ".html"), "w").write(
        doc(title, body, desc, path=slug + ".html"))


# Rebuilds
page("rebuilds", "Rebuilds", "Rebuilds | Sterling Pump Systems", "Rebuilds",
     "Bring us the pump you already have",
     "Sterling has an in-house team that rebuilds existing pumps and systems, with "
     "attention to craftsmanship and dependable turnaround times.",
     """
<div class="prose">
  <h2>What we rebuild</h2>
  <p>Liquid ring vacuum pumps, rotary vane pumps, rotary lobe blowers and vacuum
  boosters, and the complete systems built around them. The same brands we carry on the
  floor: SIHI, Travaini, Dekker, Kinney, NASH, Busch, Becker, Edwards, Roots and Aerzen.</p>
  <p>Impeller repair is one we do on its own. If the rest of a pump is sound and the
  impeller is the problem, that is often the whole job.</p>

  <h2>Why a rebuild instead of a replacement</h2>
  <p>A new pump from the OEM carries a lead time measured in months. A rebuild of the
  pump already bolted to your process is measured in weeks, keeps the piping and the
  footprint you already have, and costs a fraction of a new unit.</p>
  <p>Where a rebuild does not make sense, we will say so, and we will tell you what we
  have on the floor instead.</p>

  <h2>Quality control</h2>
  <p>Every system goes through a quality control inspection covering welding and pipe
  fitting. That is the step that decides whether a system holds up in service or comes
  back.</p>
</div>
<div class="contact" style="margin-top:12px">
  <div class="ccell"><h4>Start a rebuild</h4>
    <span class="big">""" + PHONE_1 + """</span>
    <span class="big" style="font-size:18px">""" + PHONE_2 + """</span>
    <p style="margin-top:10px">Call with the brand, model and what it is doing.</p></div>
  <div class="ccell"><h4>Or send details</h4>
    <span class="small">""" + EMAIL + """</span>
    <p style="margin-top:12px">A photo of the tag plate tells us most of what we need.</p></div>
  <div class="ccell"><h4>Ship or drop off</h4>
    <p>184 W Wardlow Road<br>Highland, MI 48357</p>
    <p style="margin-top:10px;color:var(--fg-3);font-size:13px">Mon&ndash;Fri, 9 to 5.</p></div>
</div>""",
     "Sterling Pump Systems rebuilds liquid ring, rotary vane and rotary lobe vacuum "
     "pumps and systems in house in Highland, Michigan.")

# Custom systems
sys_units = [u for u in UNITS if u["cat"] == "Vacuum Systems & Skids"]
page("custom-systems", "Custom Systems", "Custom Systems | Sterling Pump Systems",
     "Custom systems", "Built to your specification",
     "Custom-engineered vacuum systems designed and built for reliability, efficiency "
     "and long-term durability. We can work from your existing design or develop a full "
     "in-house system design tailored to your operation.",
     """
<div class="prose">
  <h2>Two ways a build starts</h2>
  <p><b>You bring the design.</b> If you have drawings and a specification, we build to
  them. Welding and pipe fitting are inspected to spec before the system leaves the shop.</p>
  <p><b>We develop the design.</b> If you have a process and a problem rather than a
  drawing, we develop a full in-house system design around how you actually run.</p>

  <h2>What a packaged system includes</h2>
  <ul>
    <li>The pump, sized to the duty rather than to a catalog page</li>
    <li>Separator and seal fluid handling, including full recirculation where the
    application calls for it</li>
    <li>Heat exchanger, where the seal fluid needs to run on a closed loop</li>
    <li>Motor, controls and instrumentation</li>
    <li>Everything mounted, piped and tested on a skid, so it lands and gets wired</li>
  </ul>

  <h2>Materials and service</h2>
  <p>Carbon steel and stainless configurations. Stainless throughout is what puts a
  system into chemical and food service where a carbon steel package would not pass.
  Explosion proof configurations where the area classification requires it.</p>
</div>
<div class="sec-head" style="margin-top:46px"><div>
  <div class="eyebrow">Built systems</div>
  <h2 style="margin-top:10px;font-size:24px">Packaged systems in the catalog</h2></div>
  <a class="more" href="catalog.html#vacuum-systems">See all &rarr;</a></div>
<div class="grid g3">""" + "".join(card(u) for u in sys_units) + """</div>""",
     "Custom-engineered and packaged vacuum systems built to specification by Sterling "
     "Pump Systems, Highland, Michigan.")

# Who we are
page("who-we-are", "Who We Are", "Who We Are | Sterling Pump Systems", "Who we are",
     "Industrial vacuum pump system supplier",
     "Sterling Pump Systems designs and builds high-performance vacuum and pump systems "
     "for reliability and precision, offering custom solutions to businesses across "
     "North America.",
     """
<div class="prose">
  <h2>What we do</h2>
  <p>We design and manufacture vacuum pump systems: new, remanufactured, and fully
  custom builds, each one created to your specifications. Alongside the systems we
  supply custom vacuum systems, bare replacement pumps, liquid ring vacuum replacement
  pumps, and rebuilding services for existing pumps and systems.</p>

  <div class="quote">One of the largest inventories of bare LRVP pumps in North America,
  </div>

  <h2>Expertise that delivers</h2>
  <p>Our team works with a shared commitment to precision, safety, design, engineering
  and reliability. Each vacuum pump system undergoes a stringent quality control
  inspection process for welding and pipe fitting, ensuring long-lasting durability and
  consistent results you can trust.</p>

  <h2>Industries we serve</h2>
  <h3>Chemical processing</h3>
  <p>Engineered vacuum systems for demanding environments, supporting safe and efficient
  handling of chemicals and process materials.</p>
  <h3>Woodworking</h3>
  <p>Durable vacuum and pump systems for dust collection and material handling, for a
  cleaner operation.</p>
  <h3>Food and drink</h3>
  <p>Hygienic pump systems meant to meet strict sanitation standards.</p>

  <h2>Three ways we solve a vacuum problem</h2>
  <ul>
    <li><b>Large inventory.</b> Bare pumps held for quick delivery.</li>
    <li><b>Rebuilds.</b> An in-house team rebuilding pumps and systems, with attention to
    craftsmanship and dependable turnaround times.</li>
    <li><b>Custom builds.</b> Custom-engineered vacuum systems built to customer
    specifications, for reliability, efficiency and long-term durability.</li>
  </ul>
</div>
<div class="proof" style="margin-top:40px;border:1px solid var(--line)"><div class="rail">
  <div class="pstat"><b>100%</b><span>Positive feedback across 858 ratings</span></div>
  <div class="pstat"><b>""" + str(len(UNITS)) + """</b><span>Units in the catalog</span></div>
  <div class="pstat"><b>2014</b><span>Selling industrial pumps online since</span></div>
  <div class="pstat"><b>""" + str(len(BRANDS)) + """</b><span>Brands carried across the catalog</span></div>
</div></div>""",
     "Sterling Pump Systems, an industrial vacuum pump system supplier in Highland, "
     "Michigan, serving chemical processing, woodworking and food production.")

# Contact
page("contact", "Contact", "Contact | Sterling Pump Systems", "Contact",
     "Looking for a quote? Send us an email or give us a call.",
     "Low lead times and competitive pricing. Call with a model number, or send a photo "
     "of the tag plate, and we will tell you what we have.",
     """
<div class="contact">
  <div class="ccell"><h4>Call the shop</h4>
    <span class="big">""" + PHONE_1 + """</span>
    <span class="big" style="font-size:18px">""" + PHONE_2 + """</span>
    <p style="margin-top:10px">Monday to Friday, 9:00 am to 5:00 pm.</p></div>
  <div class="ccell"><h4>Email</h4>
    <span class="small">""" + EMAIL + """</span>
    <p style="margin-top:12px">Send the model number, or a photo of the tag plate.</p></div>
  <div class="ccell"><h4>Shop</h4>
    <p>184 W Wardlow Road<br>Highland, MI 48357</p>
    <p style="margin-top:10px;color:var(--fg-3);font-size:13px">Serving businesses
    across North America.</p></div>
  <div class="ccell"><h4>Hours</h4>
    <div class="hours"><b>Mon&ndash;Fri</b> 9:00 am &ndash; 5:00 pm<br>
      <b>Sat</b> Closed<br><b>Sun</b> Closed</div></div>
</div>
<div class="prose" style="margin-top:44px">
  <h2>What to have ready</h2>
  <p>If you are replacing a pump, the fastest call starts with the brand and model off
  the tag plate, the capacity you need in CFM, and the vacuum level your process runs at.
  If you do not have those, a photo of the plate and a description of what the pump does
  gets us most of the way.</p>
  <h2>If you are sending a pump in</h2>
  <p>Call first. We will tell you whether a rebuild makes sense before you pay freight
  on it.</p>
</div>""",
     "Contact Sterling Pump Systems in Highland, Michigan. Phone (248) 807-5405, "
     "Monday to Friday 9 to 5.")

# ──────────────────────────────────────────────────────── 404
_404 = ribbon("sterlingpumpsystems.com/404") + mast() + """
<main id="main"><div class="rail pagehead">
  <div class="eyebrow">Page not found</div>
  <h1>That page is not here</h1>
  <p class="lede">A unit page may have been retired, or the address may be
  mistyped. The catalogue below carries everything we currently list, and the
  shop can tell you in one call whether we have what you are after.</p>
  <div class="hero-cta" style="margin-top:26px">
    <a class="btn btn-a" href="catalog.html">Browse the catalog</a>
    <a class="btn btn-b" href="contact.html">Contact the shop</a>
  </div>
</div>
<section class="sec" style="margin-top:40px"><div class="rail">
  <div class="sec-head"><div><div class="eyebrow">Equipment</div>
    <h2 style="margin-top:10px;font-size:24px">Start from a category</h2></div></div>
  <div class="board"><div class="board-grid">""" + board + """</div></div>
</div></section></main>""" + FOOTER
open(os.path.join(OUT, "404.html"), "w").write(doc(
    "Page not found | Sterling Pump Systems", _404,
    "That page is not here. Browse the Sterling Pump Systems equipment catalog "
    "or call the shop in Highland, Michigan.", path="404.html"))

pages = sorted(f for f in os.listdir(OUT) if f.endswith(".html"))
size = sum(os.path.getsize(os.path.join(OUT, f)) for f in pages)
imgsz = sum(os.path.getsize(os.path.join(OUT, "img", f))
            for f in os.listdir(os.path.join(OUT, "img")))
print("pages: %d (%.0f KB) | images: %.1f MB | total %.1f MB"
      % (len(pages), size / 1024, imgsz / 1048576, (size + imgsz) / 1048576))
print("facets:", [f[1] for f in FACETS])
