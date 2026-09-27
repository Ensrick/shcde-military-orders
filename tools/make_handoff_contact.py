"""Make a compact eight-facing sample sheet for the Photoshop handoff."""

from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path("out/photoshop-handoff")
for unit in ("swordsman", "knight"):
    cell_w, cell_h = 220, 240
    sheet = Image.new("RGB", (cell_w * 8, cell_h * 3), (75, 75, 72))
    draw = ImageDraw.Draw(sheet)
    for facing in range(8):
        name = f"body_{unit}-{facing}.png"
        for row, folder in enumerate(("source", "preview-red", "draft-team-mask")):
            image = Image.open(ROOT / unit / folder / name).convert("RGBA")
            if folder == "draft-team-mask":
                image = Image.merge("RGBA", (*[image.getchannel("R")]*3,
                                             Image.new("L", image.size, 255)))
            image.thumbnail((cell_w - 20, cell_h - 32), Image.Resampling.NEAREST)
            x = facing * cell_w + (cell_w - image.width) // 2
            y = row * cell_h + 25 + (cell_h - 32 - image.height) // 2
            sheet.paste(image, (x, y), image)
            draw.text((facing * cell_w + 7, row * cell_h + 6),
                      f"{unit} {facing}: {folder}", fill=(255, 232, 168))
    sheet.save(ROOT / f"{unit}-eight-facing-sample.png")
