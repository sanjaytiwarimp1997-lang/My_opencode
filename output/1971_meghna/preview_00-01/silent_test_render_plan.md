# Silent 00:00–01:00 layout preview

This preview covers scenes 001–012 only. It has no narration audio. Add 12 generated or placeholder stills as `images/001.png` through `images/012.png` beside this plan before rendering. Keep the 16:9 composition clear of the lower caption-safe area.

## Timeline

- Runtime: 60 seconds, 1920×1080, 30 fps.
- Each still is displayed for exactly five seconds; `silent_images.ffconcat` lists the 12 slots and repeats the final still for FFmpeg's concat demuxer.
- `captions.srt` is a clean subtitle track with the exact 00:00–01:00 timing. It is embedded as a selectable subtitle stream, not burned into the image.
- No VO or other audio is mapped.
- `image_prompts.txt` contains the scene-matched 2D prompts; `marcus_markers.csv` contains the corresponding visual and map cues.

## Render command

Run from the repository root after adding the 12 stills:

```sh
ffmpeg -hide_banner -y \
  -f concat -safe 0 -i output/1971_meghna/preview_00-01/silent_images.ffconcat \
  -i output/1971_meghna/preview_00-01/captions.srt \
  -map 0:v:0 -map 1:s:0 -an \
  -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p" \
  -t 60 -c:v libx264 -preset medium -crf 20 -c:s mov_text \
  -movflags +faststart \
  output/1971_meghna/preview_00-01/silent_preview.mp4
```

The MP4 is not rendered yet because the scene PNGs have not been generated. This plan intentionally uses dummy/silent timing so the visual layout and subtitle safe area can be reviewed before final voiceover.
