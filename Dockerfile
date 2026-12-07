# Isolates the print-map SVG->PDF renderer as its own service, same
# reasoning as tesseract-ocr: a Python-stdlib HTTP wrapper plus one CLI
# dependency (Inkscape, for faithful SVG->PDF export), kept off the
# WordPress runtime and only reachable on the internal docker network.
#
# Rebuilt daily by .github/workflows/build.yml and pushed to GHCR, so
# consumers just pull ghcr.io/grmt/avpvh-print-map-service:latest and get upstream
# Python/Alpine/Inkscape security fixes automatically.
FROM python:3-alpine

# The Alpine inkscape package pulls in zero fonts -- without one, Cairo has
# no glyphs and every label silently renders blank instead of erroring.
# fonts/ holds the map's own fonts (Zilla Slab, IBM Plex Sans and Mono, SIL
# OFL 1.1; the web map serves the same fonts as .woff2), so the PDF matches
# the web map. They are .ttf, decompressed from the @fontsource .woff files:
# fontconfig lists .woff, but Inkscape's text rendering can't load it and
# silently falls back to DejaVu.
# DejaVu stays as the fallback for any character they lack.
RUN apk add --no-cache inkscape font-dejavu fontconfig
COPY fonts/ /usr/share/fonts/avpvh/
RUN fc-cache -f

COPY capture_to_pdf.py print_server.py /app/
WORKDIR /app

EXPOSE 8080
CMD ["python3", "print_server.py"]
