#!/usr/bin/env python3
"""Build https://docs.pearos.xyz/ with Swift-DocC from the Markdown files of this repository, where they are.

    python3 .site/build.py            # -> _build/site (what GitHub Pages serves)
    python3 .site/build.py --serve    # build, then http://127.0.0.1:8000/

Needs Python 3 and either Docker or a `docc` binary (DOCC=/path/to/docc). Nothing in the repository is moved or
edited. The script
  1. writes a DocC catalog (_build/pearOS.docc) from copies of the documents: links become DocC links, private
     details are removed (PRIVATE_FILES, REDACTIONS), and every technology of areas.py becomes a collection page;
  2. runs `docc convert` (swift-docc and swift-docc-render, Apache-2.0, from the Swift toolchain);
  3. adds what swift-docc-render does not have: the developer home page at / (with the videos of our YouTube
     channel), the technologies overview at /documentation/, full text search, our logo and fonts, and redirects from the addresses of the previous (MkDocs) site;
  4. fails if something private is still in the result.
"""
import datetime
import fnmatch
import html
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import urllib.request

import areas

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "_build")
CATALOG = os.path.join(OUT, "pearOS.docc")
SITE = os.path.join(OUT, "site")
SWIFT_IMAGE = "swift:6.2-noble"
REPO = "https://github.com/pearOS-bsd/docs"
ORG = "https://github.com/pearOS-bsd"
CHANNEL = "https://www.youtube.com/pearos"
ORIGIN = "https://docs.pearos.xyz"
BASE = "/documentation/pearos"
SKIP_DIRS = {"_build", "upstream", "node_modules", "site"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg"}

# Never published (business and legal planning).
PRIVATE_FILES = {"development/PEAR-CLOUD.md"}
# Lab accounts and paths of the developers' machines, removed from the published copies (the password of the
# test machines is public on purpose).
REDACTIONS = [
    (r"password login of alex / pear", "password login of the desktop user, password pear"),
    (r"/(Users|users)/alex\b", r"/\1/user"),
    (r"\bsu alex\b", "su user"),
    (r"\b(authtest\.c|LAUNCHD out WORKDIR) alex\b", r"\1 user"),
    (r"(run\.sh LAUNCHD out WORKDIR) alex", r"\1 user"),
    (r"login group of alex", "login group of the desktop user"),
    (r"\balex \(Me\)", "user (Me)"),
    (r"(?<![\w/])alex(?![\w])", "user"),
    (r"~/\.local/share/reims-ctl/\S*?/disk\.qcow2", "<mac-vm-disk>"),
]
# The build fails if any of these is in the published files.
FORBIDDEN = [
    r"alxb421", r"/home/alx", r"BEGIN [A-Z ]*PRIVATE KEY", r"alex / pear", r"/Users/alex\b", r"[\w.+-]+@(gmail|outlook|yahoo|proton|pear-software|pearos)\.[a-z]+", r"pear-software\.com",
    r"gh[pousr]_[A-Za-z0-9]{30,}", r"\bsk-[A-Za-z0-9_-]{30,}",
]


def git(*args):
    try:
        return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def plain(s):
    """Markdown inline markup -> text."""
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<(?:doc:)?[^>\s]+>", "", s)
    s = re.sub(r"[`*]|(?<!\w)_|_(?!\w)|\\(?=[<@])", "", s)
    return " ".join(s.split())


def shorten(s, limit):
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + "…"


def pretty(stem):
    return stem.replace("-", " ").replace("_", " ").capitalize() if stem.isupper() or stem.islower() else stem


def docc_anchor(heading):
    """The fragment swift-docc gives a heading."""
    s = re.sub(r"[`'\"*]", "", plain(heading) if "`" not in heading else heading.replace("`", ""))
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"[\s-]+", "-", s.strip())


def mkdocs_anchor(heading):
    """The fragment the previous site gave the same heading."""
    s = re.sub(r"[^\w\s-]", "", plain(heading)).strip().lower()
    return re.sub(r"[-\s]+", "-", s)


def load():
    docs, images = {}, {}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(filenames):
            rel = os.path.relpath(os.path.join(dirpath, fn), ROOT).replace(os.sep, "/")
            stem, ext = os.path.splitext(fn)
            if ext.lower() in IMAGE_EXT:
                images[rel] = None
            elif ext == ".md" and rel != "README.md" and rel not in PRIVATE_FILES:
                text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
                for pattern, new in REDACTIONS:
                    text = re.sub(pattern, new, text)
                docs[rel] = {"rel": rel, "text": text}
    used = set()
    for rel, d in docs.items():
        stem = os.path.splitext(posixpath.basename(rel))[0]
        if rel.startswith("development/apps/"):
            name = "app-" + stem
        elif stem == "README":
            name = posixpath.dirname(rel).replace("/", "-")
        else:
            name = stem
        name = re.sub(r"[^A-Za-z0-9-]", "-", name)
        while name.lower() in used:
            name += "-note"
        used.add(name.lower())
        d["name"] = name
        d["updated"] = git("log", "-1", "--format=%cs", "--", rel)
        m = re.search(r"^#\s+(.+?)\s*#*\s*$", d["text"], re.M)
        d["title"] = plain(m.group(1)) if m else pretty(stem)
        d["raw_title"] = m.group(1) if m else d["title"]
    for rel in images:
        name = re.sub(r"[^A-Za-z0-9-]", "-", os.path.splitext(posixpath.basename(rel))[0])
        while name.lower() in used:
            name += "-image"
        used.add(name.lower())
        images[rel] = name + os.path.splitext(rel)[1].lower()
    return docs, images


def organise(docs):
    """-> [(category, [technology])], technology = {key,title,blurb,docs}."""
    left = dict(docs)
    for name in areas.GET_STARTED:
        left.pop(name + ".md", None)
    result = []
    for category, technologies in areas.CATEGORIES:
        out = []
        for key, title, blurb, patterns in technologies:
            found = []
            for pattern in patterns:
                for rel in sorted(left):
                    if fnmatch.fnmatchcase(rel[:-3], pattern):
                        found.append(left.pop(rel))
            if found:
                out.append({"key": key, "title": title, "blurb": blurb, "docs": found})
        if out:
            result.append((category, out))
    if left:
        result.append(("More notes", [{"key": "more", "title": "More notes", "blurb": "Documents not yet sorted.",
                                       "docs": [left[r] for r in sorted(left)]}]))
    for _, technologies in result:
        for t in technologies:
            # a technology with one document is that document
            t["name"] = t["docs"][0]["name"] if len(t["docs"]) == 1 else "topic-" + t["key"]
    return result


def url_of(name):
    return f"{BASE}/{name.lower()}"


def convert_links(line, doc, docs, images, anchors):
    here = posixpath.dirname(doc["rel"])

    def image(m):
        target = posixpath.normpath(posixpath.join(here, m.group(2)))
        if target in images:
            return f"![{m.group(1)}]({os.path.splitext(images[target])[0]})"
        return m.group(0)

    def link(m):
        text, target = m.group(1), m.group(2)
        if re.match(r"^[a-z]+:", target):
            return m.group(0)
        path, _, fragment = target.partition("#")
        anchor = anchors.get(fragment.lower(), fragment)
        if not path:
            return f"[{text}](#{anchor})"
        full = posixpath.normpath(posixpath.join(here, path))
        if full in PRIVATE_FILES:
            return text
        if full + "/README.md" in docs:
            full += "/README.md"
        if full in docs:
            return f"[{text}](doc:{docs[full]['name']}{'#' + docc_anchor(fragment) if fragment else ''})"
        if full in (".", "README.md"):
            return f"[{text}](doc:pearOS)"
        if os.path.isdir(os.path.join(ROOT, full)):
            return f"[{text}]({REPO}/tree/main/{full})"
        if os.path.exists(os.path.join(ROOT, full)):
            return f"[{text}]({REPO}/blob/main/{full})"
        return text

    # leave code spans alone
    parts = re.split(r"(`+[^`]*`+)", line)
    masked = "".join(f"\x00{i}\x00" if i % 2 else p for i, p in enumerate(parts))
    masked = re.sub(r"<(?![a-z]+://|!--)", r"\\<", masked)
    masked = re.sub(r"^(\s*)@(?=\w)", r"\1\\@", masked)
    masked = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", image, masked)
    masked = re.sub(r"(?<!!)\[((?:\x00\d+\x00|[^\[\]]|\[[^\]]*\])+)\]\(([^)\s]+)\)", link, masked)
    return re.sub(r"\x00(\d+)\x00", lambda m: parts[int(m.group(1))], masked)


def article(doc, heading, docs, images):
    lines = doc["text"].split("\n")
    if lines and lines[0] == "---":
        lines = lines[lines.index("---", 1) + 1:]
    fenced, headings = None, []
    for line in lines:
        m = re.match(r"^\s*(```|~~~)", line)
        if m:
            fenced = None if fenced == m.group(1) else (fenced or m.group(1))
        elif not fenced:
            h = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
            if h:
                headings.append(h.group(2))
    anchors = {mkdocs_anchor(h): docc_anchor(h) for h in headings}
    doc["anchors"] = {k: v for k, v in anchors.items() if k != v}

    body, fenced, titled, search = [], None, False, []
    for line in lines:
        m = re.match(r"^\s*(```|~~~)", line)
        if m:
            fenced = None if fenced == m.group(1) else (fenced or m.group(1))
        elif not fenced:
            h = re.match(r"^(#{1,6})(\s+.*)$", line)
            if h and len(h.group(1)) == 1:
                if not titled and plain(h.group(2).strip()) == doc["title"]:
                    titled = True
                    continue
                line = "#" + line
            line = convert_links(line, doc, docs, images, anchors)
        search.append(line)
        body.append(line)
    text = "\n".join(body).strip()
    meta = f"@Metadata {{\n    @TitleHeading(\"{heading}\")\n}}"
    # DocC takes a first paragraph as the abstract; anything else simply has none
    first, _, rest = text.partition("\n\n")
    abstract = first if first and not re.match(r"^\s*([#|>\-*+!`~]|\d+\.|@)", first) else ""
    if re.search(r"\]\(|<|!\[", abstract):
        abstract = ""  # DocC allows no link or image in an abstract
    if abstract:
        text = rest
    if text and not text.startswith("## "):
        text = "## Overview\n\n" + text
    foot = f"[Source on GitHub]({REPO}/blob/main/{doc['rel']})"
    if doc["updated"]:
        day = datetime.date.fromisoformat(doc["updated"])
        foot = f"Last updated {day.strftime('%B')} {day.day}, {day.year}. {foot}"
    doc["search"] = plain(re.sub(r"[#|>]+", " ", " ".join(search)))
    doc["blurb"] = shorten(plain(abstract), 160)
    if fenced:
        text += "\n" + fenced
    return f"# {doc['title']}\n\n{abstract}\n\n{meta}\n\n{text}\n\n---\n\n{foot}\n"


def catalog(docs, images, organised):
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(CATALOG, "images"))

    def write(name, text):
        with open(os.path.join(CATALOG, name + ".md"), "w", encoding="utf-8") as f:
            f.write(text)

    headings = {name + ".md": "Get Started" for name in areas.GET_STARTED}
    for _, technologies in organised:
        for t in technologies:
            for d in t["docs"]:
                headings[d["rel"]] = t["title"]
    for rel, d in docs.items():
        write(d["name"], article(d, headings.get(rel, "Article"), docs, images))
    for rel, name in images.items():
        shutil.copy2(os.path.join(ROOT, rel), os.path.join(CATALOG, "images", name))
    root = ["# pearOS BSD", "",
            "A Mac-style desktop on FreeBSD that runs real Mac apps: the notes of the people who build it.", "",
            "@Metadata {", "    @TechnologyRoot", "    @TitleHeading(\"Documentation\")", "}", "", "## Topics", "",
            "### Get Started", ""]
    root += [f"- <doc:{docs[n + '.md']['name']}>" for n in areas.GET_STARTED if n + ".md" in docs]
    for category, technologies in organised:
        root += ["", f"### {category}", ""] + [f"- <doc:{t['name']}>" for t in technologies]
        for t in technologies:
            if len(t["docs"]) == 1:
                continue
            page = [f"# {t['title']}", "", t["blurb"], "", "@Metadata {", f"    @TitleHeading(\"{category}\")", "}", "",
                    "## Topics", ""]
            apps = [d for d in t["docs"] if d["rel"].startswith("development/apps/")]
            others = [d for d in t["docs"] if d not in apps]
            for label, group in (("Documents", others), ("Each application", apps)):
                if group:
                    page += [f"### {label}", ""] + [f"- <doc:{d['name']}>" for d in group] + [""]
            write(t["name"], "\n".join(page) + "\n")
    write("pearOS", "\n".join(root) + "\n")
    with open(os.path.join(CATALOG, "header.html"), "w", encoding="utf-8") as f:
        f.write(topnav())
    font = "'Bucharest UI', sans-serif"
    with open(os.path.join(CATALOG, "theme-settings.json"), "w", encoding="utf-8") as f:
        json.dump({"theme": {"typography": {"html-font": font}}}, f)


NAV = [("Get Started", BASE + "/what-is-pearos"), ("Technologies", "/documentation/#technologies"),
       ("Documentation", "/documentation/"), ("Videos", "/#videos"), ("Community", ORG),
       ("Downloads", "https://pearos.xyz/bsd/"), ("Support", REPO + "/issues")]


def topnav():
    """The slim bar at the top of every page. swift-docc-render shows it in a shadow tree, hence the style inside."""
    with open(os.path.join(HERE, "header.css"), encoding="utf-8") as f:
        style = f.read()
    links = "".join(f'<a href="{u}">{t}</a>' for t, u in NAV)
    lens = ('<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6">'
            '<circle cx="6.5" cy="6.5" r="4.8"/><path d="M10.2 10.2 15 15"/></svg>')
    return (f'<style>{style}</style><nav class="pear-top" aria-label="pearOS Developer"><div class="in">'
            f'<a class="logo" href="/"><i></i>Developer</a>{links}'
            f'<button type="button" data-pear-search aria-label="Search the documentation">{lens}</button></div></nav>')


def docc():
    args = ["convert", "pearOS.docc", "--output-path", "site", "--transform-for-static-hosting",
            "--fallback-display-name", "pearOS", "--fallback-bundle-identifier", "xyz.pearos.docs",
            "--experimental-enable-custom-templates"]
    binary = os.environ.get("DOCC")
    if binary:
        command = [binary, *args]
    else:
        # docc fails in the image as an ordinary user, so it runs as root and hands the result back
        script = 'docc "$@"; s=$?; chown -R %d:%d /work; exit $s' % (os.getuid(), os.getgid())
        command = ["docker", "run", "--rm", "-v", f"{OUT}:/work", "-w", "/work", SWIFT_IMAGE, "sh", "-c", script, "docc", *args]
    subprocess.run(command, cwd=OUT, check=True)


HEAD = ('<link rel="icon" type="image/svg+xml" href="/pearos/favicon.svg">'
        '<link rel="stylesheet" href="/pearos/site.css"><script defer src="/pearos/site.js"></script>')


def write_file(path, text):
    full = os.path.join(SITE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def page(title, body, extra="", kind=""):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title>{extra}{HEAD}</head><body class="pear-page {kind}">{body}</body></html>\n')


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "docs-build"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read(2_000_000)


def videos():
    """Only the videos listed in .site/videos.json.  The list is kept by hand: add a video here when it is public."""
    with open(os.path.join(HERE, "videos.json"), encoding="utf-8") as f:
        found = sorted(json.load(f), key=lambda v: v["date"], reverse=True)
    found = [v for v in found if re.fullmatch(r"[A-Za-z0-9_-]{11}", v["id"])]
    for v in found:
        # thumbnails are served by us: opening the page sends nothing to YouTube
        v["image"] = ""
        try:
            picture = fetch(f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg")
            os.makedirs(os.path.join(SITE, "pearos", "videos"), exist_ok=True)
            with open(os.path.join(SITE, "pearos", "videos", v["id"] + ".jpg"), "wb") as f:
                f.write(picture)
            v["image"] = f"/pearos/videos/{v['id']}.jpg"
        except OSError as error:
            print(f"warning: no thumbnail for {v['id']} ({error})")
    return found


def footer():
    return (f'<footer><span>Copyright &copy; pearOS contributors. Documentation licensed under BSD-2-Clause.</span>'
            f'<a href="{REPO}">GitHub</a><span class="scheme" role="group" aria-label="Appearance">'
            '<button data-scheme="light">Light</button><button data-scheme="dark">Dark</button>'
            '<button data-scheme="auto">Auto</button></span></footer>')


def home(docs, organised, clips):
    esc = html.escape

    def card(href, eyebrow, title, text):
        return (f'<a class="card" href="{href}"><span class="eyebrow">{esc(eyebrow)}</span>'
                f'<strong>{esc(title)}</strong><span>{esc(text)}</span></a>')

    starts = "".join(card(url_of(d["name"]), "Get started", d["title"], areas.GET_STARTED[n])
                     for n, d in ((n, docs[n + ".md"]) for n in areas.GET_STARTED if n + ".md" in docs))
    fields = "".join(card(f"/documentation/#{slug(category)}", f"{len(technologies)} technologies", category,
                          ", ".join(t["title"] for t in technologies)) for category, technologies in organised)
    recent = sorted((d for d in docs.values() if d["updated"]), key=lambda d: (d["updated"], d["name"]), reverse=True)[:6]
    latest = "".join(f'<li><a href="{url_of(d["name"])}">{esc(d["title"])}</a><time>{d["updated"]}</time></li>' for d in recent)
    films = "".join(
        f'<a class="video" href="https://www.youtube.com/watch?v={v["id"]}">'
        + (f'<img src="{v["image"]}" alt="" loading="lazy">' if v["image"] else '<span class="blank"></span>')
        + f'<strong>{esc(v["title"])}</strong><time>{esc(v["date"])}</time></a>' for v in clips)
    return page("pearOS Developer", f'''{topnav()}
<main>
<div class="hero home"><img src="/pearos/pear-tile.webp" alt="The pearOS icon" width="180" height="180">
<h1>Make pearOS with us</h1>
<p>pearOS BSD is an open-source desktop on FreeBSD that runs real Mac apps. Here is how it works, how to build it and where to help.</p>
<p class="actions"><a class="button" href="/documentation/">Read the documentation</a><a href="{ORG}">Browse the source</a></p></div>
<div class="cards">{starts}</div>
<h2 class="heading">Technologies</h2><div class="cards">{fields}</div>
<h2 class="heading">Recently updated</h2><ul class="latest">{latest}</ul>
<h2 class="heading" id="videos">Videos</h2>
<div class="videos">{films or "<p>No videos yet.</p>"}</div>
<p><a href="{CHANNEL}">All videos on our YouTube channel</a></p>
</main>
{footer()}''', '<meta name="description" content="pearOS BSD for developers: documentation, source code and videos.">')


# our own icon for a technology: three stacked sheets
STACK = ('<svg viewBox="0 0 18 16" width="18" height="16" fill="currentColor" aria-hidden="true"><path d="M9 0 18 4 9 8 0 4Z"/>'
         '<path d="m2.4 6.7 6.6 3 6.6-3L18 7.8 9 11.8 0 7.8Z"/><path d="m2.4 10.5 6.6 3 6.6-3 2.4 1.1L9 15.6l-9-4Z"/></svg>')
FEATURES = [("run-a-mac-app", "apps", "Run real Mac apps on FreeBSD",
             "Open an application bundle made for the Mac and see what happens, step by step."),
            ("architecture", "layers", "See how the pieces fit",
             "From the kernel to the Dock: every layer of the system and the repository that owns it."),
            ("build-the-image", "disc", "Build the image yourself",
             "Go from the sources to an ISO that boots, on your own FreeBSD machine.")]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def overview(docs, organised):
    """/documentation/, laid out like developer.apple.com/documentation: all technologies in a sidebar, a large
    title over our own drawing, a few feature cards, then the technologies by category."""
    esc = html.escape
    names = sorted((t for _, technologies in organised for t in technologies), key=lambda t: t["title"].lower())
    side = "".join(f'<li><a href="{url_of(t["name"])}">{STACK}{esc(t["title"])}</a></li>' for t in names)
    features = "".join(
        f'<a class="feature" href="{url_of(docs[n + ".md"]["name"])}"><span class="words"><strong>{esc(title)}</strong>'
        f'<span>{esc(text)}</span><em>Read the article &rsaquo;</em></span><img src="/pearos/art/{art}.svg" alt=""></a>'
        for n, art, title, text in FEATURES if n + ".md" in docs)
    sections = []
    for category, technologies in organised:
        items = "".join(f'<div class="tech"><a class="tech-title" href="{url_of(t["name"])}">{esc(t["title"])}</a>'
                        f'<p>{esc(t["blurb"])}</p></div>' for t in technologies)
        sections.append(f'<section id="{slug(category)}"><h3>{esc(category)}</h3><div class="techs">{items}</div></section>')
    toggle = ('<svg viewBox="0 0 18 18" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.5">'
              '<rect x="1" y="2" width="16" height="14" rx="1.5"/><path d="M7 2v14M3 6h2M3 9h2"/></svg>')
    return page("Documentation | pearOS BSD", f'''{topnav()}
<div class="subbar"><button type="button" id="toggle" aria-label="Show or hide the sidebar">{toggle}</button><span>Documentation</span></div>
<div class="layout">
<aside class="side"><ul>{side}</ul><p id="none" hidden>No technology matches.</p>
<div class="sidefilter"><input id="filter" type="search" placeholder="Filter" aria-label="Filter technologies"><kbd>/</kbd></div></aside>
<div class="content">
<div class="splash"><img src="/pearos/art/splash.svg" alt=""><h1>pearOS Developer Documentation</h1>
<p>Browse the articles, measurements and plans behind pearOS BSD.</p></div>
<main><h2 class="discover">Discover pearOS BSD</h2>{features}
<h2 class="discover" id="technologies">Technologies</h2>{"".join(sections)}</main>
{footer()}</div></div>''', '<meta name="description" content="Documentation of pearOS BSD.">', "docs")


def redirect(old, new, anchors=None):
    """A page at an address of the previous site that sends the reader to the new one."""
    write_file(old, f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Moved</title>'
                    f'<link rel="canonical" href="{ORIGIN}{new}">'
                    f'<script>var a={json.dumps(anchors or {})},h=decodeURIComponent(location.hash.slice(1));'
                    f'location.replace("{new}"+(h?"#"+(a[h]||h):""))</script>'
                    f'<meta http-equiv="refresh" content="0;url={new}"></head>'
                    f'<body><a href="{new}">This page has moved.</a></body></html>\n')


def decorate(docs, images, organised):
    assets = os.path.join(HERE, "assets")
    shutil.copytree(assets, os.path.join(SITE, "pearos"), ignore=shutil.ignore_patterns("README.md"))
    shutil.copy2(os.path.join(assets, "favicon.svg"), os.path.join(SITE, "favicon.svg"))
    for leftover in ("favicon.ico", "developer-og.jpg", "developer-og-twitter.jpg"):
        path = os.path.join(SITE, leftover)
        if os.path.exists(path):
            os.remove(path)
    for dirpath, _, filenames in os.walk(SITE):
        for fn in filenames:
            if fn == "index.html" or fn == "index-template.html":
                path = os.path.join(dirpath, fn)
                text = open(path, encoding="utf-8").read()
                text = re.sub(r'<link rel="(icon|mask-icon)"[^>]*>', "", text).replace("</head>", HEAD + "</head>")
                open(path, "w", encoding="utf-8").write(text)

    write_file("index.html", home(docs, organised, videos()))
    write_file("documentation/index.html", overview(docs, organised))
    write_file("404.html", page("Page not found | pearOS BSD", topnav()
                                + '<main><div class="hero"><h1>Page not found</h1>'
                                  '<p><a href="/documentation/">See all the documentation.</a></p></div></main>'))
    index = [{"t": d["title"], "u": url_of(d["name"]), "a": t["title"], "x": d["search"]}
             for _, technologies in organised for t in technologies for d in t["docs"]]
    index += [{"t": docs[n + ".md"]["title"], "u": url_of(docs[n + ".md"]["name"]), "a": "Get Started", "x": docs[n + ".md"]["search"]}
              for n in areas.GET_STARTED if n + ".md" in docs]
    write_file("pearos/search.json", json.dumps(index, ensure_ascii=False, separators=(",", ":")))

    # addresses of the previous site: /name/, /development/NAME/, folder pages and images
    for rel, d in docs.items():
        folder = posixpath.dirname(rel) if rel.endswith("README.md") else rel[:-3]
        redirect(folder + "/index.html", url_of(d["name"]), d["anchors"])
    for folder, name in (("development", "pearos"), ("development/apps", "topic-apps"), ("tools", "topic-libsystem")):
        redirect(folder + "/index.html", "/documentation/" if name == "pearos" else url_of(name))
    for rel in images:
        os.makedirs(os.path.join(SITE, posixpath.dirname(rel)), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), os.path.join(SITE, rel))
    urls = ["/", "/documentation/"] + sorted(url_of(d["name"]) for d in docs.values())
    write_file("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{ORIGIN}{u}</loc></url>" for u in urls) + "</urlset>\n")
    write_file("CNAME", "docs.pearos.xyz\n")
    write_file(".nojekyll", "")


def check(docs):
    bad = []
    for dirpath, _, filenames in os.walk(SITE):
        for fn in filenames:
            if fn.endswith((".json", ".html", ".xml")):
                path = os.path.join(dirpath, fn)
                text = open(path, encoding="utf-8", errors="replace").read()
                bad += [f"{os.path.relpath(path, SITE)}: {p}" for p in FORBIDDEN if re.search(p, text)]
    missing = [d["rel"] for d in docs.values()
               if not os.path.exists(os.path.join(SITE, "documentation", "pearos", d["name"].lower(), "index.html"))]
    if bad or missing:
        sys.exit("private data in the site:\n  " + "\n  ".join(bad) + "\nmissing pages: " + ", ".join(missing))


def main():
    docs, images = load()
    organised = organise(docs)
    catalog(docs, images, organised)
    docc()
    decorate(docs, images, organised)
    check(docs)
    print(f"built {len(docs)} documents into {SITE}; not published: {', '.join(sorted(PRIVATE_FILES))}")
    if "--serve" in sys.argv:
        subprocess.run([sys.executable, "-m", "http.server", "-d", SITE, "-b", "127.0.0.1", "8000"])


if __name__ == "__main__":
    main()
