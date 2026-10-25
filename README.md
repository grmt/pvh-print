# pvh-print

Minimal HTTP wrapper around Inkscape (`python:3-alpine` + `inkscape` +
`font-dejavu`) that places a browser-captured SVG map into an ISO paper frame
(A3/A4/A5, portrait/landscape) and exports it to PDF, isolated as its own
internal container service.

Built daily (and on every `Dockerfile`, `print_server.py`, or
`capture_to_pdf.py` change) by
[`.github/workflows/build.yml`](.github/workflows/build.yml), always with
`--pull`, and pushed to GHCR:

- `ghcr.io/grmt/pvh-print:latest`

This keeps the image current with upstream Python/Alpine/Inkscape security
fixes without anyone having to remember to rebuild it by hand.
