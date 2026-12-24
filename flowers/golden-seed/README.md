# Golden Seed

Two sparks weave three sunflowers, seed by seed, which unwind into a golden whirl. Seed `i` sits at angle `i × 137.5°` (the golden angle) and radius proportional to `√i`. A 14.8 s seamless loop in 3D pixel art.

<p align="center"><img src="docs/preview.png" width="360" alt="A frame from Golden Seed"></p>

## Run it

Install the [requirements](../../README.md#installation) first. These commands need OpenGL 4.3 or newer. Run them from this folder.

```bash
python golden_seed.py                          # live preview (Space restarts, Esc quits)
python golden_seed.py --video golden_seed.mp4       # export one loop (needs FFmpeg)
python golden_seed.py --snap 2,6,11            # save still frames
```

## Where to change things

| What | Where in `golden_seed.py` |
|---|---|
| Flower size and seed count | `Bouquet.compose()` |
| Petal rings and seed spiral | `Bouquet.sunflower()` |
| Ending whirl | `leaveAt()` and `whirl()` |
| Camera moves | `Camera.KEYS` |

## License

All rights reserved. See [LICENSE](../../LICENSE).
