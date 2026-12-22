#!/usr/bin/env python3
"""Profile hub: one static site that aggregates small per-project manifests.

  python3 build.py                    # check manifests, build the site into dist/
  python3 build.py --drafts           # also render notes marked `draft: true`
  python3 build.py --fetch            # first pull showcase.json from each public repo and the systems status export
  python3 build.py check              # validate only
  python3 build.py readme             # regenerate profile-readme/README.md (the ravirs/ravirs profile README)
  python3 build.py new <id> <section> # write a starter manifests/<id>.json
  python3 build.py import-systems ~/claude15Impprjs/projects   # (re)create the 15 systems cards from project.json
  python3 build.py --systems-status ~/claude15Impprjs/site/data/status.json   # refresh the verified figures

Standard library only. If Pillow is installed it also renders 1200x630 social preview images (og:image) for LinkedIn.
Inputs: hub.json (site config), manifests/*.json (one card per project), content/about.md, content/notes/*.md,
static/ (CSS and images), data/systems-status.json (verified status from mission-control/mc.py site-data).
Systems cards are imported from each systems repo's own project.json (python3 build.py import-systems <folder>|github).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
e = html.escape

SECTION_KEYS = {"ios", "systems", "ai"}
STATUS = {  # key -> (level, glyph, label for iOS apps, label for everything else)
    "live": ("good", "✓", "On the App Store", "Live"),
    "review": ("info", "•", "Coming to the App Store", "In review"),
    "active": ("good", "✓", "Active", "Active"),
    "prototype": ("info", "•", "Prototype", "Prototype"),
    "learning": ("info", "•", "Learning project", "Learning project"),
    "archived": ("muted", "–", "Archived", "Archived"),
}
LINKS = [  # manifest key -> button label, in display order
    ("app_store", "App Store"), ("site", "Website"), ("demo", "Live demo"), ("video", "Demo video"),
    ("writeup", "Write-up"), ("source", "Source"), ("support", "Support"), ("privacy", "Privacy"),
]
REQUIRED = ["id", "name", "section", "tagline", "status"]


# ---------------------------------------------------------------------------------------------------- loading
def load_config() -> dict:
    return json.loads((ROOT / "hub.json").read_text())


def load_manifests() -> list[dict]:
    out = []
    for f in sorted((ROOT / "manifests").glob("*.json")):
        m = json.loads(f.read_text())
        m["_file"] = f.name
        out.append(m)
    return out


def load_systems(cfg: dict) -> dict:
    snap = ROOT / cfg["systems_status"]["snapshot"]
    return json.loads(snap.read_text()) if snap.exists() else {"kpis": {}, "projects": {}}


def _ssl_context():
    """python.org builds on macOS ship without system CAs; fall back to certifi or the system bundle when present."""
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    for path in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
        if Path(path).exists():
            return ssl.create_default_context(cafile=path)
    return ssl.create_default_context()


def _get(url: str) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "profile-hub-build"})
        with urllib.request.urlopen(req, timeout=8, context=_ssl_context()) as r:
            return r.read() if r.status == 200 else None
    except urllib.error.HTTPError as ex:
        if ex.code != 404:
            print(f"  {url}: HTTP {ex.code}")
        return None
    except Exception as ex:
        print(f"  {url}: {type(ex).__name__}: {ex}")
        return None


def fetch(cfg: dict, manifests: list[dict]) -> None:
    """Pull each public repo's own manifest (it wins over the local copy) and the systems status export, if one is published.

    Systems repos publish project.json; every other repo may publish showcase.json."""
    n = import_systems("github")
    if n:
        print(f"  refreshed {n} systems cards from their repos' project.json")
    get = _get
    for m in manifests:
        if m.get("repo") and m.get("source_visibility") == "public" and m.get("imported_from") != "project.json":
            raw = get(f"https://raw.githubusercontent.com/{m['repo']}/HEAD/showcase.json")
            if raw:
                remote = json.loads(raw)
                remote.pop("images", None)  # images are served from this repo's static/
                (ROOT / "manifests" / m["_file"]).write_text(json.dumps({**{k: v for k, v in m.items() if k != "_file"}, **remote},
                                                                       indent=2, ensure_ascii=False) + "\n")
                print(f"  fetched showcase.json from {m['repo']}")
    url = cfg["systems_status"].get("url")
    raw = get(url) if url else None
    if raw:
        (ROOT / cfg["systems_status"]["snapshot"]).write_bytes(raw)
        print("  refreshed systems status snapshot")
    else:
        print("  no published systems status to fetch; keeping data/systems-status.json"
              " (refresh it with --systems-status <path to mission-control's site-data export>)")


# ---------------------------------------------------------------------------------------------------- checking
def check(cfg: dict, manifests: list[dict]) -> tuple[list[str], list[str]]:
    errors, warnings, seen = [], [], set()
    sections = {s["key"] for s in cfg["sections"]}
    for m in manifests:
        where = m["_file"]
        for k in REQUIRED:
            if not m.get(k):
                errors.append(f"{where}: missing '{k}'")
        if m.get("id") in seen:
            errors.append(f"{where}: duplicate id '{m['id']}'")
        seen.add(m.get("id"))
        if m.get("section") not in sections:
            errors.append(f"{where}: section '{m.get('section')}' is not one of {sorted(sections)}")
        if m.get("status") not in STATUS:
            errors.append(f"{where}: status '{m.get('status')}' is not one of {sorted(STATUS)}")
        for k, v in (m.get("links") or {}).items():
            if k not in dict(LINKS):
                errors.append(f"{where}: unknown link '{k}'")
            elif v and not v.startswith("https://"):
                errors.append(f"{where}: link '{k}' must be an https URL")
        if m.get("source_visibility") == "private" and (m.get("links") or {}).get("source"):
            errors.append(f"{where}: source is private, so links.source would 404 for visitors; remove it or make the repo public")
        imgs = m.get("images") or {}
        for p in [imgs.get("icon")] + list(imgs.get("shots", [])):
            if p and not (ROOT / "static" / p).exists():
                errors.append(f"{where}: image static/{p} not found")
        if len(imgs.get("captions", [])) > len(imgs.get("shots", [])):
            errors.append(f"{where}: more captions than shots")
        if imgs.get("layout", "tall") not in ("tall", "wide"):
            errors.append(f"{where}: images.layout must be 'tall' or 'wide'")
        if m.get("hidden"):
            continue
        if len(m.get("tagline", "")) > 160:
            warnings.append(f"{where}: tagline is {len(m['tagline'])} characters; cards read best under 160")
        if m.get("section") == "ios" and not (m.get("links") or {}).get("app_store"):
            warnings.append(f"{where}: no App Store link yet, so the card says “{STATUS[m['status']][2]}”")
        if m.get("status") == "live" and m.get("section") == "ios" and not (m.get("links") or {}).get("app_store"):
            errors.append(f"{where}: status 'live' needs links.app_store")
        if m.get("external") and not ((m.get("links") or {}).get("site") and (m.get("links") or {}).get("source")):
            errors.append(f"{where}: external items need links.site and links.source (the card links straight to them)")
        if not any((m.get("links") or {}).values()) and m.get("metrics_from") != "systems":
            warnings.append(f"{where}: no public links; the card has nothing to click through to")
    for fid in cfg.get("featured", []):
        if fid not in seen:
            errors.append(f"hub.json: featured id '{fid}' has no manifest")
    return errors, warnings


# ---------------------------------------------------------------------------------------------------- markdown
def inline(t: str) -> str:
    t = e(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1" loading="lazy">', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<em>\1</em>", t)


def markdown(md: str) -> str:
    out, lines, i = [], md.splitlines(), 0
    block = re.compile(r"^(#|>|```|\s*([*-]|\d+\.)\s)")
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append(f"<pre><code>{e(chr(10).join(lines[i + 1:j]))}</code></pre>")
            i = j + 1
        elif ln.startswith("#"):
            level = min(6, len(ln) - len(ln.lstrip("#")))
            text = ln.lstrip("#").strip()
            anchor = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            out.append(f'<h{level} id="{anchor}">{inline(text)}</h{level}>')
            i += 1
        elif ln.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i].lstrip("> ").strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
        elif re.match(r"^\s*([*-]|\d+\.)\s", ln):
            tag = "ol" if re.match(r"^\s*\d+\.", ln) else "ul"
            items = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", ">", "```")):
                if re.match(r"^\s*([*-]|\d+\.)\s", lines[i]):
                    items.append(re.sub(r"^\s*([*-]|\d+\.)\s+", "", lines[i]))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(it)}</li>" for it in items) + f"</{tag}>")
        elif ln.strip():
            para = []
            while i < len(lines) and lines[i].strip() and not block.match(lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
        else:
            i += 1
    return "\n".join(out)


def front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    head, body = text[4:].split("\n---\n", 1)
    meta = {}
    for ln in head.splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            v = v.strip().strip('"')
            meta[k.strip()] = {"true": True, "false": False}.get(v, v)
    return meta, body


def load_notes(drafts: bool) -> list[dict]:
    notes = []
    for f in sorted((ROOT / "content" / "notes").glob("*.md")):
        meta, body = front_matter(f.read_text())
        if meta.get("draft") and not drafts:
            continue
        meta.setdefault("slug", f.stem)
        meta["html"] = markdown(body)
        notes.append(meta)
    return sorted(notes, key=lambda n: n.get("date", ""), reverse=True)


# ---------------------------------------------------------------------------------------------------- pieces
def status_of(m: dict) -> tuple[str, str]:
    st = m["status"]
    if m.get("section") == "ios" and (m.get("links") or {}).get("app_store"):
        st = "live"
    lv, glyph, ios_label, label = STATUS[st]
    return lv, ios_label if m.get("section") == "ios" else label


def chip(text: str, cls: str = "") -> str:
    return f'<span class="chip {cls}">{e(text)}</span>'


def status_chip(m: dict) -> str:
    lv, label = status_of(m)
    glyph = STATUS["live" if label in ("On the App Store", "Live") else m["status"]][1]
    return f'<span class="chip status lv-{lv}"><span class="dot" aria-hidden="true">{glyph}</span>{e(label)}</span>'


def link_row(m: dict, up: str, primary_first: bool = True, limit: int | None = None, note_private: bool = True) -> str:
    links = m.get("links") or {}
    items = [(k, lbl, links[k]) for k, lbl in LINKS if links.get(k)]
    if limit:
        items = items[:limit]
    out = []
    for n, (k, lbl, url) in enumerate(items):
        cls = "btn primary" if (n == 0 and primary_first and k in ("app_store", "site", "demo")) else "btn"
        lbl = "Project page" if (k == "site" and m.get("external")) else lbl
        out.append(f'<a class="{cls}" href="{e(url)}" rel="noopener">{e(lbl)} <span aria-hidden="true">↗</span></a>')
    if note_private and m.get("source_visibility") == "private":
        out.append('<span class="chip muted-chip" title="The source repository is private">Source private</span>')
    return "".join(out)


def thumb(m: dict, up: str, size: str = "") -> str:
    icon = (m.get("images") or {}).get("icon")
    if icon:
        return f'<img class="icon {size}" src="{up}assets/{e(icon)}" alt="" width="64" height="64" loading="lazy">'
    letters = "".join(w[0] for w in re.findall(r"[A-Za-z0-9]+", m["name"])[:2]).upper()
    return f'<span class="icon mono {size}" aria-hidden="true">{e(letters)}</span>'


def systems_kpis(systems: dict) -> dict:
    k = systems.get("kpis", {})
    return {"projects": k.get("projects", 0), "tests_passed": k.get("tests_passed", 0),
            "bench": f"{k.get('bench_met', 0)}/{k.get('bench_total', 0)}", "p0": f"{k.get('p0_pass', 0)}/{k.get('p0_total', 0)}",
            "loc": k.get("loc", 0), "when": systems.get("generated_at", "")[:10]}


def verified_chips(m: dict, systems: dict) -> str:
    """Per-project evidence from the systems status export: requirements, tests and benchmark targets."""
    st = (systems.get("projects") or {}).get(m.get("status_id", ""))
    if not st:
        return ""
    t, b = st.get("tests") or {}, st.get("benchmark") or {}
    targets = b.get("targets", [])
    met = sum(1 for x in targets if x.get("met"))
    out = [(st["p0_pass"] == st["p0_total"], f"{st['p0_pass']}/{st['p0_total']} core requirements"),
           (bool(t.get("passed")) and not t.get("failed"), f"{t.get('passed', 0)} tests passing")]
    if targets:
        out.append((met == len(targets), f"{met}/{len(targets)} benchmark targets"))
    return "".join(f'<span class="chip status lv-{"good" if ok else "info"}"><span class="dot" aria-hidden="true">'
                   f'{"✓" if ok else "•"}</span>{e(lbl)}</span>' for ok, lbl in out)


def href(m: dict, up: str) -> str:
    """Where a card points: its own page on the hub, or (for external items) the project's own site."""
    return (m.get("links") or {}).get("site") if m.get("external") else f"{up}work/{m['id']}.html"


def systems_list(manifests: list[dict], cfg: dict, up: str = "") -> str:
    """The standalone systems repos grouped by track, each linking to its own page and source."""
    tracks = next(s for s in cfg["sections"] if s["key"] == "systems").get("tracks", [])
    out = []
    for tr in tracks:
        items = sorted((m for m in manifests if m.get("track") == tr["key"] and m.get("external")), key=lambda m: m.get("order", 99))
        if not items:
            continue
        rows = "".join(f'<li><a href="{e(m["links"]["site"])}"><b>{e(m["name"])}</b></a> <span class="muted">{e(m.get("kind", ""))}</span>'
                       f' · <a class="small" href="{e(m["links"]["source"])}">source</a></li>' for m in items)
        out.append(f'<div><h3>{e(tr["title"])}</h3><ul class="sublist">{rows}</ul></div>')
    return f'<div class="tracklist">{"".join(out)}</div>' if out else ""


def card(m: dict, up: str, systems: dict | None = None) -> str:
    hl = (m.get("highlights") or [])[:1]
    ext = m.get("external")
    chips = verified_chips(m, systems or {}) if ext else status_chip(m) + "".join(chip(s) for s in (m.get("stack") or [])[:3])
    return f"""<article class="card sec-{e(m['section'])}">
  <a class="card-main" href="{e(href(m, up))}"{' rel="noopener"' if ext else ''}>
    <div class="card-head">{thumb(m, up)}<div><h3>{e(m['name'])}</h3><p class="kind">{e(m.get('kind', ''))}</p></div></div>
    <p class="tagline">{e(m['tagline'])}</p>
    {''.join(f'<p class="hl">{e(h)}</p>' for h in hl)}
  </a>
  <div class="card-foot"><div class="chips">{chips}</div>
  <div class="links">{link_row(m, up, limit=3, note_private=m['section'] != 'ios')}</div></div>
</article>"""


def from_project_json(pj: dict) -> dict:
    """Map a systems repo's own project.json onto a hub card. The repo stays the source of truth."""
    stack = [s.strip() for s in pj.get("stack", "").split("·") if s.strip()]
    desc = pj.get("description") or pj.get("tagline", "")
    head, sep, rest = desc.partition(": ")
    if sep and rest and head.lower().split()[-1] in KINDS.get(pj["id"], "").lower():  # "Spark-style batch engine: lazy lineage..."
        desc = rest[0].upper() + rest[1:]
    return {"schema": 1, "id": pj["slug"], "name": pj.get("brand") or pj["name"], "full_name": f"{pj.get('brand')}: {KINDS.get(pj['id'], pj['name'])}",
            "section": "systems", "track": pj.get("track"), "order": pj.get("track_order", 99), "kind": KINDS.get(pj["id"], pj["name"]),
            "tagline": desc, "summary": pj.get("problem", ""), "status": "active",
            "stack": stack + TRACK_TAGS.get(pj["id"], []), "highlights": pj.get("highlights", []),
            "links": {k: "" for k, _ in LINKS} | {"site": pj.get("page", ""), "source": pj.get("repo", "")},
            "repo": (pj.get("repo") or "").replace("https://github.com/", ""), "source_visibility": "public",
            "status_id": pj["id"], "external": True, "imported_from": "project.json", "images": {}, "hidden": False}


# Short descriptors per systems project id (the names approved with the repo split); project.json's "name" is the longer original.
KINDS = {"01": "LLM inference scheduler", "02": "Paged KV cache", "03": "Iceberg-style table format", "04": "Kafka-style log broker",
         "05": "Durable agent runtime", "06": "LSM-tree key-value engine", "07": "HNSW vector index", "08": "Spark-style batch engine",
         "09": "MCP gateway", "10": "Raft consensus simulator", "11": "Event-time stream processor", "12": "Data governance catalog",
         "13": "MVCC transaction engine", "14": "Container runtime in Go", "15": "CRDT collaborative editor"}

# Skill tags per systems project id, so the skills table can find them (project.json's stack lists only the language and libraries).
TRACK_TAGS = {"01": ["LLM serving"], "02": ["LLM serving"], "03": ["Iceberg", "Lakehouse"], "04": ["Kafka", "WAL"],
              "05": ["Agent runtime"], "06": ["LSM tree", "WAL"], "07": ["Vector search"], "08": ["Spark"], "09": ["MCP"],
              "10": ["Raft"], "11": ["Stream processing"], "12": ["Lakehouse", "Data governance"], "13": ["MVCC", "WAL"],
              "14": ["Go", "Linux namespaces"], "15": ["CRDT"]}


def import_systems(source: str) -> int:
    """Write manifests/<slug>.json from each systems project.json: a local folder of projects, or 'github' for the repos."""
    n = 0
    if source == "github":
        for f in sorted((ROOT / "manifests").glob("*.json")):
            m = json.loads(f.read_text())
            if m.get("imported_from") != "project.json":
                continue
            raw = _get(f"https://raw.githubusercontent.com/{m['repo']}/HEAD/project.json")
            if raw:
                f.write_text(json.dumps(from_project_json(json.loads(raw)), indent=2, ensure_ascii=False) + "\n")
                n += 1
            else:
                print(f"  {m['repo']}: project.json not reachable yet; keeping the local copy")
        return n
    for pjf in sorted(Path(source).expanduser().glob("*/project.json")):
        pj = json.loads(pjf.read_text())
        if pj.get("slug"):
            (ROOT / "manifests" / f"{pj['slug']}.json").write_text(json.dumps(from_project_json(pj), indent=2, ensure_ascii=False) + "\n")
            n += 1
    return n


# ---------------------------------------------------------------------------------------------------- page chrome
def page(cfg: dict, title: str, body: str, depth: int = 0, description: str | None = None, path: str = "",
         og: str = "og/home.png", nav: str = "") -> str:
    s = cfg["site"]
    up = "../" * depth
    base = site_url(cfg)
    desc = description or s["headline"]
    url = f"{base}/{path}"
    navs = [("index.html#work", "Work", "work"), ("ai/", "AI projects", "ai"), ("about.html", "About & skills", "about"), ("notes/index.html", "Notes", "notes")]
    links = "".join(f'<a href="{up}{href}"{" aria-current=\"page\"" if key == nav else ""}>{lbl}</a>' for href, lbl, key in navs)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="author" content="{e(s['name'])}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(s['name'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(base)}/assets/{e(og)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="{e(s['name'])}: notes" href="{up}feed.xml">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="wrap nav-inner">
  <a class="brand" href="{up}index.html"><span class="mark" aria-hidden="true">RS</span>{e(s['name'])}</a>
  <nav aria-label="Main">{links}<a href="{e(s['github'])}" rel="me">GitHub</a><a href="{e(s['linkedin'])}" rel="me">LinkedIn</a></nav>
</div></header>
<main id="main" class="wrap">
{body}
</main>
<footer class="foot"><div class="wrap">
  <p><a href="{e(s['linkedin'])}" rel="me">LinkedIn</a> · <a href="{e(s['github'])}" rel="me">GitHub</a>{f' · <a href="mailto:{e(s["email"])}">Email</a>' if s.get('email') else ''}
  · <a href="{up}feed.xml">RSS</a> · © {datetime.now().year} {e(s['name'])}</p>
  <p class="muted">{e(s['ai_note'])}</p>
  <p class="muted small">This site is generated from one small manifest per project. <a href="{e(s['github'])}/{e(cfg['site']['github_user'])}.github.io">How it's built</a>.</p>
</div></footer>
</body>
</html>
"""


def site_url(cfg: dict) -> str:
    d = cfg["site"].get("custom_domain")
    return f"https://{d}" if d else cfg["site"]["base_url"].rstrip("/")


# ---------------------------------------------------------------------------------------------------- pages
def stat_value(spec: str, manifests: list[dict], kp: dict) -> str:
    kind, _, key = spec.partition(":")
    if kind == "count":
        return str(sum(1 for m in manifests if m["section"] == key))
    if kind == "systems":
        return str(kp.get(key, "–"))
    return spec


def index_page(cfg: dict, manifests: list[dict], systems: dict, notes: list[dict]) -> str:
    s, kp = cfg["site"], systems_kpis(systems)
    by_id = {m["id"]: m for m in manifests}
    stats = "".join(f'<div class="stat"><b>{e(stat_value(st["value"], manifests, kp))}</b><span>{e(st["label"])}</span></div>'
                    for st in cfg["stats"])
    feats = []
    for fid in cfg["featured"]:
        m = by_id[fid]
        extra, links = "", link_row(m, '', limit=3)
        if m.get("metrics_from") == "systems":
            extra = (f'<p class="metric-line">{e(kp["p0"])} core requirements verified · {e(str(kp["tests_passed"]))} tests passing'
                     f' · {e(kp["bench"])} benchmark targets met</p>'
                     + '<p class="brands">' + " · ".join(f'<a href="{e(x["links"]["site"])}">{e(x["name"])}</a>'
                                                       for x in sorted((x for x in manifests if x.get("external")),
                                                                       key=lambda x: (_track_index(cfg, x), x.get("order", 99)))) + "</p>")
            links = ('<a class="btn primary" href="#systems">Browse all fifteen</a>'
                     f'<a class="btn" href="work/{e(m["id"])}.html">How they’re built</a>')
        shots = (m.get("images") or {}).get("shots", [])[:2]
        gallery = "".join(f'<img src="assets/{e(p)}" alt="{e(m["name"])} screenshot" loading="lazy">' for p in shots)
        feats.append(f"""<article class="feature sec-{e(m['section'])}">
  <div class="feature-text"><p class="kicker">{e(next(x['title'] for x in cfg['sections'] if x['key'] == m['section']))}</p>
  <h3><a href="{e(href(m, ''))}">{e(m.get('full_name') or m['name'])}</a></h3>
  <p>{e(m['tagline'])}</p>{extra}
  {'' if m.get('metrics_from') else f'<div class="chips">{status_chip(m)}</div>'}
  <div class="links">{links}</div></div>
  {f'<div class="feature-shots">{gallery}</div>' if gallery else ''}
</article>""")
    secs = []
    for sec in cfg["sections"]:
        items = sorted((m for m in manifests if m["section"] == sec["key"] and not m.get("metrics_from")), key=lambda m: m.get("order", 99))
        groups = []
        for tr in sec.get("tracks", []):
            tr_items = [m for m in items if m.get("track") == tr["key"]]
            if tr_items:
                count = f'{len(tr_items)} {"repo" if len(tr_items) == 1 else "repos"}'
                blurb = f'<p class="muted track-blurb">{e(tr["blurb"])}</p>' if tr.get("blurb") else ""
                cards = "".join(card(m, "", systems) for m in tr_items)
                groups.append(f'<div class="track"><h3 class="track-title">{e(tr["title"])} <span class="muted small">{count}</span></h3>'
                              f'{blurb}<div class="grid">{cards}</div></div>')
        rest = [m for m in items if not m.get("track")]
        if rest:
            title = f'<h3 class="track-title">{e(sec.get("rest_title", ""))}</h3>' if groups and sec.get("rest_title") else ""
            groups.append(f'<div class="track">{title}<div class="grid">{"".join(card(m, "", systems) for m in rest)}</div></div>')
        secs.append(f"""<section class="section sec-{e(sec['key'])}" id="{e(sec['key'])}" aria-labelledby="h-{e(sec['key'])}">
  <div class="section-head"><h2 id="h-{e(sec['key'])}"><span class="swatch" aria-hidden="true"></span>{e(sec['title'])}</h2>
  <p class="muted">{e(sec['blurb'])}</p></div>
  {''.join(groups)}
</section>""")
    latest = ""
    if notes:
        latest = ('<section class="section" id="notes"><div class="section-head"><h2>Latest notes</h2>'
                  '<p class="muted">Short write-ups of what I learned building these.</p></div><ul class="notes">'
                  + "".join(f'<li><a href="notes/{e(n["slug"])}.html">{e(n["title"])}</a><span class="muted small">{e(n.get("date", ""))}</span></li>'
                            for n in notes[:3]) + "</ul></section>")
    body = f"""
<section class="hero">
  <p class="kicker">{e(s['role'])}</p>
  <h1>{e(s['name'])}</h1>
  <p class="lede">{e(s['headline'])}</p>
  <p class="sub">{e(s['lede'])}</p>
  <p class="cta"><a class="btn primary" href="#work">See the work</a><a class="btn" href="ai/">Try the AI demos</a><a class="btn" href="{e(s['linkedin'])}" rel="me">Connect on LinkedIn</a><a class="btn" href="{e(s['github'])}" rel="me">GitHub</a></p>
</section>
<section class="stats" aria-label="At a glance">{stats}</section>
<p class="muted small asof">Systems figures come from the verified status export of my local test dashboard{f', {e(kp["when"])}' if kp['when'] else ''}.</p>
<section class="section" id="work" aria-labelledby="h-featured"><div class="section-head"><h2 id="h-featured">Featured</h2></div>
<div class="features">{''.join(feats)}</div></section>
{''.join(secs)}
{latest}
<section class="section how"><div class="section-head"><h2>How I work</h2></div><div class="cols">
  <div><h3>Requirements first</h3><p>Each project starts from a short product requirements doc: the problem, what must be true, how it will be tested and what the benchmark should show.</p></div>
  <div><h3>Evidence over claims</h3><p>Tests trace back to requirements, and benchmarks are written as hypotheses and reported as met or missed, including the unflattering results.</p></div>
  <div><h3>Private by default</h3><p>The apps run on the device, with no accounts, ads or tracking, and each one has a public support and privacy page.</p></div>
  <div><h3>AI pair programming, openly</h3><p>{e(s['ai_note'])}</p></div>
</div><p><a href="about.html">More about me and my skills →</a></p></section>"""
    return page(cfg, f"{s['name']} · {s['role']}", body, nav="work")


def _track_index(cfg: dict, m: dict) -> int:
    keys = [t["key"] for s in cfg["sections"] for t in s.get("tracks", [])]
    return keys.index(m["track"]) if m.get("track") in keys else len(keys)


def work_page(cfg: dict, m: dict, systems: dict, prev: dict | None, nxt: dict | None,
              all_manifests: list[dict] | None = None) -> str:
    sec = next(x for x in cfg["sections"] if x["key"] == m["section"])
    kp = systems_kpis(systems)
    metrics = ""
    if m.get("metrics_from") == "systems":
        metrics = (f'<section class="stats small-stats" aria-label="Verified status">'
                   f'<div class="stat"><b>{e(str(kp["projects"]))}</b><span>standalone repos</span></div>'
                   f'<div class="stat"><b>{e(kp["p0"])}</b><span>core requirements verified</span></div>'
                   f'<div class="stat"><b>{e(str(kp["tests_passed"]))}</b><span>acceptance tests passing</span></div>'
                   f'<div class="stat"><b>{e(kp["bench"])}</b><span>benchmark targets met</span></div></section>'
                   f'<p class="muted small">From the verified status export of my local test dashboard'
                   f'{f", {e(kp["when"])}" if kp["when"] else ""}. Each repo has its own page with the architecture, '
                   f'requirement-to-test table and benchmark results.</p>'
                   f'<section><h2>The fifteen systems</h2>{systems_list(all_manifests or [], cfg, "../")}</section>')
    imgs = m.get("images") or {}
    shots, captions = imgs.get("shots", []), imgs.get("captions", [])

    def shot(n: int, p: str) -> str:
        cap = captions[n] if n < len(captions) else ""
        img = f'<img src="../assets/{e(p)}" alt="{e(cap or m["name"] + " screenshot " + str(n + 1))}" loading="lazy">'
        return f"<figure>{img}<figcaption>{e(cap)}</figcaption></figure>" if cap else img

    wide = " wide" if imgs.get("layout") == "wide" else ""
    gallery = (f'<section><h2>Screenshots</h2><div class="gallery{wide}">' + "".join(shot(n, p) for n, p in enumerate(shots))
               + "</div></section>") if shots else ""
    hls = m.get("highlights") or []
    hl = f'<section><h2>Highlights</h2><ul class="found">{"".join(f"<li>{e(h)}</li>" for h in hls)}</ul></section>' if hls else ""
    plat = " · ".join(p for p in (m.get("platforms") or []) if p.lower() not in m.get("kind", "").lower())
    pager = '<nav class="pager" aria-label="More work">' + (
        f'<a href="{e(prev["id"])}.html">← {e(prev["name"])}</a>' if prev else "<span></span>") + (
        f'<a href="{e(nxt["id"])}.html">{e(nxt["name"])} →</a>' if nxt else "<span></span>") + "</nav>"
    body = f"""
<article class="work sec-{e(m['section'])}">
  <p class="crumbs"><a href="../index.html#{e(sec['key'])}">{e(sec['title'])}</a></p>
  <div class="work-head">{thumb(m, '../', 'big')}<div>
    <h1>{e(m.get('full_name') or m['name'])}</h1>
    <p class="kind">{e(m.get('kind', ''))}{f' · {e(plat)}' if plat else ''}</p></div></div>
  <p class="lede">{e(m['tagline'])}</p>
  <div class="chips">{status_chip(m)}{f'<span class="chip">{e(m["status_note"])}</span>' if m.get('status_note') else ''}</div>
  <div class="links big-links">{link_row(m, '../')}</div>
  {metrics}
  <section><h2>What it is</h2><p>{e(m.get('summary', ''))}</p></section>
  {hl}
  {gallery}
  <section><h2>Built with</h2><div class="chips">{''.join(chip(s) for s in m.get('stack') or [])}</div></section>
  {pager}
</article>"""
    og = f"og/{m['id']}.png"
    return page(cfg, f"{m.get('full_name') or m['name']} · {cfg['site']['name']}", body, depth=1,
                description=m["tagline"], path=f"work/{m['id']}.html", og=og, nav="work")


def ai_page(cfg: dict) -> str:
    """/ai/: the AI projects that have a click-through demo, from data/ai-projects.json."""
    d = json.loads((ROOT / "data" / "ai-projects.json").read_text())
    s, first, groups = cfg["site"], True, []
    for g in d["groups"]:
        rows = []
        for p in g["projects"]:
            demo, code = f"{s['base_url']}/{p['id']}/", f"{s['github']}/{p['id']}"
            rows.append(f"""<article class="demo" id="{e(p['id'])}">
  <a class="demo-shot" href="{e(demo)}" tabindex="-1" aria-hidden="true"><img src="../assets/img/ai-projects/{e(p['id'])}.jpg" alt="{e(p['alt'])}" width="1280" height="800"{'' if first else ' loading="lazy"'}></a>
  <div><h3>{e(p['name'])}</h3>
  <p>{e(p['what'])}</p>
  <p><b>Try it:</b> {e(p['try'])}</p>
  <p class="demo-result"><b>{e(p['figure'])}</b> <span>{e(p['result'])}</span></p>
  <p class="muted small">{e(p['basis'])}</p>
  <div class="chips">{''.join(chip(x) for x in p['stack'])}</div>
  <div class="links"><a class="btn primary" href="{e(demo)}" aria-label="Open the {e(p['name'])} demo">Open the demo</a><a class="btn" href="{e(code)}" aria-label="{e(p['name'])} code on GitHub">Code on GitHub</a></div></div>
</article>""")
            first = False
        groups.append(f'<section class="section sec-ai"><div class="section-head"><h2>{e(g["title"])}</h2></div>{"".join(rows)}</section>')
    body = f"""
<section class="hero">
  <h1>{e(d['title'])}</h1>
  <p class="lede">{e(d['lede'])}</p>
  <p class="sub">{e(d['note'])}</p>
</section>
{''.join(groups)}"""
    return page(cfg, f"AI projects · {s['name']}", body, depth=1, description=d["lede"], path="ai/", nav="ai")


def about_page(cfg: dict, manifests: list[dict]) -> str:
    s = cfg["site"]
    about = ROOT / "content" / "about.md"
    intro = markdown(about.read_text()) if about.exists() else ""
    groups = []
    for g in cfg["skills"]:
        rows = []
        for it in g["items"]:
            tags = {t.lower() for t in it["tags"]}
            ev = [m for m in manifests if not m.get("metrics_from") and tags & {x.lower() for x in m.get("stack") or []}]
            ev.sort(key=lambda m: (["systems", "ios", "ai"].index(m["section"]), _track_index(cfg, m), m.get("order", 99)))
            links = "".join(f'<a class="chip link sec-{e(m["section"])}" href="{e(href(m, ""))}">{e(m["name"])}</a>' for m in ev[:7])
            rows.append(f'<tr><th scope="row">{e(it["label"])}</th><td>{links or "<span class=muted>–</span>"}</td></tr>')
        groups.append(f'<section><h2>{e(g["group"])}</h2><div class="table-wrap"><table class="skills"><thead><tr><th>Skill</th>'
                      f'<th>Where you can see it</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>')
    body = f"""
<article class="about">
  <p class="kicker">{e(s['role'])}</p>
  <h1>About me</h1>
  <div class="md">{intro}</div>
  <p class="cta"><a class="btn primary" href="{e(s['linkedin'])}" rel="me">Connect on LinkedIn</a><a class="btn" href="{e(s['github'])}" rel="me">GitHub</a></p>
  <h2 class="divider">Skills, with evidence</h2>
  <p class="muted">Each skill links to the projects that show it. The links are worked out from each project’s stack, so they stay current.</p>
  {''.join(groups)}
</article>"""
    return page(cfg, f"About · {s['name']}", body, description=f"About {s['name']}: {s['headline']}", path="about.html", nav="about")


def notes_index(cfg: dict, notes: list[dict]) -> str:
    items = "".join(f'<li><a href="{e(n["slug"])}.html">{e(n["title"])}</a><span class="muted small">{e(n.get("date", ""))}'
                    f'{" · draft" if n.get("draft") else ""}</span><p>{e(n.get("summary", ""))}</p></li>' for n in notes)
    body = f"""<article class="notes-page"><h1>Notes</h1>
<p class="lede">Weekly lessons from building apps, AI tools and systems from scratch. Each one is also posted on LinkedIn.</p>
{f'<ul class="notes long">{items}</ul>' if notes else '<p class="muted">The first note is coming soon.</p>'}</article>"""
    return page(cfg, f"Notes · {cfg['site']['name']}", body, depth=1, path="notes/", nav="notes")


def note_page(cfg: dict, n: dict) -> str:
    banner = '<p class="draft-banner">Draft: not listed publicly until <code>draft: false</code>.</p>' if n.get("draft") else ""
    body = f"""<article class="note">{banner}<p class="crumbs"><a href="index.html">Notes</a></p>
<h1>{e(n['title'])}</h1><p class="muted">{e(n.get('date', ''))}</p><div class="md">{n['html']}</div>
<p class="muted small">Comments and questions are welcome <a href="{e(cfg['site']['linkedin'])}">on LinkedIn</a>.</p></article>"""
    return page(cfg, f"{n['title']} · {cfg['site']['name']}", body, depth=1, description=n.get("summary"),
                path=f"notes/{n['slug']}.html", nav="notes")


def not_found(cfg: dict) -> str:
    base = site_url(cfg)
    body = f'<section class="hero"><h1>Page not found</h1><p class="lede">Try the <a href="{e(base)}/">home page</a>.</p></section>'
    return page(cfg, "Not found", body).replace('href="assets/', f'href="{base}/assets/')


def feed(cfg: dict, notes: list[dict]) -> str:
    base = site_url(cfg)
    items = "".join(
        f"<item><title>{e(n['title'])}</title><link>{base}/notes/{e(n['slug'])}.html</link><guid>{base}/notes/{e(n['slug'])}.html</guid>"
        f"<pubDate>{format_datetime(datetime.fromisoformat(n['date']).replace(tzinfo=timezone.utc)) if n.get('date') else ''}</pubDate>"
        f"<description>{e(n.get('summary', ''))}</description></item>" for n in notes if not n.get("draft"))
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{e(cfg["site"]["name"])}: notes</title>'
            f"<link>{base}/notes/</link><description>{e(cfg['site']['headline'])}</description>{items}</channel></rss>\n")


# ---------------------------------------------------------------------------------------------------- social images
def og_images(cfg: dict, manifests: list[dict], out: Path) -> int:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return 0
    def font(size: int, bold: bool = False):
        for p in ["/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/Helvetica.ttc",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
            try:
                f = ImageFont.truetype(p, size)
            except OSError:
                continue
            if bold and p.endswith("SFNS.ttf"):
                try:
                    f.set_variation_by_name("Bold")
                except Exception:
                    pass
            return f
        return ImageFont.load_default()
    colors = {"ios": "#2a78d6", "systems": "#1baf7a", "ai": "#eb6834"}
    def wrap(draw, text, f, width):
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = f"{cur} {w}".strip()
            if draw.textlength(t, font=f) <= width:
                cur = t
            else:
                lines.append(cur)
                cur = w
        return lines + [cur] if cur else lines
    def render(path: Path, kicker: str, title: str, text: str, accent: str, icon: str | None):
        img = Image.new("RGB", (1200, 630), "#fcfcfb")
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 1200, 14], fill=accent)
        x = 80
        if icon and (ROOT / "static" / icon).exists():
            ic = Image.open(ROOT / "static" / icon).convert("RGBA").resize((150, 150))
            mask = Image.new("L", (150, 150), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, 150, 150], radius=34, fill=255)
            img.paste(ic, (970, 80), mask)
        d.text((x, 90), kicker.upper(), font=font(28), fill="#52514e")
        y = 140
        for ln in wrap(d, title, font(68, True), 860 if icon else 1040)[:2]:
            d.text((x, y), ln, font=font(68, True), fill="#0b0b0b")
            y += 82
        y += 18
        for ln in wrap(d, text, font(34), 1040)[:4]:
            d.text((x, y), ln, font=font(34), fill="#52514e")
            y += 48
        d.text((x, 545), f"{cfg['site']['name']}  ·  {site_url(cfg).replace('https://', '')}", font=font(28), fill="#77766f")
        img.save(path, optimize=True)
    (out / "assets" / "og").mkdir(parents=True, exist_ok=True)
    s = cfg["site"]
    render(out / "assets" / "og" / "home.png", s["role"], s["name"], s["headline"], "#2a78d6", None)
    own = [m for m in manifests if not m.get("external")]  # external projects ship their own og.png
    for m in own:
        sec = next(x["title"] for x in cfg["sections"] if x["key"] == m["section"])
        render(out / "assets" / "og" / f"{m['id']}.png", sec, m.get("full_name") or m["name"], m["tagline"],
               colors.get(m["section"], "#2a78d6"), (m.get("images") or {}).get("icon"))
    return 1 + len(own)


# ---------------------------------------------------------------------------------------------------- outputs
def hub_index(cfg: dict, manifests: list[dict], systems: dict) -> str:
    """Machine-readable aggregate, so other sites (or the profile README) can reuse the same data."""
    base = site_url(cfg)
    items = [{k: v for k, v in m.items() if not k.startswith("_") and k not in ("hidden", "order")}
             | {"url": m["links"]["site"] if m.get("external") else f"{base}/work/{m['id']}.html"} for m in manifests]
    return json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "site": base,
                       "systems_kpis": systems_kpis(systems), "items": items}, indent=1, ensure_ascii=False) + "\n"


def profile_readme(cfg: dict, manifests: list[dict], systems: dict) -> str:
    s, kp, base = cfg["site"], systems_kpis(systems), site_url(cfg)
    by_sec = {sec["key"]: sorted((m for m in manifests if m["section"] == sec["key"]), key=lambda m: m.get("order", 99))
              for sec in cfg["sections"]}
    def first_link(m):
        L = m.get("links") or {}
        return L.get("app_store") or L.get("site") or L.get("source") or f"{base}/work/{m['id']}.html"
    sfs = next(m for m in manifests if m.get("metrics_from") == "systems")
    sys_sec = next(x for x in cfg["sections"] if x["key"] == "systems")
    lines = [f"# Hi, I'm {s['name'].split()[0]}", "",
             f"**{s['role']}.** {cfg['readme']['intro']}", "",
             f"\U0001F310 **[{base.replace('https://', '')}]({base})**: everything in one place · "
             f"\U0001F4BC [LinkedIn]({s['linkedin']})", "",
             " ".join(f"`{x}`" for x in cfg["readme"].get("tech", [])), "",
             f"## {sfs['full_name']}", "",
             f"{sfs['tagline']} [How they're built]({base}/work/{sfs['id']}.html).", "",
             f"`{kp['p0']} core requirements verified` · `{kp['tests_passed']} acceptance tests passing` · "
             f"`{kp['bench']} benchmark targets met`", "",
             "| Area | Repos |", "|---|---|"]
    for tr in sys_sec.get("tracks", []):
        items = sorted((m for m in manifests if m.get("track") == tr["key"] and m.get("external")), key=lambda m: m.get("order", 99))
        if not items:
            continue
        lines.append(f"| **{tr['title']}** | " + " · ".join(
            f"[{m['name']}]({m['links']['source']}) ({m['kind']})" for m in items) + " |")
    lines.append("")
    for m in by_sec.get("systems", []):
        if not m.get("external") and not m.get("metrics_from"):
            lines += [f"Also: [{m['name']}]({first_link(m)}): {m['tagline']}", ""]
    lines += ["## iPhone apps", "", "Private, offline-first, no accounts or tracking.", "", "| App | What it does | Links |", "|---|---|---|"]
    for m in by_sec.get("ios", []):
        L = m.get("links") or {}
        links = " · ".join(x for x in [f"[App Store]({L['app_store']})" if L.get("app_store") else "Coming to the App Store",
                                            f"[support]({L['support']})" if L.get("support") else "",
                                            f"[details]({base}/work/{m['id']}.html)"] if x)
        lines.append(f"| **{m['name']}** | {m['tagline']} | {links} |")
    lines += ["", "## AI agents, vision & quant tools", ""]
    for m in by_sec.get("ai", []):
        src = (m.get("links") or {}).get("source")
        lines.append(f"- **[{m['name']}]({src or base + '/work/' + m['id'] + '.html'})**: {m['tagline']}"
                     + (" *(source private)*" if not src else ""))
    lines += ["", "## How I work", "",
              "Requirements first, tests that trace back to them, and benchmarks reported as met *or missed*. "
              + s["ai_note"], "",
              *([f"*{s['open_to']}*", ""] if s.get("open_to") else []),
              f"<sub>Generated from the same manifests as [{base.replace('https://', '')}]({base}).</sub>", ""]
    return "\n".join(lines)


def build(out: Path, drafts: bool) -> None:
    cfg = load_config()
    all_m = load_manifests()
    errors, warnings = check(cfg, all_m)
    for w in warnings:
        print(f"  warning: {w}")
    if errors:
        for x in errors:
            print(f"  ERROR: {x}")
        sys.exit(1)
    manifests = [m for m in all_m if not m.get("hidden")]
    systems = load_systems(cfg)
    notes = load_notes(drafts)
    if out.exists():
        shutil.rmtree(out)
    (out / "work").mkdir(parents=True)
    (out / "notes").mkdir()
    shutil.copytree(ROOT / "static", out / "assets")
    # Self-contained project demos hosted here (for projects whose repo is private): pages/<id>/ -> /<id>/
    for page in sorted((ROOT / "pages").glob("*/")) if (ROOT / "pages").exists() else []:
        shutil.copytree(page, out / page.name)
    (out / ".nojekyll").write_text("")
    if cfg["site"].get("custom_domain"):
        (out / "CNAME").write_text(cfg["site"]["custom_domain"] + "\n")
    (out / "index.html").write_text(index_page(cfg, manifests, systems, notes))
    (out / "ai").mkdir()
    (out / "ai" / "index.html").write_text(ai_page(cfg))
    (out / "about.html").write_text(about_page(cfg, manifests))
    order = [m for sec in cfg["sections"] for m in sorted((x for x in manifests if x["section"] == sec["key"] and not x.get("external")),
                                                          key=lambda x: (0 if x.get("metrics_from") else 1, x.get("order", 99)))]
    for n, m in enumerate(order):
        (out / "work" / f"{m['id']}.html").write_text(
            work_page(cfg, m, systems, order[n - 1] if n else None, order[n + 1] if n + 1 < len(order) else None, manifests))
    (out / "notes" / "index.html").write_text(notes_index(cfg, notes))
    for nt in notes:
        (out / "notes" / f"{nt['slug']}.html").write_text(note_page(cfg, nt))
    (out / "feed.xml").write_text(feed(cfg, notes))
    (out / "404.html").write_text(not_found(cfg))
    (out / "hub-index.json").write_text(hub_index(cfg, manifests, systems))
    base = site_url(cfg)
    urls = [f"{base}/", f"{base}/ai/", f"{base}/about.html", f"{base}/notes/"] + [f"{base}/work/{m['id']}.html" for m in order] + \
           [f"{base}/notes/{nt['slug']}.html" for nt in notes if not nt.get("draft")]
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>\n")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    n_og = og_images(cfg, manifests, out)
    hidden = [m["id"] for m in all_m if m.get("hidden")]
    print(f"built {4 + len(order) + len(notes)} pages, {sum(1 for m in manifests if not m.get('metrics_from'))} project cards"
          f"{f', {n_og} social images' if n_og else ' (install Pillow for social images)'} into {out}"
          f"{f'; hidden: {", ".join(hidden)}' if hidden else ''}")


def new_manifest(mid: str, section: str) -> None:
    if section not in SECTION_KEYS:
        sys.exit(f"section must be one of {sorted(SECTION_KEYS)}")
    p = ROOT / "manifests" / f"{mid}.json"
    if p.exists():
        sys.exit(f"{p} already exists")
    p.write_text(json.dumps({"schema": 1, "id": mid, "name": mid, "full_name": "", "section": section, "order": 99, "kind": "",
                             "tagline": "", "summary": "", "status": "prototype", "status_note": "", "platforms": [], "stack": [],
                             "highlights": [], "links": {k: "" for k, _ in LINKS}, "repo": f"ravirs/{mid}",
                             "source_visibility": "public", "images": {}, "updated": date.today().isoformat(), "hidden": True},
                            indent=2) + "\n")
    print(f"wrote {p} (hidden until you fill it in and set \"hidden\": false)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="build", choices=["build", "check", "readme", "new", "import-systems"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--out", type=Path, default=ROOT / "dist")
    ap.add_argument("--drafts", action="store_true", help="render notes marked draft: true")
    ap.add_argument("--fetch", action="store_true", help="pull project.json / showcase.json from the public repos first")
    ap.add_argument("--systems-status", type=Path, metavar="PATH",
                    help="copy a fresh status export (mission-control/mc.py site-data) into data/systems-status.json first")
    a = ap.parse_args()
    if a.systems_status:
        snap = ROOT / load_config()["systems_status"]["snapshot"]
        shutil.copy(a.systems_status.expanduser(), snap)
        print(f"  copied systems status from {a.systems_status}")
    if a.fetch:
        fetch(load_config(), load_manifests())
    if a.command == "import-systems":
        if len(a.args) != 1:
            sys.exit("usage: build.py import-systems <folder of projects with project.json> | github")
        print(f"imported {import_systems(a.args[0])} systems manifests")
    elif a.command == "check":
        errs, warns = check(load_config(), load_manifests())
        for w in warns:
            print(f"warning: {w}")
        for x in errs:
            print(f"ERROR: {x}")
        print(f"{len(errs)} errors, {len(warns)} warnings")
        sys.exit(1 if errs else 0)
    elif a.command == "readme":
        c = load_config()
        ms = [m for m in load_manifests() if not m.get("hidden")]
        (ROOT / "profile-readme").mkdir(exist_ok=True)
        (ROOT / "profile-readme" / "README.md").write_text(profile_readme(c, ms, load_systems(c)))
        print("wrote profile-readme/README.md")
    elif a.command == "new":
        if len(a.args) != 2:
            sys.exit("usage: build.py new <id> <section>")
        new_manifest(*a.args)
    else:
        build(a.out, a.drafts)
