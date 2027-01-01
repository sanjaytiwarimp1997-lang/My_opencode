#!/usr/bin/env python3
"""Assemble numbered 2D scene images, recorded narration, and captions with FFmpeg."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKAGE = ROOT / "output" / "1971_meghna"
SCENE_COUNT = 180
FPS = 30
WIDTH = 1920
HEIGHT = 1080
SRT_TIME_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*"
    r"(?P<end>\d{2}:\d{2}:\d{2}[,.]\d{3})"
)


class AssemblyError(ValueError):
    """Raised when source media or timing is invalid."""


@dataclass(frozen=True)
class Cue:
    start: float
    end: float


def parse_srt_time(value: str) -> float:
    hours, minutes, remainder = value.replace(",", ".").split(":")
    seconds, milliseconds = remainder.split(".")
    return (
        int(hours) * 3600
        + int(minutes) * 60
        + int(seconds)
        + int(milliseconds) / 1000
    )


def read_cues(path: Path, expected_count: int = SCENE_COUNT) -> list[Cue]:
    if not path.is_file():
        raise AssemblyError(f"Captions file not found: {path}")
    text = path.read_text(encoding="utf-8-sig")
    cues = []
    for match in SRT_TIME_RE.finditer(text):
        start = parse_srt_time(match.group("start"))
        end = parse_srt_time(match.group("end"))
        if end <= start:
            raise AssemblyError("Every SRT cue must end after it starts.")
        cues.append(Cue(start, end))
    if len(cues) != expected_count:
        raise AssemblyError(
            f"Expected {expected_count} SRT cues, one per scene; found {len(cues)}."
        )
    if abs(cues[0].start) > 0.001:
        raise AssemblyError("The first SRT cue must begin at 00:00:00,000.")
    for previous, current in zip(cues, cues[1:]):
        if current.start <= previous.start:
            raise AssemblyError("SRT cue start times must be strictly increasing.")
    return cues


def image_path(images_dir: Path, index: int) -> Path:
    return images_dir / f"{index:03}.png"


def find_images(images_dir: Path, expected_count: int = SCENE_COUNT) -> list[Path]:
    if not images_dir.is_dir():
        raise AssemblyError(f"Images directory not found: {images_dir}")
    images = [image_path(images_dir, index) for index in range(1, expected_count + 1)]
    missing = [path.name for path in images if not path.is_file()]
    if missing:
        sample = ", ".join(missing[:8])
        more = " ..." if len(missing) > 8 else ""
        raise AssemblyError(f"Missing numbered scene images: {sample}{more}")
    return images


def probe_duration(ffprobe: str, audio_path: Path) -> float:
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        duration = float(result.stdout.strip())
    except ValueError as error:
        raise AssemblyError(f"Could not read audio duration: {audio_path}") from error
    if duration <= 0:
        raise AssemblyError("Voiceover duration must be greater than zero.")
    return duration


def ffconcat_quote(path: Path) -> str:
    # The concat demuxer's single-quoted strings escape apostrophes with shell-like syntax.
    return "'" + str(path.resolve()).replace("'", "'\\''") + "'"


def write_concat_file(path: Path, images: list[Path], cues: list[Cue], duration: float) -> None:
    lines = ["ffconcat version 1.0"]
    for index, image in enumerate(images):
        if index + 1 < len(cues):
            scene_duration = cues[index + 1].start - cues[index].start
        else:
            scene_duration = max(
                cues[index].end - cues[index].start,
                duration - cues[index].start,
            )
        if scene_duration <= 0:
            raise AssemblyError(f"Invalid visual duration for scene {index + 1:03}.")
        lines.extend(
            (f"file {ffconcat_quote(image)}", f"duration {scene_duration:.3f}")
        )
    # Repeat the last image so the concat demuxer honors its declared duration.
    lines.append(f"file {ffconcat_quote(images[-1])}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def video_filter(cues: list[Cue], motion: str) -> str:
    filters = [
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase",
        f"crop={WIDTH}:{HEIGHT}",
        f"fps={FPS}",
    ]
    if motion == "kenburns":
        for index, cue in enumerate(cues):
            if abs((cue.end - cue.start) - 5.0) > 0.001:
                raise AssemblyError(
                    "--motion kenburns requires exact five-second scene cues."
                )
            if index and abs(cue.start - cues[index - 1].end) > 0.001:
                raise AssemblyError(
                    "--motion kenburns requires contiguous five-second scene cues."
                )
        filters.append(
            "zoompan=z='1+0.08*mod(on,150)/149':"
            "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d=1:s={WIDTH}x{HEIGHT}:fps={FPS}"
        )
    elif motion != "off":
        raise AssemblyError(f"Unsupported motion mode: {motion}")
    filters.append("format=yuv420p")
    return ",".join(filters)


def assemble(
    voiceover: Path | None,
    captions: Path,
    images_dir: Path,
    output: Path,
    ffmpeg: str,
    ffprobe: str,
    video_audio: Path | None = None,
    silent: bool = False,
    scene_count: int = SCENE_COUNT,
    motion: str = "off",
    duration_limit: float | None = None,
) -> None:
    if duration_limit is not None and duration_limit <= 0:
        raise AssemblyError("--duration must be greater than zero.")
    if silent and (voiceover is not None or video_audio is not None):
        raise AssemblyError("Silent preview cannot be combined with an audio source.")
    if voiceover is not None and video_audio is not None:
        raise AssemblyError("Choose either --voiceover or --video-audio, not both.")
    if silent:
        audio_input = None
    elif video_audio is not None:
        if video_audio.suffix.lower() != ".mp4":
            raise AssemblyError("--video-audio must point to an .mp4 file.")
        if not video_audio.is_file():
            raise AssemblyError(f"Video file not found: {video_audio}")
        audio_input = None
    elif voiceover is None or not voiceover.is_file():
        raise AssemblyError(f"Voiceover file not found: {voiceover}")
    else:
        audio_input = voiceover

    cues = read_cues(captions, expected_count=scene_count)
    images = find_images(images_dir, expected_count=scene_count)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="doc-assemble-") as temp_dir:
        if video_audio is not None:
            audio_input = Path(temp_dir) / "extracted_audio.wav"
            extraction_command = [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(video_audio),
                "-map",
                "0:a:0",
                "-vn",
            ]
            if duration_limit is not None:
                extraction_command.extend(("-t", f"{duration_limit:.3f}"))
            extraction_command.extend(
                (
                    "-ac",
                    "2",
                    "-ar",
                    "48000",
                    "-c:a",
                    "pcm_s16le",
                    str(audio_input),
                )
            )
            subprocess.run(extraction_command, check=True)

        visual_end = cues[-1].end
        total_duration = visual_end
        if audio_input is not None:
            total_duration = max(probe_duration(ffprobe, audio_input), visual_end)
        if duration_limit is not None:
            if duration_limit + 0.001 < visual_end:
                raise AssemblyError(
                    "--duration cannot be shorter than the selected scene timeline."
                )
            total_duration = min(total_duration, duration_limit)
        concat_path = Path(temp_dir) / "scenes.ffconcat"
        write_concat_file(concat_path, images, cues, total_duration)
        command = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
        ]
        if audio_input is not None:
            command.extend(("-i", str(audio_input)))
            captions_input_index = 2
        else:
            command.append("-an")
            captions_input_index = 1
        command.extend(("-i", str(captions), "-map", "0:v:0"))
        if audio_input is not None:
            command.extend(("-map", "1:a:0"))
        command.extend(
            (
                "-map",
                f"{captions_input_index}:s:0",
                "-vf",
                video_filter(cues, motion),
                "-t",
                f"{total_duration:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "20",
                "-c:s",
                "mov_text",
                "-metadata:s:s:0",
                "language=hin",
                "-movflags",
                "+faststart",
            )
        )
        if audio_input is not None:
            command.extend(("-af", "apad", "-c:a", "aac", "-b:a", "192k"))
        command.append(str(output))
        subprocess.run(command, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    audio_source = parser.add_mutually_exclusive_group()
    audio_source.add_argument(
        "--voiceover",
        type=Path,
        help="Recorded narration audio (MP3 supported; default: output/1971_meghna/vo.mp3).",
    )
    audio_source.add_argument(
        "--video-audio",
        type=Path,
        help="Extract the first audio stream from an MP4 with FFmpeg.",
    )
    parser.add_argument(
        "--silent-preview",
        action="store_true",
        help="Render the 12-scene 00:00-01:00 preview with no audio.",
    )
    parser.add_argument(
        "--motion",
        choices=("off", "kenburns"),
        default="off",
        help="Optional still-image motion; default is off.",
    )
    parser.add_argument(
        "--scene-count",
        type=int,
        default=SCENE_COUNT,
        help="Number of numbered images and SRT cues to assemble (default: 180).",
    )
    parser.add_argument(
        "--duration",
        type=float,
        help="Optional output-duration cap in seconds.",
    )
    parser.add_argument("--captions", type=Path)
    parser.add_argument("--images-dir", type=Path)
    parser.add_argument(
        "--output", type=Path
    )
    parser.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or "ffmpeg")
    parser.add_argument("--ffprobe", default=shutil.which("ffprobe") or "ffprobe")
    args = parser.parse_args()

    if not shutil.which(args.ffmpeg):
        print("error: ffmpeg executable was not found; install FFmpeg or pass --ffmpeg.", file=sys.stderr)
        return 2
    if not args.silent_preview and not shutil.which(args.ffprobe):
        print("error: ffprobe executable was not found; install FFmpeg or pass --ffprobe.", file=sys.stderr)
        return 2

    try:
        preview_dir = DEFAULT_PACKAGE / "preview_00-01"
        captions = args.captions or (
            preview_dir / "captions.srt"
            if args.silent_preview
            else DEFAULT_PACKAGE / "captions.srt"
        )
        images_dir = args.images_dir or (
            preview_dir / "images" if args.silent_preview else DEFAULT_PACKAGE / "images"
        )
        output = args.output or (
            preview_dir / "silent_preview.mp4"
            if args.silent_preview
            else DEFAULT_PACKAGE / "rough_cut.mp4"
        )
        voiceover = args.voiceover
        if not args.silent_preview and voiceover is None and args.video_audio is None:
            voiceover = DEFAULT_PACKAGE / "vo.mp3"
        if args.silent_preview and (voiceover is not None or args.video_audio is not None):
            raise AssemblyError("--silent-preview cannot be combined with an audio source.")
        scene_count = 12 if args.silent_preview else args.scene_count
        if scene_count <= 0:
            raise AssemblyError("--scene-count must be greater than zero.")
        assemble(
            voiceover,
            captions,
            images_dir,
            output,
            args.ffmpeg,
            args.ffprobe,
            video_audio=args.video_audio,
            silent=args.silent_preview,
            scene_count=scene_count,
            motion=args.motion,
            duration_limit=args.duration,
        )
    except (OSError, subprocess.CalledProcessError, AssemblyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"Rendered 16:9 1080p rough cut: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
