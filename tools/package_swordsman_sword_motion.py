"""Bundle the eight numbered Swordsman sword-motion previews for art review."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path("out/photoshop-handoff/swordsman")
OUT = Path("out/swordsman-sword-motion-review")
STARTS = (128, 152, 176, 200, 224, 248, 272, 296)
TILE = (230, 300)
REPS = (0, 8, 16, 23)
SPOT_FRAMES = ((247, 224), (256, 248), (274, 272), (319, 296))
SHIELD_FRAMES = ((176, 176), (316, 296))
TORSO_FRAMES = ((318, 296),)
CONTACT_TILE = (240, 260)
CONTACT_COLUMNS = 8
CONTACT_HEADER = 30


def preview_dir(start: int) -> Path:
    if start == 152:
        return Path("out/sam2-swordsman-attack-preview")
    return Path(f"out/sam2-swordsman-attack-{start}-preview")


def spot_review(frames: tuple[tuple[int, int], ...]) -> Image.Image:
    """Place each original beside its corrected red preview."""
    tile_w, tile_h = 600, 550
    columns = min(2, len(frames))
    sheet = Image.new("RGB", (tile_w * columns,
                              tile_h * ((len(frames) + columns - 1) // columns)),
                      (55, 55, 55))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=19)
    for index, (sprite_index, start) in enumerate(frames):
        name = f"body_swordsman-{sprite_index}"
        items = (
            ("source", ROOT / "source" / f"{name}.png"),
            ("revised red", preview_dir(start) / "review-frames" / f"{name}-red.png"),
        )
        for col, (label, path) in enumerate(items):
            sprite = Image.open(path).convert("RGBA")
            bounds = sprite.getchannel("A").getbbox()
            if bounds is None:
                raise ValueError(f"Empty preview: {name}")
            crop = sprite.crop(bounds)
            scale = min(4.0, 280 / crop.width, 500 / crop.height)
            shown = crop.resize((round(crop.width * scale),
                                 round(crop.height * scale)), Image.Resampling.NEAREST)
            cell_x = (index % columns) * tile_w + col * (tile_w // 2)
            cell_y = (index // columns) * tile_h
            x = cell_x + (tile_w // 2 - shown.width) // 2
            y = cell_y + tile_h - shown.height - 8
            sheet.paste(shown, (x, y), shown)
            draw.text((cell_x + 8, cell_y + 8), f"sprite {sprite_index} · {label}",
                      fill=(255, 230, 150), font=font)
    return sheet


def all_frames_review() -> Image.Image:
    """Show every red draft sprite in one numbered, group-separated sheet."""
    tile_w, tile_h = CONTACT_TILE
    rows_per_group = 24 // CONTACT_COLUMNS
    group_h = CONTACT_HEADER + rows_per_group * tile_h
    sheet = Image.new("RGB", (tile_w * CONTACT_COLUMNS,
                              group_h * len(STARTS)), (55, 55, 55))
    draw = ImageDraw.Draw(sheet)
    title_font = ImageFont.load_default(size=20)
    label_font = ImageFont.load_default(size=17)
    for group_index, start in enumerate(STARTS):
        top = group_index * group_h
        draw.text((10, top + 3), f"Sprites {start}-{start + 23} · 24 frames",
                  fill=(255, 230, 150), font=title_font)
        for offset in range(24):
            index = start + offset
            path = (preview_dir(start) / "review-frames" /
                    f"body_swordsman-{index}-red.png")
            sprite = Image.open(path).convert("RGBA")
            bounds = sprite.getchannel("A").getbbox()
            if bounds is None:
                raise ValueError(f"Empty preview: {index}")
            cropped = sprite.crop(bounds)
            scale = min(3.0, (tile_w - 16) / cropped.width,
                        (tile_h - 38) / cropped.height)
            shown = cropped.resize((round(cropped.width * scale),
                                    round(cropped.height * scale)),
                                   Image.Resampling.NEAREST)
            col, row = offset % CONTACT_COLUMNS, offset // CONTACT_COLUMNS
            cell_x = col * tile_w
            cell_y = top + CONTACT_HEADER + row * tile_h
            x = cell_x + (tile_w - shown.width) // 2
            y = cell_y + tile_h - shown.height - 5
            sheet.paste(shown, (x, y), shown)
            draw.text((cell_x + 7, cell_y + 5), f"{index}  ({offset + 1:02d}/24)",
                      fill=(255, 230, 150), font=label_font)
    return sheet


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=17)
    overview = Image.new("RGB", (TILE[0] * len(REPS), TILE[1] * len(STARTS)),
                         (55, 55, 55))
    draw = ImageDraw.Draw(overview)
    note = (
        "Swordsman sword-motion review: sprites 128-319.\n"
        "Each index group has a 24-frame GIF, numbered collage, mask collage,\n"
        "and the original sprite, native mask, revised team mask, red preview,\n"
        "5x preview, and preview source for every frame.\n"
        "Spot corrections: sprites 176, 247, 256, 274, 318, and 319.\n"
        "Shield-face corrections: sprites 176 and 316.\n"
        "Sprite 274 keeps its existing chest cross white.\n"
        "These are draft art masks, not installed game assets. The 272-295\n"
        "group still needs shield-face inversion in several turning poses.\n"
        "The 296-319 group has pale tunic regions in some fast turns.\n"
        "all-192-numbered-contact-sheet.png shows every current red draft.\n"
        "Frames 06-08 of the earlier walking preview remain for spot fixes.\n"
    )
    (OUT / "README.txt").write_text(note, encoding="utf-8")
    archive_path = OUT / "swordsman-sword-motion-all-192.zip"
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(OUT / "README.txt", "README.txt")
        for row, start in enumerate(STARTS):
            group = preview_dir(start)
            folder = f"sprites-{start}-{start + 23}"
            for filename in ("red-action.gif", "red-action-numbered-collage.png",
                             "region-mask-numbered-collage.png"):
                archive.write(group / filename, f"{folder}/{filename}")
            for offset in range(24):
                name = f"body_swordsman-{start + offset}"
                source = ROOT / "source" / f"{name}.png"
                native = ROOT / "native-mask" / f"{name}.png"
                team = group / f"{name}-team-mask.png"
                red = group / "review-frames" / f"{name}-red.png"
                large = group / "review-frames" / f"{name}-red-5x.png"
                preview_source = group / f"{name}-source-white-shield-cross.png"
                original_pixels = np.asarray(Image.open(source).convert("RGBA"))
                native_pixels = np.asarray(Image.open(native).convert("RGBA"))
                team_pixels = np.asarray(Image.open(team).convert("RGBA"))
                red_pixels = np.asarray(Image.open(red).convert("RGBA"))
                if not (original_pixels.shape == native_pixels.shape ==
                        team_pixels.shape == red_pixels.shape):
                    raise ValueError(f"Pixel dimensions differ: {name}")
                if not np.array_equal(native_pixels[:, :, 1:], team_pixels[:, :, 1:]):
                    raise ValueError(f"Non-team mask channel changed: {name}")
                if not np.array_equal(original_pixels[:, :, 3], red_pixels[:, :, 3]):
                    raise ValueError(f"Preview silhouette changed: {name}")
                for path, suffix in ((source, "source"), (native, "native-mask"),
                                     (team, "team-mask"), (red, "red"),
                                     (large, "red-5x"),
                                     (preview_source, "preview-source")):
                    archive.write(path, f"{folder}/frames/{name}-{suffix}.png")
            for col, offset in enumerate(REPS):
                name = f"body_swordsman-{start + offset}"
                red = Image.open(group / "review-frames" / f"{name}-red.png").convert("RGBA")
                bounds = red.getchannel("A").getbbox()
                if bounds is None:
                    raise ValueError(f"Empty preview: {name}")
                cropped = red.crop(bounds)
                scale = min(4.0, (TILE[0] - 16) / cropped.width,
                            (TILE[1] - 38) / cropped.height)
                shown = cropped.resize((round(cropped.width * scale),
                                        round(cropped.height * scale)),
                                       Image.Resampling.NEAREST)
                x = col * TILE[0] + (TILE[0] - shown.width) // 2
                y = row * TILE[1] + TILE[1] - shown.height - 8
                overview.paste(shown, (x, y), shown)
                draw.text((col * TILE[0] + 8, row * TILE[1] + 8),
                          f"{start}-{start + 23}  #{offset + 1:02d}  sprite {start + offset}",
                          fill=(255, 230, 150), font=font)
    overview.save(OUT / "overview-numbered.png")
    all_frames_review().save(OUT / "all-192-numbered-contact-sheet.png")
    spot_review(SPOT_FRAMES).save(OUT / "spot-fixes-247-256-274-319.png")
    spot_review(SHIELD_FRAMES).save(OUT / "shield-fixes-176-316.png")
    spot_review(TORSO_FRAMES).save(OUT / "torso-fix-318.png")
    with ZipFile(archive_path, "a", compression=ZIP_DEFLATED) as archive:
        archive.write(OUT / "overview-numbered.png", "overview-numbered.png")
        archive.write(OUT / "all-192-numbered-contact-sheet.png",
                      "all-192-numbered-contact-sheet.png")
        archive.write(OUT / "spot-fixes-247-256-274-319.png",
                      "spot-fixes-247-256-274-319.png")
        archive.write(OUT / "shield-fixes-176-316.png",
                      "shield-fixes-176-316.png")
        archive.write(OUT / "torso-fix-318.png", "torso-fix-318.png")
    print(f"Wrote {archive_path}")


if __name__ == "__main__":
    main()
