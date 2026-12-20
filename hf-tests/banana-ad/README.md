# Banana Beach Club: concept ad (Cinetic Studio)

**Output:** `../banana_beach_club_ad.mp4`, 16.8 s, 1920x1080, 60 fps, H.264 Rec.709 + AAC 48 kHz, about -14 LUFS.
**Brand:** fictional ("Banana Beach Club" is a concept name, not a real brand).

## Sources
- Image: `../banana_zimage_turbo_1280x720.png` (mcp-tools/Z-Image-Turbo)
- Motion: `../banana_ltx2_turbo.mp4` (alexnasa/ltx-2-TURBO), using only 0 to 2.28 s (before the glasses melt at the end)
- Music and sound effects: synthesised entirely in `score.py`. No samples, no downloads, no licences to clear.
- Font: Inter (SIL OFL).

## Edit (100 BPM, 1 bar = 2.4 s)
| Time | Shot | Text |
|---|---|---|
| 0.0–2.4 | Moving deck-chair stripes, sun rises | Too hot? |
| 2.4 | Stripes swap columns into the image (fx.bands) | |
| 2.4–4.8 | Slow pull-back to the clip's first frame exactly | Slow down. |
| 4.8–7.2 | LTX clip: hand comes up, glasses lift, wink (bell at 6.9) | Lift your shades. |
| 7.2–10.8 | Seam opens (fx.split), then close-ups changing as stripe rows | Sun. Sea. Peel. |
| 10.8–13.8 | Resolution cut (fx.coarse_cut) to freeze on the wink | Banana Beach Club |
| 13.8–16.8 | Stripes close, end card, still for the last ~1.4 s | BANANA BEACH CLUB / Ripe for summer. |

## Rebuild
```sh
python -m pip install numpy scipy skia-python uharfbuzz opencv-python-headless   # + libegl1 on Linux
python score.py                                  # -> score.wav
python film.py --out picture.mp4                 # silent picture, about 1 min on 4 cores
ffmpeg -i picture.mp4 -i score.wav -map 0:v -map 1:a -c:v copy \
  -af "loudnorm=I=-14.5:TP=-2:LRA=11,alimiter=limit=0.8:level=false" \
  -c:a aac -b:a 192k -movflags +faststart ../banana_beach_club_ad.mp4
```
`film.py --still 5.0 --out f.png` renders a single frame for checking.
film.py imports `fx.py` from the Cinetic Studio skill (`~/.claude/skills/cinetic-studio/scripts`).

## Limits
- The image is upscaled from 1280x720, so the close-ups (Sun/Sea/Peel) are soft.
- The LTX footage is 24 fps, played at 60 fps with blending between frames.
- The sound was checked by meters only (loudness and peak), not by listening.
