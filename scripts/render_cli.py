"""Regenerate the CLI icon and README roster with `python -m scripts.render_cli` from the repo root."""

import os
import re
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

from rich.console import Console
from rich.terminal_theme import TerminalTheme

from pantheon import cli

ROOT = Path(__file__).resolve().parents[1]
SVG = "http://www.w3.org/2000/svg"
THEME = TerminalTheme(
    (12, 17, 30),
    (220, 231, 247),
    [
        (146, 164, 194),
        (248, 129, 119),
        (91, 214, 173),
        (247, 201, 116),
        (116, 184, 255),
        (188, 158, 255),
        (135, 213, 255),
        (238, 245, 255),
    ],
)


def draw_blocks(node: ET.Element) -> None:
    """Use the terminal's half-cell grid instead of font-dependent block metrics."""
    text = node.text or ""
    if not any(c in text for c in "█▀▄"):
        return
    cell = float(node.attrib["textLength"]) / len(text)
    x = float(node.attrib["x"])
    baseline = float(node.attrib["y"])
    # Rich positions text 20 units below the row origin. Offset by a little
    # more than its 1.5-unit inset to avoid half-pixel rounding seams.
    y = baseline - 20 + 1.51
    paths = []
    for run in re.finditer(r"█+|▀+|▄+", text):
        left = x + run.start() * cell
        top = y + (cell if run[0][0] == "▄" else 0)
        height = 2 * cell if run[0][0] == "█" else cell
        paths.append(f"M{left:g} {top:g}h{len(run[0]) * cell:g}v{height:g}H{left:g}Z")
    style = node.attrib["class"]
    node.clear()
    node.tag = "g"
    ET.SubElement(
        node, "path", {"class": style, "shape-rendering": "crispEdges", "d": "".join(paths)}
    )
    for symbol in re.finditer(r"[^█▀▄\s]", text):
        cx = x + cell * (symbol.start() + 0.5)
        ET.SubElement(
            node,
            "text",
            {"class": style, "x": f"{cx:g}", "y": f"{baseline:g}", "text-anchor": "middle"},
        ).text = symbol[0]


def render_icon() -> None:
    """Export the winged temple by itself with a transparent margin for square avatars."""
    margin = 3
    size = len(cli._SANCTUM[0]) + 2 * margin
    root = ET.Element("svg", xmlns=SVG, viewBox=f"0 0 {size} {size}")
    root.set("shape-rendering", "crispEdges")
    ET.SubElement(root, "title").text = "Pantheon CLI — Sanctum"
    paths = {color: [] for color in cli._INK}
    for y, row in enumerate(cli._SANCTUM, start=(size - len(cli._SANCTUM)) // 2):
        for run in re.finditer(r"([a-z])\1*", row):
            x = margin + run.start()
            paths[run[1]].append(f"M{x} {y}h{len(run[0])}v1H{x}Z")
    for color, commands in paths.items():
        ET.SubElement(root, "path", fill=cli._INK[color], d="".join(commands))
    ET.indent(root)
    (ROOT / "docs/images/pantheon-cli-icon.svg").write_text(
        ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8"
    )


def main() -> None:
    render_icon()
    with (
        TemporaryDirectory() as tmp,
        patch.dict(
            os.environ,
            {
                "PANTHEON_DATA_DIR": tmp,
                "OPENAI_API_KEY": "preview-only",
                "ANTHROPIC_API_KEY": "preview-only",
                "PANTHEON_WORKSPACE": str(Path(tmp) / "garden"),
            },
            clear=True,
        ),
    ):
        console = Console(
            file=StringIO(), width=108, record=True, color_system="truecolor", force_terminal=False
        )
        with patch.object(cli, "console", console):
            config = Path(tmp) / "config/pantheon.yaml"
            config.parent.mkdir()
            config.write_bytes((ROOT / "config/pantheon.example.yaml").read_bytes())
            cli.list_roles(config=None)

    svg = console.export_svg(title="pantheon roles", theme=THEME, unique_id="pantheon")
    # GitHub's embedded SVGs cannot rely on external fonts.
    svg = re.sub(r"@font-face\s*\{[^}]+\}", "", svg)
    svg = svg.replace("Fira Code, monospace", 'Menlo, Consolas, "DejaVu Sans Mono", monospace')
    # Contrast-adjusted equivalents of the CLI's truecolor accents on midnight blue.
    colors = {
        "#1677c8": "#75baff",
        "#7047c8": "#b69cff",
        "#6c6c6c": "#92a4c2",
        "#c93c37": "#ff8778",
        "#376ac3": "#709dff",
        "#a13bb2": "#eb94eb",
        "#8961d6": "#b49aff",
        "#238636": "#5dd4a9",
        "#5f5f5f": "#414f69",
    }
    for source, target in colors.items():
        svg = svg.replace(source, target)
    ET.register_namespace("", SVG)
    root = ET.fromstring(svg)
    root.insert(0, ET.Element("title"))
    root[0].text = "Pantheon CLI — pantheon roles"
    matrix = root.find(f".//{{{SVG}}}g[@class='pantheon-matrix']")
    if matrix is None:
        raise ValueError("Unexpected Rich SVG structure")
    for node in list(matrix):
        if node.tag == f"{{{SVG}}}text":
            if (node.text or "").strip():
                draw_blocks(node)
            else:
                matrix.remove(node)
    ET.indent(root)
    lines = ET.tostring(root, encoding="unicode").splitlines()
    output = "\n".join(line.rstrip() for line in lines if line.strip()) + "\n"
    (ROOT / "docs/images/pantheon-cli.svg").write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
