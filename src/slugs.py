"""One canonical slug per unit, used by both the photo fetcher and the builder.

Sterling lists the same model in several specs — LPH-55320 appears as a carbon
steel bare pump and as a stainless explosion proof system — so brand+model alone
collides. The discriminator is appended only when it has to be.
"""
import re
from catalog_data import U, CATNAME


def _base(u):
    s = "{}-{}".format(u[1], u[2]).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _extra(u):
    """Shortest thing that actually distinguishes two listings of one model."""
    bits = []
    if u[4]:
        bits.append("%dcfm" % u[4])
    if u[6]:
        bits.append("stainless" if u[6] == "Stainless steel"
                    else ("carbon" if u[6] == "Carbon steel" else "cast-iron"))
    if u[9] == "Packaged system or skid":
        bits.append("system")
    elif u[9] == "Pump with motor":
        bits.append("with-motor")
    if u[5]:
        bits.append("%ghp" % u[5])
    return bits


def build_slugs():
    base = {}
    for i, u in enumerate(U):
        base.setdefault(_base(u), []).append(i)

    slugs = [None] * len(U)
    for b, idxs in base.items():
        if len(idxs) == 1:
            slugs[idxs[0]] = b
            continue
        # collision: add discriminators until each is unique
        for i in idxs:
            cand = b
            for e in _extra(U[i]):
                cand = cand + "-" + e
                if sum(1 for j in idxs
                       if (b + "-" + "-".join(_extra(U[j])[:len(cand.split("-")) ]))
                       == cand) == 1:
                    break
            slugs[i] = cand
    # final guard: force uniqueness
    seen = {}
    for i, s in enumerate(slugs):
        if s in seen:
            n = 2
            while "%s-%d" % (s, n) in seen:
                n += 1
            s = "%s-%d" % (s, n)
            slugs[i] = s
        seen[s] = i
    return slugs


SLUGS = build_slugs()
