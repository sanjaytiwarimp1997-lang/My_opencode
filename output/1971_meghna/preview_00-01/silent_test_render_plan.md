# Silent 00:00–01:00 layout preview

This preview covers scenes 001–012 only and has no narration audio. `generate_preview_images.py` reads the scene image prompts and marker CSV to draw original, scene-specific 1920×1080 vector illustrations as `images/001.png` through `images/012.png`. These are editorial recreations, not archival footage or authoritative historical maps.

## Timeline

- Runtime: 60 seconds, 1920×1080, 30 fps.
- Each still is displayed for exactly five seconds; `silent_images.ffconcat` lists the 12 slots and repeats the final still for FFmpeg's concat demuxer.
- `captions.srt` is a clean subtitle track with the exact 00:00–01:00 timing. It is embedded as a selectable subtitle stream, not burned into the image.
- No VO or other audio is mapped.
- `image_prompts.txt` contains the scene-matched 2D prompts; `marcus_markers.csv` contains the corresponding visual and map cues.
- Marker rows include `visual_tier` (`ARCHIVE_CLIP`, `RESEARCH_NEEDED`, or `RECREATION_2D`) and `SFX_Cue`. SFX entries are manual CapCut suggestions only; Python does not download assets or duck audio.
- The default image treatment is static. `--motion kenburns` is an optional slow still-image zoom; default `--motion off` preserves the source frame.

## Render commands

Regenerate the original 2D illustrations and the silent preview from the repository root:

```sh
python scripts/generate_preview_images.py
python scripts/auto_assemble.py --silent-preview
```

The images use schematic maps where needed and include `[VERIFY]` markers for unverified map cues. The existing `silent_preview.mp4` remains the earlier placeholder-card reference; the real-illustration, CapCut-synced render is output separately as `sync_test_capcut.mp4`. The silent preview has a selectable Hindi subtitle stream and no audio stream.
