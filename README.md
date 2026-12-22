# Profile hub

The source for **https://ravirs.github.io**: one home for my iPhone apps, systems projects and AI tools, generated from one small
manifest per project. It links out to each project's own repo and page (the App Store support sites, and the fifteen systems repos such as
[Strata](https://ravirs.github.io/strata/) and [Tidelog](https://ravirs.github.io/tidelog/)) rather than copying them.

## Build and preview

```bash
python3 build.py --drafts
```

```bash
python3 -m http.server 8000 --directory dist
```

Then open http://localhost:8000. Python 3.12+, standard library only; with [Pillow](https://pypi.org/project/pillow/) installed the build
also renders a 1200×630 social preview image per page (what LinkedIn shows when you share a link).

| Command | What it does |
|---|---|
| `python3 build.py` | Check every manifest, then build `dist/` (notes marked `draft: true` are skipped) |
| `python3 build.py --drafts` | Same, including draft notes (for previewing) |
| `python3 build.py --fetch` | First pull each public repo's own `showcase.json` and the systems status export |
| `python3 build.py check` | Validate only: errors (bad status, a private repo linked, missing image…) and warnings |
| `python3 build.py readme` | Regenerate `profile-readme/README.md` for the `ravirs/ravirs` profile repo |
| `python3 build.py new <id> <section>` | Start a manifest (hidden until you set `"hidden": false`) |
| `python3 build.py import-systems ~/claude15Impprjs/projects` | Recreate the 15 systems cards from their `project.json` (`github` instead of a folder reads the repos) |
| `python3 build.py --systems-status <status.json>` | Copy a fresh Mission Control status export in before building |

## Layout

| Path | What it is |
|---|---|
| `hub.json` | Site config: name, headline, photo, links, the home page's selected projects and experience, sections, skills groups |
| `manifests/*.json` | One card per project ([schema](schema/showcase.schema.json)) |
| `content/about.md` | About page text |
| `content/notes/*.md` | Long-form notes (front matter: `title`, `date`, `summary`, `draft`) |
| `static/` | CSS, fonts (IBM Plex Sans, OFL), favicon, app icons and screenshots |
| `data/systems-status.json` | Snapshot of the verified status from Mission Control (`mission-control/mc.py site-data`), for the figures and per-card evidence chips |
| `profile-readme/README.md` | Generated GitHub profile README |
| `docs/plan.md` | Information architecture, hosting and the manifest pattern |
| `private/` | Local only (git-ignored): LinkedIn drafts, the publish checklist and the repo inventory |
| `.github/workflows/pages.yml` | Builds and deploys to GitHub Pages on push and every Monday |

## Updating

- **An app goes live:** add its App Store URL to `links.app_store` in its manifest. The card switches to "On the App Store" with a download button.
- **New project:** `python3 build.py new <id> <section>`, or commit a `showcase.json` to that project's repo and build with `--fetch`.
- **New weekly note:** add `content/notes/YYYY-MM-DD-slug.md` with `draft: false`, build, push. Republish on Medium with the canonical link set to the note's URL.
- **Home page projects:** edit `selected` in `hub.json`. Every other project appears on `projects.html`.
- **Photo:** put it in `static/img/home/` and set `site.photo` in `hub.json`, for example `img/home/photo.jpg`. A placeholder is there now.
- **Custom domain:** set `site.custom_domain` in `hub.json` (see `docs/plan.md` first).

Many of these projects were built with AI pair programmers, mostly Claude Code, and so was this site generator.
