# Profile hub: information architecture, hosting and the manifest pattern

> **December 2026 redesign:** the home page now shows six selected projects and experience, and `projects.html` lists everything else. The stat tiles, colored section accents and card grid described below are gone.

## 1. Information architecture

One hub, three surfaces that all point back to it:

```
LinkedIn (headline, About, Featured, Projects, weekly posts)
   │ link in first comment / Featured / Projects
   ▼
ravirs.github.io  ◄── GitHub profile README (ravirs/ravirs) links here
   ├── /                     Home
   │     hero: role, one-line positioning, CTA (Work · LinkedIn · GitHub)
   │     stats: 6 iPhone apps · 15 systems · 115 tests · 44/44 benchmarks (systems figures read from the Mission Control export)
   │     Featured (3): Fifteen systems (overview) · Clearspoke · InterviewAce
   │     Sections, each a grid of cards:
   │       iPhone apps (blue) ─ 6 cards
   │       Systems & data engineering (aqua) ─ three areas, one card per standalone repo:
   │                                           Storage & data (7) · AI infrastructure (5) · Distributed (3)
   │                                           each card links straight to the repo's page and source, with its
   │                                           verified requirement / test / benchmark counts; then NYC payroll pipelines
   │       AI agents, vision & quant tools (orange) ─ 7 cards
   │     Latest notes · How I work
   ├── /work/systems.html    Overview of the fifteen systems: method, figures, all 15 by area
   ├── /work/<id>.html       One page per non-systems item: tagline, status, link buttons, summary, highlights, screenshots, stack.
   │                         Each has its own 1200×630 social preview, so a LinkedIn link to it looks good.
   ├── /about.html           Bio, what I'm building, how I work, and "Skills, with evidence": every skill links to
   │                         the projects (or the specific systems pages) that show it, computed from manifests.
   ├── /notes/               Long-form versions of the weekly LinkedIn posts. These are the canonical copies that Medium links back to.
   ├── /feed.xml             RSS for the notes
   └── /hub-index.json       All cards as JSON, for reuse (the profile README is generated from the same data)

Existing sites stay where they are and are linked, not copied:
   ravirs.github.io/<slug>/   one page per systems repo: strata, tidelog, floe, flint, watermark, warden, snapshotdb,
                              nearline, kvpager, batchwise, steadyhand, toolgate, quorum, tandem, burrow
   ravirs.github.io/clearspoke/ · /swingprint-support/ · /bellwood-site/ · /littleletterlab/ · /flashy-friends/ · /phonics-cards/
```

**Card anatomy:** icon or monogram · name · kind (iPhone app, hackathon build…) · tagline (one sentence, under 160 characters) ·
one highlight · status chip (icon + label, never colour alone) · up to 3 stack chips · up to 3 link buttons.

**How each item links out (button order):** App Store → Website → Live demo → Demo video → Write-up → Source → Support → Privacy.
The first button is primary only when it's something to *use* (App Store, website, demo). Private source shows a "Source private" note
instead of a link that would 404.

**Status vocabulary:** On the App Store (set automatically once `links.app_store` exists) · Coming to the App Store · Active ·
Prototype · Learning project · Archived.

**What's deliberately left off:** empty and README-only repos, and the private "other web apps".

## 2. Where it lives

**Recommended: the `ravirs.github.io` user site.** Create a public repo named exactly `ravirs.github.io` and push this folder.
It is served at `https://ravirs.github.io/`, and your existing project sites keep working at their sub-paths
(`/clearspoke/`, `/strata/` and so on). Don't create folders in this repo with the same names as those repos.
Deploy with the included GitHub Actions workflow (`.github/workflows/pages.yml`), which runs `build.py` and publishes `dist/`.
It also rebuilds every Monday, so a change in any project's `showcase.json` or in the systems status export shows up without touching this repo.

**Custom domain (optional, later).** A short domain such as `ravisawant.dev` or `ravindrasawant.com` (check availability at any registrar)
reads better on a résumé. Two things to know first:
- Per GitHub's docs, a custom domain on the **user** site is also used for every project site that doesn't have its own:
  `clearspoke` would be served at `<domain>/clearspoke/`. Your App Store support and privacy URLs point at `ravirs.github.io/...`, so after
  switching, open each one and confirm it still loads (it should forward), or update the URLs in App Store Connect.
  If you'd rather not touch those at all, host the hub on Cloudflare Pages with the domain instead.
  Source: https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/about-custom-domains-and-github-pages
- To switch: set `site.custom_domain` in `hub.json` (the build writes `CNAME` and updates canonical and social-image URLs),
  add DNS records at the registrar, then set the domain in the repo's Pages settings and tick "Enforce HTTPS".

**Alternative: Cloudflare Pages.** Same build command (`python3 build.py`), output `dist`. Free, fast, and keeps a custom domain off your
github.io project sites. Choose it if you want the domain without the redirect side effect.

## 3. The manifest pattern

Every project can describe itself with one small file, and the hub aggregates them. It follows the same idea as
the systems repos (`project.json` per project, plus a verified status export from `mission-control/mc.py site-data`).
The systems repos already publish `project.json`, so the hub imports those directly instead of asking for a second file.

```
<any repo>/showcase.json          ← optional, owned by the project (schema: schema/showcase.schema.json)
        │  python3 build.py --fetch (or the weekly CI run) pulls it from raw.githubusercontent.com
        ▼
profile-hub/manifests/<id>.json   ← the hub's copy; works offline; the project's own file wins when present
        │
        ▼
build.py ── check ──► errors stop the build (bad status, private repo linked, missing image…), warnings are listed
        ├─► dist/ (site)    ├─► dist/hub-index.json    └─► profile-readme/README.md (python3 build.py readme)

<systems repo>/project.json  ← brand, name, description, problem, highlights, track, stack, repo, page
        │  build.py import-systems <folder> | github   (also part of --fetch)
        ▼
profile-hub/manifests/<slug>.json  (external: the card links straight to the repo's page)

~/claude15Impprjs/site/data/status.json  ← verified status written by `mc.py site-data` (not published)
        │  build.py --systems-status <path> copies it into data/systems-status.json (committed, so builds are reproducible)
        ▼
home-page stats, the featured card's metric line, the work page and the profile README badges
```

**Fields** (full schema in `schema/showcase.schema.json`): `id`, `name`, `full_name`, `section` (ios | systems | ai), `kind`, `tagline`,
`summary`, `status`, `status_note`, `platforms`, `stack` (also drives the skills page), `highlights`, `links` {app_store, site, demo, video,
writeup, source, support, privacy}, `repo`, `source_visibility`, `images` {icon, shots}, `metrics_from`, `updated`, `hidden`, `order`.

**Adding a project:** `python3 build.py new my-repo ai`, fill it in, set `"hidden": false`, build. Or commit a `showcase.json` to that repo
and run `--fetch`.

**Keeping the systems figures honest:** they are never typed by hand. When the Mission Control export changes, copy it in with `--systems-status`;
the hub, its social images and the profile README all change with it on the next build. If the systems repos ever publish a combined
`status.json`, set `systems_status.url` in `hub.json` and `--fetch` will pull it automatically.
