#!/usr/bin/env python3
"""Pandit Ji PC Agent - read-only, allowlisted file access for the Android client.

Binds to loopback only. For remote access, expose it through Tailscale Serve:
  tailscale serve --bg http://127.0.0.1:8765
Never port-forward this service directly to the public internet.
"""
from __future__ import annotations
import argparse
import json
import mimetypes
import os
import secrets
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

import audit_engine

MAX_DOWNLOAD = 25 * 1024 * 1024
BLOCKED_NAMES = {"windows", "system32", "syswow64", "program files", "program files (x86)", "$recycle.bin", "system volume information"}

def safe_roots(raw: str) -> list[Path]:
    roots = []
    for item in raw.split(";"):
        if not item.strip():
            continue
        p = Path(item.strip()).expanduser().resolve(strict=True)
        if not p.is_dir():
            raise ValueError(f"Not a directory: {p}")
        roots.append(p)
    if not roots:
        raise ValueError("Configure at least one allowed folder with --roots")
    return roots

def inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False

class Handler(BaseHTTPRequestHandler):
    server_version = "PanditJiPC/0.1"
    def reply(self, status, payload, content_type="application/json; charset=utf-8"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        supplied = self.headers.get("Authorization", "")
        expected = "Bearer " + self.server.token
        return secrets.compare_digest(supplied, expected)

    def do_GET(self):
        if not self.authorized():
            return self.reply(401, {"error": "प्रमाणीकरण विफल"})
        parsed = urlparse(self.path)
        if parsed.path == "/api/status":
            return self.reply(200, {"name": "Pandit Ji PC Agent", "version": "0.1", "mode": "read-only"})
        if parsed.path == "/api/roots":
            return self.reply(200, {"roots": [{"id": str(i), "name": p.name or str(p), "path": str(p)} for i,p in enumerate(self.server.roots)]})
        if parsed.path == "/api/list":
            from urllib.parse import parse_qs
            q = parse_qs(parsed.query)
            root_id = q.get("root", [""])[0]
            rel = unquote(q.get("path", [""])[0])
            try:
                root = self.server.roots[int(root_id)]
                target = (root / rel).resolve(strict=True)
                if not inside(target, root) or not target.is_dir():
                    raise ValueError()
                items = []
                for p in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:500]:
                    if p.name.lower() in BLOCKED_NAMES or p.is_symlink():
                        continue
                    try:
                        resolved = p.resolve(strict=True)
                        if not inside(resolved, root):
                            continue
                        st = p.stat()
                        items.append({"name": p.name, "path": str(p.relative_to(root)), "directory": p.is_dir(), "size": st.st_size if p.is_file() else None})
                    except (OSError, ValueError):
                        continue
                return self.reply(200, {"items": items, "read_only": True})
            except (ValueError, IndexError, OSError):
                return self.reply(400, {"error": "यह फ़ोल्डर अनुमति-प्राप्त सूची में नहीं है"})
        if parsed.path == "/api/audit":
            from urllib.parse import parse_qs
            q = parse_qs(parsed.query)
            try:
                root = self.server.roots[int(q.get("root", [""])[0])]
                rel = unquote(q.get("path", [""])[0])
                fmt = q.get("format", ["json"])[0]
                candidate = root / rel
                if candidate.is_symlink():
                    raise ValueError("symlink फ़ाइल अनुमति नहीं")
                target = candidate.resolve(strict=True)
                if not inside(target, root) or not target.is_file():
                    raise ValueError("अनुमति-प्राप्त फ़ाइल नहीं")
                if target.stat().st_size > MAX_DOWNLOAD:
                    return self.reply(413, {"error": "ऑडिट फ़ाइल 25 MB से बड़ी है"})
                if fmt == "json" and target.suffix.lower() == ".json":
                    data = json.loads(target.read_text(encoding="utf-8-sig"))
                elif fmt == "tally-xml" and target.suffix.lower() in (".xml", ".txt"):
                    data = audit_engine.parse_tally_xml(str(target))
                else:
                    return self.reply(415, {"error": "JSON या Tally XML export चुनें"})
                return self.reply(200, audit_engine.audit(data))
            except (ValueError, IndexError, OSError, json.JSONDecodeError, ET.ParseError) as exc:
                return self.reply(400, {"error": "ऑडिट नहीं हो सका: " + str(exc)})
        if parsed.path == "/api/download":
            from urllib.parse import parse_qs
            q = parse_qs(parsed.query)
            try:
                root = self.server.roots[int(q.get("root", [""])[0])]
                rel = unquote(q.get("path", [""])[0])
                candidate = root / rel
                if candidate.is_symlink():
                    raise ValueError()
                target = candidate.resolve(strict=True)
                if not inside(target, root) or not target.is_file():
                    raise ValueError()
                size = target.stat().st_size
                if size > MAX_DOWNLOAD:
                    return self.reply(413, {"error": "फ़ाइल 25 MB से बड़ी है"})
                data = target.read_bytes()
                mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
                return self.reply(200, data, mime)
            except (ValueError, IndexError, OSError):
                return self.reply(400, {"error": "फ़ाइल उपलब्ध नहीं या अनुमति नहीं"})
        return self.reply(404, {"error": "रास्ता नहीं मिला"})

    def do_POST(self):
        return self.reply(405, {"error": "यह एजेंट केवल पढ़ने के लिए है; बदलाव बंद हैं"})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roots", required=True, help="Allowed folders separated by semicolon")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--token", default=os.environ.get("PANDITJI_TOKEN"))
    args = ap.parse_args()
    if not args.token or len(args.token) < 24:
        raise SystemExit("Set PANDITJI_TOKEN to a random secret of at least 24 characters.")
    roots = safe_roots(args.roots)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.token, server.roots = args.token, roots
    print(f"Pandit Ji PC Agent listening on 127.0.0.1:{args.port}; READ-ONLY")
    print("Allowed roots:", ", ".join(map(str, roots)))
    print("Remote access: use Tailscale Serve; do not expose this port publicly.")
    server.serve_forever()

if __name__ == "__main__":
    main()
