#!/usr/bin/env python3
"""Minimal HTTP wrapper around capture_to_pdf.py.

POST /print with a JSON body regenerates a PDF via Inkscape and returns the
bytes. Isolated as its own container for the same reason as tesseract-ocr:
keeps one occasional, Inkscape-heavy job off the WordPress runtime.
Reachable only on the internal docker network (no published port) -- the
WordPress REST endpoint that calls this (pvh-kaart/v1/print-pdf) is public
(like the plugin's other read-only routes), gated only by a per-IP rate
limit there, so this service validates its own input defensively rather
than trusting the caller.

Body: {"pageSize": "a4"|"a3"|"a5", "orientation": "portrait"|"landscape",
"svg": "<svg ...>...</svg>" (the interactive map's own captured, style-
resolved SVG -- see captureSvg() in the frontend),
"insetSvg": "<svg ...>...</svg>" (optional, the locator inset, same
capture approach)}. svg is required.
"""
import json
import os
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8080

PAGE_SIZES = {"a4", "a3", "a5"}
ORIENTATIONS = {"portrait", "landscape"}
MAX_SVG_BYTES = 8 * 1024 * 1024  # generous -- a detailed crop can have many path points


def validate_svg(text, field):
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{field} must be a non-empty string")
    if len(text.encode("utf-8")) > MAX_SVG_BYTES:
        raise ValueError(f"{field} too large")
    if "<svg" not in text[:200]:
        raise ValueError(f"{field} doesn't look like an SVG document")
    return text


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_json(self, obj, status=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send_json({"ok": True})
            return
        self._send_json({"error": "not found"}, status=404)

    def do_POST(self):
        if self.path != "/print":
            self._send_json({"error": "not found"}, status=404)
            return

        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw) if raw else {}
            if not isinstance(payload, dict):
                raise ValueError("body must be a JSON object")
        except (json.JSONDecodeError, ValueError) as e:
            self._send_json({"error": f"invalid JSON body: {e}"}, status=400)
            return

        page_size = payload.get("pageSize", "a4")
        if page_size not in PAGE_SIZES:
            self._send_json({"error": f"invalid pageSize: {page_size!r}"}, status=400)
            return

        orientation = payload.get("orientation", "portrait")
        if orientation not in ORIENTATIONS:
            self._send_json({"error": f"invalid orientation: {orientation!r}"}, status=400)
            return

        try:
            map_svg = validate_svg(payload.get("svg"), "svg")
            inset_svg = validate_svg(payload["insetSvg"], "insetSvg") if payload.get("insetSvg") else None
        except ValueError as e:
            self._send_json({"error": str(e)}, status=400)
            return

        with tempfile.TemporaryDirectory() as tmp:
            svg_path = os.path.join(tmp, "map.svg")
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(map_svg)
            args = ["python3", "capture_to_pdf.py", "--pdf", "--dpi", "300",
                    "--page-size", page_size, "--orientation", orientation, "--map-svg", svg_path]
            if inset_svg:
                inset_path = os.path.join(tmp, "inset.svg")
                with open(inset_path, "w", encoding="utf-8") as f:
                    f.write(inset_svg)
                args += ["--inset-svg", inset_path]

            out_base = os.path.join(tmp, "opgravingenkaart_print")
            try:
                result = subprocess.run(
                    args + ["--out", out_base],
                    cwd="/app",
                    capture_output=True,
                    timeout=120,
                )
            except subprocess.TimeoutExpired:
                self._send_json({"error": "PDF generation timed out"}, status=504)
                return

            if result.returncode != 0:
                err = result.stderr.decode("utf-8", "replace")
                print(f"[capture_to_pdf exit {result.returncode}] {err}", flush=True)
                self._send_json({"error": err}, status=500)
                return

            pdf_path = out_base + ".pdf"
            if not os.path.exists(pdf_path):
                self._send_json({"error": "PDF not produced"}, status=500)
                return

            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()

        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Disposition", 'attachment; filename="opgravingenkaart.pdf"')
        self.send_header("Content-Length", str(len(pdf_bytes)))
        self.end_headers()
        self.wfile.write(pdf_bytes)


if __name__ == "__main__":
    print(f"Print service listening on :{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
