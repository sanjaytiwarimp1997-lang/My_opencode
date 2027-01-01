# Silent 00:00–01:00 layout preview

This preview covers scenes 001–012 only and has no narration audio. The placeholder generator creates 12 labeled 1920×1080 PNG slates as `images/001.png` through `images/012.png`; each shows its scene number, Marcus marker, timecode, and `[VERIFY]` where the marker row calls for it. These are layout cards, not documentary artwork.

## Timeline

- Runtime: 60 seconds, 1920×1080, 30 fps.
- Each still is displayed for exactly five seconds; `silent_images.ffconcat` lists the 12 slots and repeats the final still for FFmpeg's concat demuxer.
- `captions.srt` is a clean subtitle track with the exact 00:00–01:00 timing. It is embedded as a selectable subtitle stream, not burned into the image.
- No VO or other audio is mapped.
- `image_prompts.txt` contains the scene-matched 2D prompts; `marcus_markers.csv` contains the corresponding visual and map cues.
- Marker rows include `visual_tier` (`ARCHIVE_CLIP`, `RESEARCH_NEEDED`, or `RECREATION_2D`) and `SFX_Cue`. SFX entries are manual CapCut suggestions only; Python does not download assets or duck audio.
- The default image treatment is static. `--motion kenburns` is an optional slow still-image zoom; default `--motion off` preserves the source frame.

## Render commands

Run from the repository root:

```sh
python scripts/generate_preview_placeholders.py
python scripts/auto_assemble.py --silent-preview
```

The 12 labeled placeholder PNGs and a silent 60-second `silent_preview.mp4` are generated in this folder. The MP4 is 1920×1080 with a selectable Hindi subtitle stream and no audio stream. Replace the placeholder PNGs with generated artwork and rerun the same commands to review the intended visual layout before recording final voiceover.
