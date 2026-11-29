#!/usr/bin/env python3
"""Build a standalone Distill-style blog page from a markdown source.

Usage:
    python3 blogs/distill/build.py blogs/<post_dir> [--dev]

Reads  <post_dir>/_src/post.md   (YAML front matter + markdown body)
Writes <post_dir>/index.html

Front matter keys:
    title, description, date (YYYY-MM-DD), authors (list of {name, url?, affiliations: {name, url?}}),
    bibliography (filename relative to <post_dir>, default references.bib),
    home_url / home_label (optional, link shown above the title),
    collapsed (optional, list of ## section titles to show folded: the section and each ###
    subsection in it become <details> that start closed)

Dependencies: pyyaml, markdown  (pip install pyyaml markdown)
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

try:
    import markdown
    import yaml
except ImportError as e:  # pragma: no cover
    sys.exit(f"missing dependency: {e.name}. Run: pip install pyyaml markdown")

HERE = Path(__file__).resolve().parent

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title_esc}</title>
  <meta name="description" content="{description_esc}">
  <meta name="author" content="{authors_meta}">
  <meta property="og:title" content="{title_esc}">
  <meta property="og:description" content="{description_esc}">
  <meta property="og:type" content="article">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🌐</text></svg>">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Roboto:ital,wght@0,300;0,400;0,500;0,700;1,400&family=Roboto+Slab:wght@400;500&display=swap">
  <link rel="stylesheet" href="{rel}/distill/post.css">
  <script src="{rel}/distill/template.v2.js"></script>
  <script src="{rel}/distill/sidenotes.js" defer></script>
  <script src="{rel}/distill/fold.js" defer></script>
  <script src="{rel}/distill/cite.js" defer></script>
</head>
<body>
  <nav class="site-nav"><a href="{home_url}">{home_label}</a></nav>

  <d-front-matter>
    <script type="text/json">{front_matter_json}</script>
  </d-front-matter>

  <d-title>
    <h1>{title}</h1>
    <p>{description}</p>
  </d-title>

  <d-byline></d-byline>

  <d-article>
{toc}
{body}
  </d-article>

  <d-appendix>
    <d-footnote-list></d-footnote-list>
    <d-citation-list></d-citation-list>
  </d-appendix>

  <d-bibliography src="{bibliography}"></d-bibliography>
{dev_reload}
</body>
</html>
"""

DEV_RELOAD = """
  <script>
  (function () {
    var last = null;
    function poll() {
      fetch('.build-stamp?_=' + Date.now(), {cache: 'no-store'})
        .then(function (r) { return r.ok ? r.text() : null; })
        .then(function (t) {
          if (t !== null) { if (last !== null && t !== last) location.reload(); last = t; }
        })
        .catch(function () {})
        .finally(function () { setTimeout(poll, 700); });
    }
    poll();
  })();
  </script>"""


def split_front_matter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        sys.exit("post.md must start with a YAML front matter block (--- ... ---)")
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def fmt_date(d):
    if isinstance(d, dt.datetime):
        d = d.date()
    if isinstance(d, str):
        d = dt.date.fromisoformat(d.strip())
    return d.strftime("%B %d, %Y")


def authors_json(authors):
    out = []
    for a in authors or []:
        if isinstance(a, str):
            a = {"name": a}
        aff = a.get("affiliations") or {}
        if isinstance(aff, dict):
            aff = [aff]
        out.append({
            "author": a.get("name", ""),
            "authorURL": a.get("url", "") or "",
            "affiliations": [{"name": x.get("name", ""), "url": x.get("url", "") or ""} for x in aff],
        })
    return out


def build_toc(md_body):
    """Nested TOC from ## / ### headings, same markup al-folio's distill layout emits."""
    slug_counts = {}

    def slugify(s):
        s = re.sub(r"<[^>]+>", "", s)
        s = re.sub(r"[^\w\s-]", "", s.lower()).strip()
        s = re.sub(r"[\s_]+", "-", s)
        n = slug_counts.get(s, 0)
        slug_counts[s] = n + 1
        return s if n == 0 else f"{s}_{n}"

    items = []
    for line in md_body.splitlines():
        m = re.match(r"^(##|###)\s+(.*?)\s*#*\s*$", line)
        if not m:
            continue
        level, text = len(m.group(1)), m.group(2)
        entry = {"text": text, "slug": slugify(text), "children": []}
        if level == 2:
            items.append(entry)
        elif items:
            items[-1]["children"].append(entry)
    if not items:
        return ""
    parts = ['    <d-contents>', '      <nav class="l-text figcaption">', '        <h3>Contents</h3>']
    for it in items:
        parts.append(f'        <div><a href="#{it["slug"]}">{it["text"]}</a></div>')
        if it["children"]:
            parts.append("        <ul>")
            for c in it["children"]:
                parts.append(f'          <li><a href="#{c["slug"]}">{c["text"]}</a></li>')
            parts.append("        </ul>")
    parts += ["      </nav>", "    </d-contents>"]
    return "\n".join(parts)


def render_markdown(md_body):
    md = markdown.Markdown(
        extensions=["extra", "toc", "sane_lists", "smarty"],
        extension_configs={"toc": {"toc_depth": "2-3"}},
    )
    return md.convert(md_body)


def fold_sections(body, titles):
    """Wraps each ## section named in titles, and each ### subsection in it, in a closed <details>."""
    wanted = {str(t).strip() for t in titles or []}
    if not wanted:
        return body

    def fold(part, tag):
        m = re.match(rf"<{tag}[^>]*>.*?</{tag}>", part, re.S)
        return f'<details class="fold">\n<summary>{m.group(0)}</summary>\n{part[m.end():].lstrip()}</details>\n'

    out = []
    for part in re.split(r"(?=<h2[\s>])", body):
        m = re.match(r"<h2[^>]*>(.*?)</h2>", part, re.S)
        if not m or re.sub(r"<[^>]+>", "", m.group(1)).strip() not in wanted:
            out.append(part)
            continue
        # scripts at the very end of the post stay outside the fold
        lines = part.rstrip("\n").split("\n")
        tail = []
        while lines and (not lines[-1].strip() or re.fullmatch(r"\s*<script\b.*</script>\s*", lines[-1])):
            tail.insert(0, lines.pop())
        section = "\n".join(lines) + "\n"
        subs = re.split(r"(?=<h3[\s>])", section[m.end():])
        inner = subs[0] + "".join(fold(s, "h3") for s in subs[1:])
        out.append(fold(m.group(0) + inner, "h2") + "\n".join(tail) + ("\n" if tail else ""))
    return "".join(out)


def build(post_dir, dev=False):
    post_dir = Path(post_dir).resolve()
    src = post_dir / "_src" / "post.md"
    if not src.exists():
        sys.exit(f"not found: {src}")
    fm, body_md = split_front_matter(src.read_text(encoding="utf-8"))

    title = fm.get("title", "Untitled")
    description = fm.get("description", "") or ""
    authors = fm.get("authors", [])
    bibliography = fm.get("bibliography", "references.bib")
    home_url = fm.get("home_url", "../../")
    home_label = fm.get("home_label", "Jatin Prakash")

    front = {
        "title": title,
        "description": description,
        "published": fmt_date(fm.get("date", dt.date.today())),
        "authors": authors_json(authors),
        # "$$" must come before "$": the auto-renderer splits on delimiters in order,
        # and "$" first would break every "$$...$$" block into empty inline math.
        "katex": {"delimiters": [
            {"left": "$$", "right": "$$", "display": True},
            {"left": "$", "right": "$", "display": False},
        ]},
    }

    # Relative path from the post dir to the blogs/ folder (where distill/ lives).
    blogs_dir = HERE.parent
    rel = Path(*([".."] * len(post_dir.relative_to(blogs_dir).parts))).as_posix()

    page = PAGE.format(
        title=title,
        title_esc=html.escape(title, quote=True),
        description=description,
        description_esc=html.escape(re.sub(r"<[^>]+>", "", description), quote=True),
        authors_meta=html.escape(", ".join(a["author"] for a in front["authors"]), quote=True),
        front_matter_json=json.dumps(front, indent=2),
        toc=build_toc(body_md),
        body=fold_sections(render_markdown(body_md), fm.get("collapsed")),
        bibliography=bibliography,
        rel=rel,
        home_url=home_url,
        home_label=html.escape(home_label),
        dev_reload=DEV_RELOAD if dev else "",
    )
    out = post_dir / "index.html"
    out.write_text(page, encoding="utf-8")
    if dev:
        (post_dir / ".build-stamp").write_text(str(dt.datetime.now().timestamp()))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post_dir", help="e.g. blogs/why-short-helps-long")
    ap.add_argument("--dev", action="store_true", help="inject auto-reload script + write .build-stamp (used by serve.py)")
    args = ap.parse_args()
    out = build(args.post_dir, dev=args.dev)
    print(f"built {out}")


if __name__ == "__main__":
    main()
