#!/usr/bin/env python3
"""Live preview for a blog post: build, serve, watch, auto-reload.

Usage (from the website repo root):
    python3 blogs/distill/serve.py why-short-helps-long [--port 8000]

- Builds blogs/<post>/index.html in dev mode (adds an auto-reload snippet).
- Serves the repo root at http://localhost:<port>/ so URLs match GitHub Pages.
- Watches _src/post.md, references.bib, figures/, and distill/{post.css,build.py};
  rebuilds on change, and the open browser tab reloads itself.

Stop with Ctrl-C. Before committing, run build.py once without --dev so the
published index.html has no reload snippet (serve.py does this on exit).
"""
import argparse
import functools
import http.server
import os
import signal
import socketserver
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402

BLOGS_DIR = HERE.parent
SITE_ROOT = BLOGS_DIR.parent


def watched_files(post_dir):
    files = [post_dir / "_src" / "post.md", HERE / "post.css", HERE / "sidenotes.js", HERE / "build.py"]
    for p in post_dir.glob("*.bib"):
        files.append(p)
    fig = post_dir / "figures"
    if fig.exists():
        files += [p for p in fig.rglob("*") if p.is_file()]
    return files


def snapshot(post_dir):
    return {str(p): p.stat().st_mtime for p in watched_files(post_dir) if p.exists()}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        # args[0] is the request line for normal requests, but an HTTPStatus for errors.
        if args and ".build-stamp" in str(args[0]):
            return
        super().log_message(fmt, *args)


def serve(port):
    handler = functools.partial(QuietHandler, directory=str(SITE_ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post", help="post folder name under blogs/, e.g. why-short-helps-long")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--interval", type=float, default=0.5, help="poll interval in seconds")
    args = ap.parse_args()

    post_dir = (BLOGS_DIR / args.post).resolve()
    if not (post_dir / "_src" / "post.md").exists():
        sys.exit(f"no post found at {post_dir}/_src/post.md")

    def rebuild():
        try:
            build.build(post_dir, dev=True)
            print(time.strftime("%H:%M:%S"), "rebuilt")
        except SystemExit as e:
            print("build error:", e)
        except Exception as e:  # keep watching even if the markdown is mid-edit
            print("build error:", repr(e))

    # Treat SIGTERM like Ctrl-C so the cleanup below also runs on `kill`.
    def _stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _stop)

    rebuild()
    httpd = serve(args.port)
    rel = post_dir.relative_to(SITE_ROOT).as_posix()
    print(f"\n  open  http://localhost:{args.port}/{rel}/\n  editing {post_dir / '_src' / 'post.md'}\n  Ctrl-C to stop\n")

    state = snapshot(post_dir)
    try:
        while True:
            time.sleep(args.interval)
            new = snapshot(post_dir)
            if new != state:
                state = new
                rebuild()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
        # Leave a clean, publishable index.html behind.
        build.build(post_dir, dev=False)
        stamp = post_dir / ".build-stamp"
        if stamp.exists():
            stamp.unlink()
        print("\nstopped; wrote clean index.html")


if __name__ == "__main__":
    os.chdir(SITE_ROOT)
    main()
