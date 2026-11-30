#!/usr/bin/env python3
"""Run each command in scripts/steps.txt and draw its real output as an image.

These images are renderings, not screen captures, and are labelled as such.
"""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "report" / "assets"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
LABEL = "Rendered program output (not a screen capture)"


def read_steps():
    for line in (ROOT / "scripts" / "steps.txt").read_text().splitlines():
        if line.strip():
            yield line.split("|", 2)


def render(path, command, output):
    font, small = ImageFont.truetype(FONT, 20), ImageFont.truetype(FONT, 15)
    columns = 92
    lines = []
    for raw in [f"$ {command}"] + output.rstrip().splitlines():
        lines += [raw[i:i + columns] for i in range(0, len(raw), columns)] or [""]
    width = int(font.getlength("M" * columns)) + 40
    image = Image.new("RGB", (width, len(lines) * 25 + 76), "#1e1e1e")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, 34], fill="#3a3a3a")
    draw.text((20, 8), LABEL, font=small, fill="#ffffff")
    for i, line in enumerate(lines):
        colour = "#8ae234" if i == 0 else "#e6e6e6"
        draw.text((20, 52 + i * 25), line, font=font, fill=colour)
    image.save(path)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, _, command in read_steps():
        done = subprocess.run(["bash", "-c", command], cwd=ROOT, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = done.stdout.replace(str(ROOT) + "/", "")
        render(ASSETS / f"{name}.png", command, output)
        print("rendered", name)


if __name__ == "__main__":
    main()
