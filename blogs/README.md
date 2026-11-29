# blogs/

Blog posts for bicycleman15.github.io, written in markdown and rendered as standalone
[Distill](https://distill.pub)-style pages. No Jekyll, no build server on the site: each post
folder ships its own `index.html`, figures and `.bib`, and is served as plain static files.

Live posts: `https://bicycleman15.github.io/blogs/<post>/`

## Layout

```
blogs/
  README.md
  distill/
    build.py          md + front matter -> <post>/index.html
    serve.py          live preview: build, serve, watch, auto-reload
    post.css          styling (Roboto, wide text column, boxed TOC)   [served]
    template.v2.js    vendored Distill runtime (d-cite, d-bibliography, d-contents, ...)   [served]
    sidenotes.js      shows footnotes in the right margin on wide screens   [served]
  why-short-helps-long/
    _src/post.md      <- the thing you edit   [not published]
    references.bib    BibTeX, cited with <d-cite key="...">
    figures/          images referenced from post.md
    index.html        generated, committed, served
```

GitHub Pages runs Jekyll on the repo by default (even without a `_config.yml`) and Jekyll skips
anything starting with `_`. That is why the markdown source lives in `_src/` (kept out of the
published site) while the runtime assets the page links to live in `distill/` (must be served).
Everything else is copied through verbatim since none of the files have YAML front matter.

## Setup (once)

```
pip install pyyaml markdown
```

## Writing loop

From the repo root:

```
python3 blogs/distill/serve.py why-short-helps-long
```

Then open `http://localhost:8000/blogs/why-short-helps-long/`. Edit `blogs/why-short-helps-long/_src/post.md`
(or the `.bib`, figures, or `post.css`); on save the page rebuilds and the browser tab reloads.
Ctrl-C stops the server and leaves a clean `index.html` behind.

The preview must go through the http server: citations are loaded via XHR from `references.bib`,
which browsers block on `file://`.

## Publishing

```
python3 blogs/distill/build.py blogs/why-short-helps-long   # clean build (serve.py already does this on exit)
git add blogs && git commit -m "..." && git push
```

## Adding a new post

```
mkdir -p blogs/<name>/_src blogs/<name>/figures
cp blogs/why-short-helps-long/_src/post.md blogs/<name>/_src/post.md   # edit front matter + body
touch blogs/<name>/references.bib
python3 blogs/distill/serve.py <name>
```

## post.md format

Front matter:

```yaml
---
title: Post title
description: One or two sentences shown under the title.
date: 2026-11-09
authors:
  - name: Jatin Prakash
    url: https://bicycleman15.github.io   # optional
    affiliations:
      name: New York University
      url: https://nyu.edu                 # optional
bibliography: references.bib             # optional, default references.bib
home_url: ../../                         # optional, link above the title
home_label: Jatin Prakash                # optional
---
```

Body is markdown (python-markdown with `extra`, `toc`, `smarty`). Inline HTML passes through, so
the Distill tags work directly:

- Citation: `<d-cite key="swax"></d-cite>` or `<d-cite key="a,b,c"></d-cite>`
- Footnote: `<d-footnote>text</d-footnote>`. On wide screens it shows as a sidenote in the right
  margin, next to its marker. When the margin is too narrow (below roughly 1260px window width) it
  falls back to Distill's default: a hover box plus a footnote list at the end of the post.
- Figure (page width) with caption:

  ```html
  <figure class="l-page">
    <img src="figures/plot.png" alt="...">
  </figure>
  <div class="caption">Figure 1. ...</div>
  ```

  Use `class="l-body"` for a text-width figure; omit the class for the default (text column).
- Math: `$inline$` and `$$display$$` (KaTeX, via the Distill runtime).
- Table of contents is generated from `##` and `###` headings; TOC links use the same slugs
  python-markdown gives the headings.

## Gotchas

- Never put a literal `@` in a `.bib` file outside an entry (e.g. in a `%` comment). Distill's
  BibTeX parser treats every `@` as the start of an entry and silently drops the whole
  bibliography; every citation then renders as `?`.
- Corporate authors: write them as a single token so Distill does not split "First Last". Use a
  non-breaking space (U+00A0) between words, e.g. `author = {Team Olmo}` where the space is NBSP.
  Double braces (`{{Team Olmo}}`) leak into the rendered output.
- Use `&` not `\&` in titles; Distill prints the backslash.

## Local patches to template.v2.js

The runtime is the al-folio build of Distill v2 (`al-org-dev/distill-template@d907ccd`), copied from
the ICLR blogpost template. One local change: `author_string` strips a dangling comma for
single-token authors so "OpenAI, 2025" does not render as "OpenAI,, 2025". Re-apply if the file is
ever updated.
