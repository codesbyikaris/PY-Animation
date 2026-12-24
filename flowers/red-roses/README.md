# Red Roses

Two sparks weave a bouquet of red roses, the largest one beats twice, and it burns back into two sparks. A 14.8 s seamless loop in 3D pixel art.

<p align="center"><img src="docs/preview.png" width="360" alt="A frame from Red Roses"></p>

## Run it

Install the [requirements](../../README.md#installation) first. These commands need OpenGL 4.3 or newer. Run them from this folder.

```bash
python red_roses.py                          # live preview (Space restarts, Esc quits)
python red_roses.py --video red_roses.mp4       # export one loop (needs FFmpeg)
python red_roses.py --snap 2,6,11            # save still frames
```

## Where to change things

| What | Where in `red_roses.py` |
|---|---|
| Rose colors | the `M_ROSE` palette in `MESH_FS` |
| Flower placement and size | `Bouquet.compose()` |
| Camera moves | `Camera.KEYS` |
| Timing | the `T_*` constants and `BPM` |

## License

All rights reserved. See [LICENSE](../../LICENSE).
