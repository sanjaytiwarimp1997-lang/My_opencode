#!/usr/bin/env python3
"""Build voiceover, SRT, Marcus marker, and image-prompt files from a scene table."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "data" / "1971_meghna" / "scene_table.md"
DEFAULT_OUTPUT = ROOT / "output" / "1971_meghna"
EXPECTED_SCENES = 180
STYLE_ANCHOR = (
    "2D editorial documentary illustration, muted warm palette, textured paper "
    "grain, dramatic but readable lighting, clean vector-painted forms, "
    "historically appropriate details, restrained composition, consistent "
    "character design, 16:9 landscape frame, no unnecessary text, no logos, "
    "no watermark."
)

TIME_RE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{2}:\d{2})\s*"
    r"(?:-|–|—|to)\s*"
    r"(?P<end>(?:\d{1,2}:)?\d{2}:\d{2})",
    re.IGNORECASE,
)
TAG_RE = re.compile(r"\[(?:PAUSE(?:\s+[^\]]*)?|EMPHASIS)\]", re.IGNORECASE)
EDITORIAL_TAG_RE = re.compile(r"\[(?:VERIFY|HYPOTHESIS)\]", re.IGNORECASE)
KARGIL_RE = re.compile(r"\b(?:kargil|tololing|operation\s+vijay)\b", re.IGNORECASE)


class PackageError(ValueError):
    """Raised when the source table is missing or inconsistent."""


@dataclass(frozen=True)
class Scene:
    start: int
    end: int
    timecode: str
    marker: str
    voiceover: str
    visual_type: str
    prompt: str
    motion: str
    map_cue: str
    visual_tier: str
    sfx_cue: str


def parse_time(value: str) -> int:
    parts = [int(part) for part in value.split(":")]
    if len(parts) == 2:
        minutes, seconds = parts
        hours = 0
    elif len(parts) == 3:
        hours, minutes, seconds = parts
    else:
        raise PackageError(f"Invalid timecode: {value}")
    if minutes > 59 or seconds > 59:
        raise PackageError(f"Invalid timecode: {value}")
    return hours * 3600 + minutes * 60 + seconds


def format_srt_time(seconds: int) -> str:
    hours, remainder = divmod(seconds, 3600)
    minutes, whole_seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{whole_seconds:02},000"


def split_markdown_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip().replace(r"\|", "|") for cell in text.split("|")]


def normalize_header(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def find_column(headers: list[str], names: tuple[str, ...]) -> int | None:
    normalized = [normalize_header(header) for header in headers]
    for name in names:
        target = normalize_header(name)
        for index, header in enumerate(normalized):
            if target == header:
                return index
    return None


def cell(row: list[str], index: int | None) -> str:
    return row[index].strip() if index is not None and index < len(row) else ""


def parse_visual_cell(value: str) -> tuple[str, str]:
    match = re.match(
        r"^\s*(?:\[(2D Scene|Map Animation|Archival/Data Card)\]|"
        r"(2D Scene|Map Animation|Archival/Data Card))\s*:?\s*(.*)$",
        value,
        re.IGNORECASE,
    )
    if match:
        visual_type = next(group for group in match.groups()[:2] if group)
        prompt = match.group(3).strip()
        return visual_type, prompt
    return value.strip(), value.strip()


def infer_visual_tier(visual_type: str, prompt: str) -> str:
    if "ARCHIVE_CLIP" in f"{visual_type} {prompt}".upper():
        return "ARCHIVE_CLIP"
    if normalize_header(visual_type) == normalize_header("Archival/Data Card"):
        return "RESEARCH_NEEDED"
    return "RECREATION_2D"


def sfx_cue_for(visual_type: str) -> str:
    visual_type_key = normalize_header(visual_type)
    if visual_type_key == normalize_header("Map Animation"):
        return (
            "Restrained map whoosh at transition; manually duck BGM under VO in "
            "CapCut; no auto-duck or auto-download."
        )
    if visual_type_key == normalize_header("Archival/Data Card"):
        return (
            "Soft paper transition; keep SFX below VO and duck BGM manually in "
            "CapCut; no auto-duck or auto-download."
        )
    return (
        "Subtle ambience only; keep VO clear and duck BGM manually in CapCut; "
        "no auto-duck or auto-download."
    )


def load_scenes(source: Path) -> list[Scene]:
    if not source.is_file():
        raise PackageError(
            f"Scene-table source not found: {source}\n"
            "Create a Markdown table with scene timecode, Marcus marker, Hindi "
            "voiceover, visual type/image prompt, motion cue, and map cue columns."
        )

    lines = source.read_text(encoding="utf-8-sig").splitlines()
    header_index = next(
        (i for i, line in enumerate(lines) if line.lstrip().startswith("|")),
        None,
    )
    if header_index is None or header_index + 1 >= len(lines):
        raise PackageError("No Markdown scene table found in the source file.")

    headers = split_markdown_row(lines[header_index])
    time_index = find_column(
        headers, ("Timecode", "Scene / timecode", "Timecode / Marker", "Scene")
    )
    marker_index = find_column(headers, ("Marcus Marker", "Marker"))
    voice_index = find_column(
        headers, ("Hindi Voiceover Line", "Hindi Voiceover", "Voiceover")
    )
    visual_index = find_column(headers, ("Visual Type", "Visual Type / 2D Prompt"))
    prompt_index = find_column(headers, ("2D Image Prompt", "Image Prompt"))
    motion_index = find_column(
        headers, ("2D Photo-to-Video Motion Cue", "Photo-to-Video Motion", "Motion Cue")
    )
    map_index = find_column(
        headers, ("Map Animation Cue", "Map Cue", "Map Animation")
    )
    visual_tier_index = find_column(headers, ("visual_tier", "Visual Tier"))

    missing = [
        name
        for name, index in (
            ("timecode", time_index),
            ("Marcus marker", marker_index),
            ("Hindi voiceover", voice_index),
            (
                "visual type or image prompt",
                visual_index if visual_index is not None else prompt_index,
            ),
            ("motion cue", motion_index),
            ("map cue", map_index),
        )
        if index is None
    ]
    if missing:
        raise PackageError("Scene table is missing required columns: " + ", ".join(missing))

    scenes: list[Scene] = []
    for line in lines[header_index + 2 :]:
        if not line.lstrip().startswith("|") or re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
            continue
        row = split_markdown_row(line)
        if len(row) < len(headers):
            continue

        joined = " ".join(row)
        if KARGIL_RE.search(joined):
            continue
        time_value = cell(row, time_index)
        match = TIME_RE.search(time_value)
        if not match:
            continue

        start = parse_time(match.group("start"))
        end = parse_time(match.group("end"))
        if end <= start:
            raise PackageError(f"Scene end must follow start: {time_value}")

        voiceover = cell(row, voice_index)
        if not voiceover:
            raise PackageError(f"Empty voiceover in scene at {time_value}")

        visual_value = cell(row, visual_index)
        visual_type, combined_prompt = parse_visual_cell(visual_value)
        prompt = cell(row, prompt_index) if prompt_index is not None else combined_prompt
        if not visual_type:
            raise PackageError(f"Missing visual type in scene at {time_value}")
        if not prompt:
            raise PackageError(f"Missing image prompt in scene at {time_value}")
        if motion_index is None or not cell(row, motion_index):
            raise PackageError(f"Missing motion cue in scene at {time_value}")
        visual_tier = (
            cell(row, visual_tier_index).upper()
            if visual_tier_index is not None and cell(row, visual_tier_index)
            else infer_visual_tier(visual_type, prompt)
        )
        if visual_tier not in {
            "ARCHIVE_CLIP",
            "RESEARCH_NEEDED",
            "RECREATION_2D",
        }:
            raise PackageError(
                f"Invalid visual_tier '{visual_tier}' in scene at {time_value}."
            )

        scenes.append(
            Scene(
                start=start,
                end=end,
                timecode=f"{format_clock(start)}-{format_clock(end)}",
                marker=cell(row, marker_index),
                voiceover=voiceover,
                visual_type=visual_type,
                prompt=prompt,
                motion=cell(row, motion_index),
                map_cue=cell(row, map_index),
                visual_tier=visual_tier,
                sfx_cue=sfx_cue_for(visual_type),
            )
        )

    scenes.sort(key=lambda scene: scene.start)
    if len(scenes) != EXPECTED_SCENES:
        raise PackageError(
            f"Expected exactly {EXPECTED_SCENES} non-Kargil scenes; found {len(scenes)}."
        )
    for number, scene in enumerate(scenes):
        expected_start = number * 5
        expected_end = expected_start + 5
        if scene.start != expected_start or scene.end != expected_end:
            raise PackageError(
                f"Scene {number + 1:03} must cover "
                f"{format_clock(expected_start)}-{format_clock(expected_end)}; "
                f"found {scene.timecode}."
            )
        if not scene.marker:
            raise PackageError(f"Missing Marcus marker in scene {number + 1:03}.")
    return scenes


def format_clock(seconds: int) -> str:
    minutes, remainder = divmod(seconds, 60)
    return f"{minutes:02}:{remainder:02}"


def clean_caption(text: str) -> str:
    text = EDITORIAL_TAG_RE.sub("", TAG_RE.sub("", text))
    return re.sub(r"\s+", " ", text).strip()


def clean_recording_line(text: str) -> str:
    text = EDITORIAL_TAG_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def write_package(scenes: list[Scene], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    (output_dir / "vo_script.txt").write_text(
        "\n".join(clean_recording_line(scene.voiceover) for scene in scenes) + "\n",
        encoding="utf-8",
    )

    srt_blocks = [
        f"{index}\n{format_srt_time(scene.start)} --> "
        f"{format_srt_time(scene.end)}\n{clean_caption(scene.voiceover)}"
        for index, scene in enumerate(scenes, start=1)
    ]
    (output_dir / "captions.srt").write_text(
        "\n\n".join(srt_blocks) + "\n", encoding="utf-8"
    )

    with (output_dir / "marcus_markers.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            (
                "Timecode",
                "Marcus_Marker",
                "Visual_Type",
                "Motion_Cue",
                "Map_Cue",
                "visual_tier",
                "SFX_Cue",
            )
        )
        writer.writerows(
            (
                scene.timecode,
                scene.marker,
                scene.visual_type,
                scene.motion,
                scene.map_cue,
                scene.visual_tier,
                scene.sfx_cue,
            )
            for scene in scenes
        )

    prompt_lines = []
    for index, scene in enumerate(scenes, start=1):
        prompt = scene.prompt.strip()
        if STYLE_ANCHOR.lower() not in prompt.lower():
            prompt = f"{prompt.rstrip('. ')}. {STYLE_ANCHOR}"
        prompt_lines.append(f"{index:03}. {prompt}")
    (output_dir / "image_prompts.txt").write_text(
        "\n".join(prompt_lines) + "\n", encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        scenes = load_scenes(args.source)
        write_package(scenes, args.output_dir)
    except (OSError, PackageError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"Generated package for {len(scenes)} scenes in {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
