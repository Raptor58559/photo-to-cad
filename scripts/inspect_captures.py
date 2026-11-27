#!/usr/bin/env python3
"""Create a local photo inventory and numbered, orientation-corrected proof sheets."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess


EXTENSIONS = {".heic", ".heif", ".jpg", ".jpeg", ".png", ".tiff", ".tif", ".dng"}
TAGS = (
    "FileType", "ImageWidth", "ImageHeight", "Orientation", "Make", "Model",
    "LensModel", "FocalLength", "FocalLengthIn35mmFormat", "DateTimeOriginal",
    "OffsetTimeOriginal", "AccelerationVector",
)


def fingerprint(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read_tags(exiftool, paths):
    if not exiftool:
        return {}
    by_path = {}
    for start in range(0, len(paths), 100):
        command = [exiftool, "-j", "-n", *["-" + tag for tag in TAGS], *map(str, paths[start:start+100])]
        result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=120)
        # ExifTool can report errors for individual inputs alongside useful results.
        try:
            records = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"ExifTool produced no usable JSON: {result.stderr.strip()}") from exc
        for record in records:
            data = {key: record[key] for key in (*TAGS, "Error") if key in record}
            by_path[record["SourceFile"]] = data
    return by_path


def inclination(value):
    if isinstance(value, str):
        value = value.split()
    try:
        x, y, z = map(float, value)
    except (TypeError, ValueError):
        return None
    if not all(map(math.isfinite, (x, y, z))) or not .75 <= math.hypot(x, y, z) <= 1.25:
        return None
    return round(math.degrees(math.atan2(math.hypot(x, y), abs(z))), 1)


def inventory(paths, output, exiftool):
    by_path = read_tags(exiftool, paths)
    fingerprints = {}
    records, sheets = [], []
    try:
        from PIL import Image, ImageDraw, ImageOps
    except ImportError:
        Image = None
    if Image:
        try:
            from pillow_heif import register_heif_opener
        except ImportError:
            pass
        else:
            register_heif_opener()

    for number, path in enumerate(paths, 1):
        digest = fingerprint(path)
        tags = by_path.get(str(path), {})
        record = {"id": number, "file": str(path), "bytes": path.stat().st_size,
                  "sha256": digest, "duplicate_of": fingerprints.get(digest),
                  "exif": tags, "inclination_to_horizontal_deg": inclination(tags.get("AccelerationVector"))}
        fingerprints.setdefault(digest, number)
        records.append(record)
        if not Image:
            continue
        slot = (number-1) % 12
        if slot == 0:
            canvas = Image.new("RGB", (4*300, 3*263), "#f5f5f3")
            draw = ImageDraw.Draw(canvas)
        cell_x, cell_y = slot % 4 * 300, slot // 4 * 263
        try:
            with Image.open(path) as original:
                orientation = original.getexif().get(274)
                if orientation is not None and "Orientation" not in tags:
                    tags["Orientation"] = int(orientation)
                image = ImageOps.exif_transpose(original).convert("RGB")
                record["upright_pixels"] = list(image.size)
                image.thumbnail((284, 226))
                canvas.paste(image, (cell_x+(300-image.width)//2, cell_y+8))
        except (OSError, ValueError, SyntaxError) as exc:
            record["preview_error"] = str(exc)
            draw.text((cell_x+8, cell_y+95), "Preview unavailable", fill="#872f28")
        draw.text((cell_x+8, cell_y+239), f"{number:02}  {path.name[:36]}", fill="#141e23")
        if slot == 11 or number == len(paths):
            name = f"contact-sheet-{len(sheets)+1:02}.jpg"
            canvas.save(output / name, quality=90)
            sheets.append(name)

    return {"exiftool_used": str(exiftool) if exiftool else None,
            "contact_sheets": sheets, "photos": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+", help="explicit photo files or capture directories")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--exiftool", default=shutil.which("exiftool"), help="optional ExifTool executable")
    args = parser.parse_args()
    destination = args.out.resolve()
    found = set()
    for item in args.inputs:
        location = item.resolve(strict=True)
        if location.is_dir() and location.is_relative_to(destination):
            parser.error("Use a separate analysis directory")
        candidates = location.rglob("*") if location.is_dir() else (location,)
        found.update(path.resolve() for path in candidates if path.is_file() and not path.is_symlink()
                     and path.suffix.lower() in EXTENSIONS and not path.resolve().is_relative_to(destination))
    if not found:
        parser.error("No supported photos in the specified inputs")
    destination.mkdir(parents=True, exist_ok=True)
    data = inventory(sorted(found), destination, args.exiftool)
    (destination / "capture-manifest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
    print(f"{len(data['photos'])} photos, {len(data['contact_sheets'])} contact sheets")
    if not args.exiftool:
        print("ExifTool unavailable. Apple MakerNotes were skipped.")


if __name__ == "__main__":
    main()
