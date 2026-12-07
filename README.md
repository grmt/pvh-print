# avpvh-print-map-service

Minimal HTTP wrapper around Inkscape (`python:3-alpine` + `inkscape` +
`font-dejavu`) that places a browser-captured SVG map into an ISO paper frame
(A3/A4/A5, portrait/landscape) and exports it to PDF, isolated as its own
internal container service.

Built daily (and on every `Dockerfile`, `print_server.py`, or
`capture_to_pdf.py` change) by
[`.github/workflows/build.yml`](.github/workflows/build.yml), always with
`--pull`, and pushed to GHCR:

- `ghcr.io/grmt/avpvh-print-map-service:latest`

This keeps the image current with upstream Python/Alpine/Inkscape security
fixes without anyone having to remember to rebuild it by hand.

Called only by the [avpvh-print-map](https://github.com/grmt/avpvh-print-map)
plugin's `/print-pdf` route, as `http://avpvh-print-map-service:8080/print`
(the compose service of the same name in docker-scripts). Until 2026-12 the
repo, image and service were all called `pvh-print`.
