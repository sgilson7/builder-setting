#!/usr/bin/env python3
"""Serve deck/ on http://127.0.0.1:PORT with single byte ranges, so Safari and
WebKit play a Manim slide's video (they won't without ranges). The handler is
the Manim kit's page check's.

    python3 tools/deck/serve.py [PORT] [--deck DIR]
"""
import functools
import http.server
import re
import sys
from pathlib import Path

DECK = Path(__file__).resolve().parents[2] / "deck"


class Handler(http.server.SimpleHTTPRequestHandler):
    """Static files with single byte ranges."""
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".json": "application/json", ".mp4": "video/mp4",
                      ".svg": "image/svg+xml", ".ttf": "font/ttf"}

    def send_head(self):
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        path = Path(self.translate_path(self.path))
        if not m or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        start = int(m[1]) if m[1] else size - int(m[2])
        end = min(int(m[2]), size - 1) if m[1] and m[2] else size - 1
        f = path.open("rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(str(path)))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        self.range_left = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        left = getattr(self, "range_left", None)
        if left is None:
            return super().copyfile(source, outputfile)
        outputfile.write(source.read(left))

    def log_message(self, *args):
        pass


def server(deck, port=0):
    """A server for `deck` on 127.0.0.1 (port 0: any free port); call serve_forever()."""
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(deck)))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    deck = Path(args[args.index("--deck") + 1]) if "--deck" in args else DECK
    port = next((int(a) for a in args if a.isdigit()), 8000)
    s = server(deck, port)
    print(f"serving {deck} on http://127.0.0.1:{s.server_address[1]}/")
    s.serve_forever()
