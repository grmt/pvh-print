# Isolates the print-map SVG->PDF renderer as its own service, same
# reasoning as tesseract-ocr: a Python-stdlib HTTP wrapper plus one CLI
# dependency (Inkscape, for faithful SVG->PDF export), kept off the
# WordPress runtime and only reachable on the internal docker network.
#
# Rebuilt daily by .github/workflows/build.yml and pushed to GHCR, so
# consumers just pull ghcr.io/grmt/pvh-print:latest and get upstream
# Python/Alpine/Inkscape security fixes automatically.
FROM python:3-alpine

# The Alpine inkscape package pulls in zero fonts -- without one, Cairo has
# no glyphs and every label silently renders blank instead of erroring.
# DejaVu covers the Latin diacritics this map's place names need (Bérismenil,
# Château..., IJzer) and isn't a pixel-exact match for the map's own IBM Plex
# / Zilla Slab web fonts, but is a legible, widely-available substitute.
RUN apk add --no-cache inkscape font-dejavu fontconfig && fc-cache -f

COPY capture_to_pdf.py print_server.py /app/
WORKDIR /app

EXPOSE 8080
CMD ["python3", "print_server.py"]
