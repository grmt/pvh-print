#!/usr/bin/env python3
"""Wrap a captured on-screen map SVG in an ISO paper frame and export it.

This module deliberately contains no map data and no map renderer. The browser
owns the single rendering pipeline; this service only places its captured SVG
on paper and asks Inkscape to convert that SVG to PDF or PNG.
"""

import argparse
import os
import re
import subprocess


PAGE_SIZES = {"a5": (148, 210), "a4": (210, 297), "a3": (297, 420)}


def _rewrap_svg(svg_text, width_mm, height_mm, preserve="xMidYMid slice"):
    match = re.search(r'viewBox="([^"]+)"', svg_text)
    view_box = match.group(1) if match else f"0 0 {width_mm} {height_mm}"
    inner_match = re.search(r"<svg[^>]*>(.*)</svg>\s*$", svg_text, re.DOTALL)
    inner = inner_match.group(1) if inner_match else svg_text
    return (
        f'<svg width="{width_mm}" height="{height_mm}" viewBox="{view_box}" '
        f'preserveAspectRatio="{preserve}" overflow="hidden">{inner}</svg>'
    )


def build_page_svg(map_svg, inset_svg, page_width_mm, page_height_mm):
    """Place the exact browser-rendered crop and optional locator inset."""
    margin = 15
    map_width = page_width_mm - margin * 2
    map_height = page_height_mm - margin * 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_width_mm}mm" '
        f'height="{page_height_mm}mm" viewBox="0 0 {page_width_mm} {page_height_mm}">',
        f'<rect width="{page_width_mm}" height="{page_height_mm}" fill="#ffffff"/>',
        f'<clipPath id="mapclip"><rect width="{map_width}" height="{map_height}"/></clipPath>',
        f'<g transform="translate({margin},{margin})" clip-path="url(#mapclip)">',
        _rewrap_svg(map_svg, map_width, map_height),
        "</g>",
        f'<rect x="{margin}" y="{margin}" width="{map_width}" height="{map_height}" '
        'fill="none" stroke="#8a8570" stroke-width="0.4"/>',
        f'<rect x="{margin + 1.2}" y="{margin + 1.2}" width="{map_width - 2.4}" '
        f'height="{map_height - 2.4}" fill="none" stroke="#8a8570" stroke-width="0.15"/>',
    ]
    if inset_svg:
        inset_width, inset_height = map_width * 0.22, map_height * 0.16
        inset_x, inset_y = margin + 3, margin + map_height - inset_height - 3
        parts.extend(
            [
                f'<rect x="{inset_x - 1.5:.2f}" y="{inset_y - 1.5:.2f}" '
                f'width="{inset_width + 3:.2f}" height="{inset_height + 3:.2f}" rx="1" '
                'fill="#ffffff" stroke="#8a8570" stroke-width="0.3"/>',
                f'<g transform="translate({inset_x:.2f},{inset_y:.2f})">',
                _rewrap_svg(inset_svg, inset_width, inset_height, preserve="xMidYMid meet"),
                "</g>",
            ]
        )
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map-svg", required=True)
    parser.add_argument("--inset-svg")
    parser.add_argument("--page-size", choices=PAGE_SIZES, default="a4")
    parser.add_argument("--orientation", choices=("portrait", "landscape"), default="portrait")
    parser.add_argument("--out", required=True, help="output basename without extension")
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--png", action="store_true")
    parser.add_argument("--dpi", type=int, default=300)
    args = parser.parse_args()

    page_width, page_height = PAGE_SIZES[args.page_size]
    if args.orientation == "landscape":
        page_width, page_height = page_height, page_width
    with open(args.map_svg, encoding="utf-8") as source:
        map_svg = source.read()
    inset_svg = None
    if args.inset_svg:
        with open(args.inset_svg, encoding="utf-8") as source:
            inset_svg = source.read()

    svg_path = args.out + ".svg"
    with open(svg_path, "w", encoding="utf-8") as target:
        target.write(build_page_svg(map_svg, inset_svg, page_width, page_height))
    if args.pdf:
        subprocess.run(
            ["inkscape", svg_path, "--export-type=pdf", f"--export-filename={args.out}.pdf"],
            check=True,
        )
    if args.png:
        subprocess.run(
            ["inkscape", svg_path, "--export-type=png", f"--export-dpi={args.dpi}",
             f"--export-filename={args.out}.png"],
            check=True,
        )


if __name__ == "__main__":
    main()
