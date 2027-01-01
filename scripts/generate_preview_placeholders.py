#!/usr/bin/env python3
"""Generate labeled 1920x1080 RGB PNG placeholders for the first 12 scenes."""

from __future__ import annotations

import argparse
import csv
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREVIEW_DIR = ROOT / "output" / "1971_meghna" / "preview_00-01"
WIDTH = 1920
HEIGHT = 1080

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def make_canvas() -> list[bytearray]:
    rows = []
    for y in range(HEIGHT):
        blend = y / (HEIGHT - 1)
        color = (
            int(13 + 19 * blend),
            int(26 + 15 * blend),
            int(43 + 10 * blend),
        )
        rows.append(bytearray(bytes(color) * WIDTH))
    return rows


def fill_rect(
    rows: list[bytearray], x: int, y: int, width: int, height: int, color: tuple[int, int, int]
) -> None:
    x0, x1 = max(0, x), min(WIDTH, x + width)
    segment = bytes(color) * max(0, x1 - x0)
    for row_index in range(max(0, y), min(HEIGHT, y + height)):
        rows[row_index][x0 * 3 : x1 * 3] = segment


def draw_text(
    rows: list[bytearray],
    text: str,
    y: int,
    scale: int,
    color: tuple[int, int, int],
) -> None:
    text = text.upper()
    char_width = 6 * scale
    total_width = len(text) * char_width - scale
    x_start = (WIDTH - total_width) // 2
    for char_index, char in enumerate(text):
        glyph = FONT.get(char, FONT[" "])
        char_x = x_start + char_index * char_width
        for glyph_y, glyph_row in enumerate(glyph):
            for glyph_x, pixel in enumerate(glyph_row):
                if pixel == "1":
                    fill_rect(
                        rows,
                        char_x + glyph_x * scale,
                        y + glyph_y * scale,
                        scale,
                        scale,
                        color,
                    )


def write_png(path: Path, rows: list[bytearray]) -> None:
    raw = b"".join(b"\x00" + row for row in rows)
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, level=6))
        + chunk(b"IEND", b"")
    )
    path.write_bytes(data)


def generate(markers_csv: Path, output_dir: Path, count: int) -> list[Path]:
    if not markers_csv.is_file():
        raise FileNotFoundError(f"Marker CSV not found: {markers_csv}")
    with markers_csv.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if count < 1 or count > len(rows):
        raise ValueError(f"Requested {count} placeholders but CSV has {len(rows)} scene rows.")

    output_dir.mkdir(parents=True, exist_ok=True)
    created = []
    accents = {
        "H": (235, 177, 86),
        "C": (235, 177, 86),
        "M": (95, 190, 202),
        "D": (220, 130, 105),
        "2": (139, 192, 154),
    }
    for index, row in enumerate(rows[:count], start=1):
        marker = row["Marcus_Marker"]
        rows_pixels = make_canvas()
        accent = accents.get(marker[:1], (235, 177, 86))
        fill_rect(rows_pixels, 180, 170, WIDTH - 360, 4, accent)
        fill_rect(rows_pixels, 180, HEIGHT - 174, WIDTH - 360, 4, accent)
        draw_text(rows_pixels, "DUMMY PREVIEW", 235, 5, (185, 197, 207))
        draw_text(rows_pixels, f"SCENE {index:03}", 355, 14, (245, 239, 223))
        draw_text(rows_pixels, marker, 505, 10, accent)
        draw_text(rows_pixels, row["Timecode"], 645, 9, (216, 226, 232))
        if "[VERIFY]" in row["Map_Cue"]:
            draw_text(rows_pixels, "[VERIFY]", 790, 8, (255, 190, 106))
        else:
            draw_text(rows_pixels, "PLACEHOLDER ART", 790, 6, (155, 171, 183))
        path = output_dir / f"{index:03}.png"
        write_png(path, rows_pixels)
        created.append(path)
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--markers-csv", type=Path, default=PREVIEW_DIR / "marcus_markers.csv")
    parser.add_argument("--output-dir", type=Path, default=PREVIEW_DIR / "images")
    parser.add_argument("--count", type=int, default=12)
    args = parser.parse_args()
    try:
        files = generate(args.markers_csv, args.output_dir, args.count)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"Generated {len(files)} labeled 1920x1080 PNG placeholders in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
