# Moon Lily

Fireflies gather into a moonlit bouquet of lilies and roses in a glass vase, then it sheds its petals. A 14.8 s seamless loop in 3D pixel art.

<p align="center"><img src="docs/preview.png" width="360" alt="A frame from Moon Lily"></p>

## Run it

Install the [requirements](../../README.md#installation) first. These commands need OpenGL 4.3 or newer. Run them from this folder.

```bash
python moon_lily.py                          # live preview (Space restarts, Esc quits)
python moon_lily.py --video moon_lily.mp4       # export one loop (needs FFmpeg)
python moon_lily.py --snap 2,6,11            # save still frames
```

## Where to change things

| What | Where in `moon_lily.py` |
|---|---|
| Moonlight colors | `moon()` in the final shader |
| Flower placement and size | `Bouquet.compose()` |
| Falling petals | `fallAt()` and `fallen()` |
| Camera moves | `Camera.KEYS` |

## License

All rights reserved. See [LICENSE](../../LICENSE).
