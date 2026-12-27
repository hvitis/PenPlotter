#!/usr/bin/env python3
"""
Local static dev server for A1-Plot CoreXY GitHub Pages site.
Zero external dependencies. Serves proper MIME types for .3mf, .stl, .gcode, .yaml, .scad, .svg.
Usage:
  python3 scripts/serve.py [--port 8000] [--dir .|_site] [--build]
"""

from __future__ import annotations

import argparse
import functools
import http.server
import mimetypes
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

mimetypes.add_type("model/3mf", ".3mf")
mimetypes.add_type("model/stl", ".stl")
mimetypes.add_type("text/yaml; charset=utf-8", ".yaml")
mimetypes.add_type("text/yaml; charset=utf-8", ".yml")
mimetypes.add_type("text/plain; charset=utf-8", ".gcode")
mimetypes.add_type("text/plain; charset=utf-8", ".scad")
mimetypes.add_type("image/svg+xml", ".svg")


class ArchitecturalHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Always serve fresh assets during local iteration
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve A1-Plot CoreXY static site locally")
    parser.add_argument("--port", type=int, default=8000, help="HTTP port (default: 8000)")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--dir", default="_site", help="Directory to serve (default: _site)")
    parser.add_argument("--build", action="store_true", help="Run scripts/build_site.py before serving")
    args = parser.parse_args()

    if args.build or (args.dir == "_site" and not (ROOT / "_site").is_dir()):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py")], check=True)

    serve_dir = (ROOT / args.dir).resolve()
    if not serve_dir.is_dir():
        print(f"ERROR: serve directory does not exist: {serve_dir}", file=sys.stderr)
        return 1

    handler = functools.partial(ArchitecturalHandler, directory=str(serve_dir))
    server = http.server.ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Serving {serve_dir} at http://{args.host}:{args.port}/ (Ctrl+C to stop)")
    print(f"  Overview:     http://{args.host}:{args.port}/index.html")
    print(f"  Instructions: http://{args.host}:{args.port}/instructions.html")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
