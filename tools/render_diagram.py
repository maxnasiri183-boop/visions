"""Render a draw.io diagram into an editable ``.drawio.svg`` file.

The output is an SVG image that GitHub shows inline and that draw.io opens for
editing, because the diagram source travels in the SVG ``content`` attribute.

    python tools/render_diagram.py docs/diagrams/accuracy.drawio
    python tools/render_diagram.py docs/diagrams/accuracy.drawio.svg --png /tmp/check.png
    python tools/render_diagram.py docs/diagrams/accuracy.drawio.svg --extract

The input is either draw.io XML (``.drawio``) or a ``.drawio.svg`` produced by
this tool or by draw.io with uncompressed XML. ``--extract`` prints the
embedded XML so it can be edited and rendered again.

Rendering uses the official draw.io viewer, pinned by release and SHA-256,
downloaded once into ``~/.cache/visions``. Set ``PLAYWRIGHT_CHROMIUM`` to a
Chromium binary when Playwright's own browser is not installed.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import os
import re
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

VIEWER_RELEASE = "v32.8.2"
VIEWER_URL = (
    "https://raw.githubusercontent.com/jgraph/drawio/"
    f"{VIEWER_RELEASE}/src/main/webapp/js/viewer-static.min.js"
)
VIEWER_SHA256 = "9910b48830cad2ed0d8da5f8d541b620e1de8d0abb21435b56f8e5b3c5493d13"

RENDER = """
xml => {
  const doc = mxUtils.parseXml(xml);
  const host = document.getElementById('host');
  const viewer = new GraphViewer(host, doc.documentElement, {
    highlight: 'none', nav: false, toolbar: null, resize: false,
  });
  const svg = viewer.graph.getSvg('#ffffff', 1, 16, false, null, true);
  svg.setAttribute('content', xml);
  return new XMLSerializer().serializeToString(svg);
}
"""


def viewer_script() -> Path:
    path = Path.home() / ".cache" / "visions" / f"drawio-viewer-{VIEWER_RELEASE}.js"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(VIEWER_URL, timeout=60) as response:
            data = response.read()
        path.with_suffix(".tmp").write_bytes(data)
        path.with_suffix(".tmp").replace(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != VIEWER_SHA256:
        path.unlink()
        sys.exit(f"draw.io viewer checksum mismatch: {digest}")
    return path


def diagram_xml(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.name.endswith(".svg"):
        match = re.search(r'\scontent="([^"]*)"', text)
        if not match:
            sys.exit(f"{path} has no embedded draw.io source")
        text = html.unescape(match.group(1))
    if "<mxGraphModel" not in text:
        sys.exit(f"{path} is not uncompressed draw.io XML")
    return text


def render(xml: str, png: Path | None) -> str:
    executable = os.environ.get("PLAYWRIGHT_CHROMIUM")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable or None)
        page = browser.new_page(device_scale_factor=2)
        page.set_content("<!doctype html><html><body><div id='host'></div></body></html>")
        page.add_script_tag(path=str(viewer_script()))
        svg = page.evaluate(RENDER, xml)
        if png:
            page.set_content(
                "<!doctype html><html><body style='margin:0'>" + svg + "</body></html>"
            )
            page.locator("svg").screenshot(path=str(png))
        browser.close()
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("diagram", type=Path, help=".drawio or .drawio.svg file")
    parser.add_argument("--out", type=Path, help="output .drawio.svg path")
    parser.add_argument("--png", type=Path, help="also write a PNG preview")
    parser.add_argument("--extract", action="store_true", help="print the embedded XML")
    args = parser.parse_args()

    xml = diagram_xml(args.diagram)
    if args.extract:
        print(xml)
        return
    out = args.out or args.diagram.with_name(
        args.diagram.name.removesuffix(".svg").removesuffix(".drawio") + ".drawio.svg"
    )
    out.write_text(render(xml, args.png), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
