# Sterling Pump Systems

Production website for Sterling Pump Systems, Highland, Michigan.
Owned by Sterling Pump Parts and Services. Built and maintained by
The Quill Company.

## Layout

    public/        the site Netlify serves. 117 pages, 110 units, 207 photos.
    src/           the generator that produces public/. Not served.
    netlify.toml   publish directory and cache headers.

`public/` is the publish directory, so nothing in `src/` is reachable from a
URL. Do not set publish to the repo root: that would serve `catalog_data.py`
to anyone who guessed the path.

## Deploying

Netlify serves `public/` on every push to `Main_2`, this repository's default branch. There is no build step, so a
deploy is a file copy and takes seconds. Every deploy is atomic and can be
rolled back from the Netlify dashboard.

## Rebuilding

    cd src
    LIVE=1 python3 build2.py ../public     # regenerate the live pages
    LIVE=1 python3 assets.py ../public     # favicons, share image, sitemap, robots
    python3 audit.py ../public             # broken refs, SEO gaps, a11y, weight

For a staging copy, drop `LIVE=1` and build into a scratch directory instead:

    python3 build2.py ../review
    python3 assets.py ../review

`LIVE=1` is the only thing separating the two. Without it every page carries a
`noindex` tag and `robots.txt` disallows everything, so a staging copy can never
compete with the real site in search. Never put a non-LIVE build on the live
domain, and never put a LIVE build anywhere else.

Both scripts take the output directory as an argument and default to `site/`.
Photographs are not regenerated; rebuilding into `public/` leaves `public/img`
untouched.

## The canonical domain

`DOMAIN` is set in both `src/build2.py` and `src/assets.py` and must match in
both. It is currently `https://www.sterlingpumpsystems.com`. Every canonical
URL, the sitemap and all social tags are built from it. If the site moves
hostname, change it in both files and rebuild, or the pages will tell Google the
canonical lives somewhere the server redirects away from.

Because www is the canonical host, the apex domain must redirect to it rather
than serve the site in parallel.

## Sources

Nothing on this site is asserted beyond what these state:

- Copy, phone numbers, address, hours: sterlingpumpsystems.com
- Catalog and specifications: surplusrecord.com/dealer/sterling-pump-systems/,
  cross-referenced against the eBay store, 08 Dec 2026
- Photography: Sterling's own listings

Specification rows that neither source states render as "Pending tag plate"
rather than being filled in. Keep it that way.

## History

Before December 2026 this repository held a flat 112-file review build served by
GitHub Pages. That layout is gone. If GitHub Pages is still enabled on this
repository, turn it off: a second crawlable copy of the site at a github.io URL
competes with the real domain in search.
