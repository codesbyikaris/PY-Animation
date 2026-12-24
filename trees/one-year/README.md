# One Year

A whole year passes over one tree on a floating island. Snow melts, blossom opens, the canopy turns green and then gold, a gust strips it, and the last leaf brings the frost back.

A 20 s seamless loop in 3D pixel art, made with Python, NumPy and GLSL.

<p align="center"><img src="docs/preview.png" width="360" alt="A blossoming tree on a floating island"></p>

## Run it

Install the [requirements](../../README.md) first. Needs OpenGL 3.3 or newer. Run these from this folder.

```bash
python one_year.py                          # live preview (Space restarts, Esc quits)
python one_year.py --seed 11                # grow a different tree
python one_year.py --video one_year.mp4     # export one year (needs FFmpeg)
python one_year.py --snap 1,7.8,10,15       # save still frames
```

## Settings

Edit the block at the top of `one_year.py`, save, and run it again.

| Setting | What changes |
|---|---|
| `YEAR_SECONDS` | Length of the loop, and so of each season |
| `SEED` | Tree shape |
| `LEAVES` | How full the canopy is |
| `BLOSSOM_COLOR`, `SUMMER_COLOR`, `AUTUMN_COLORS` | Canopy colors |
| `CAMERA_TURNS` | How often the camera circles the island |

## How it works

- **Tree:** branches are grown by a small recursive function and built as 3D tubes.
- **Seasons:** each leaf's bud, color and fall are worked out in the shader from the time and its distance along the tree.
- **Light:** the sun casts real shadows, and sky and light colors blend through the day.

## License

All rights reserved. See [LICENSE](../../LICENSE).
