# Kintsugi Heart

A glass heart swings on a red thread, falls and shatters, and a stream of molten gold draws every shard home. Kintsugi is the Japanese art of mending pottery with gold. A 16 s seamless loop in 3D pixel art.

<p align="center"><img src="docs/preview.png" width="360" alt="A frame from Kintsugi Heart"></p>

## Run it

Install the [requirements](../../README.md#installation) first. These commands need OpenGL 3.3 or newer. Run them from this folder.

```bash
python kintsugi_heart.py                          # live preview (Space restarts, Esc quits)
python kintsugi_heart.py --video kintsugi_heart.mp4       # export one loop (needs FFmpeg)
python kintsugi_heart.py --snap 2,6,11            # save still frames
```

You can also set the size and number of pieces without editing the file. Shard count shows once the heart breaks, at about 3.5 s.

```bash
python kintsugi_heart.py --size 0.8 --shards 10 --seed 11
```

## Where to change things

| What | Where in `kintsugi_heart.py` |
|---|---|
| Colors, shards, size, swing, break, timing | the **SETTINGS** block at the top |
| Camera moves | `Story.camera()` |
| Room and window | `ROOM_FS` and `windowAt()` |

## License

All rights reserved. See [LICENSE](../../LICENSE).
