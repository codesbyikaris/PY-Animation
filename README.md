# 🐍 PY-Animation

This is my collection of looping 3D pixel-art animations, built entirely with code. No image files, no 3D models: just Python, a few shaders and imagination.

📸 Follow [@codesbyikaris](https://www.instagram.com/codesbyikaris/) for new animations.

## ✨ Gallery

| Red Roses | Moon Lily | Golden Seed | Kintsugi Heart | One Year|
|:---:|:---:|:---:|:---:|:---:|
| [<img src="flowers/red-roses/docs/preview.png" width="200" alt="Red Roses">](flowers/red-roses) | [<img src="flowers/moon-lily/docs/preview.png" width="200" alt="Moon Lily">](flowers/moon-lily) | [<img src="flowers/golden-seed/docs/preview.png" width="200" alt="Golden Seed">](flowers/golden-seed) | [<img src="love/kintsugi-heart/docs/preview.png" width="200" alt="Kintsugi Heart">](love/kintsugi-heart) | [<img src="trees/one-year/docs/preview.png" width="200" alt="One Year">](trees/one-year) |

## 🚀 What's inside

- 🌹 **Red Roses:** two sparks weave a bouquet that burns and begins again.
- 🌙 **Moon Lily:** fireflies build a moonlit bouquet in a glass vase.
- 🌻 **Golden Seed:** sunflowers grow seed by seed, then unwind into a golden whirl.
- 💛 **Kintsugi Heart:** a glass heart shatters and is mended with molten gold.
- 🍂 **One Year:** One tree goes from bare to blossom, green and snow.

## 🛠️ Built with

Python · NumPy · ModernGL · GLSL · Pygame · FFmpeg

## ⚡ Quick start

You need [Python 3.9 or newer](https://www.python.org/downloads/) (on Windows, tick **Add Python to PATH** while installing) and [Git](https://git-scm.com/downloads).

```bash
git clone https://github.com/codesbyikaris/PY-Animation.git
cd PY-Animation
python -m pip install -r requirements.txt
python run.py
```

Choose a number from the menu. **Space** restarts the animation and **Esc** closes it.

## 🧰 Requirements

| Need | For | Notes |
|---|---|---|
| OpenGL 4.3+ | Red Roses, Moon Lily, Golden Seed | Not available on macOS |
| OpenGL 3.3+ | Kintsugi Heart, One Year | |
| NumPy, ModernGL, Pygame | All | Installed from `requirements.txt` |
| FFmpeg | Saving videos only | Windows: `winget install --id Gyan.FFmpeg -e` |

## 🎬 Save a video or picture

```bash
python run.py 1 --video my_video.mp4    # the file is saved in that project's folder
python run.py 1 --snap 2,6,11           # still frames at 2 s, 6 s and 11 s
```

Videos take a while to render. After installing FFmpeg, open a new terminal.

## 🔧 Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized | Reinstall Python with **Add Python to PATH** ticked |
| `No module named ...` | Run `python -m pip install -r requirements.txt` |
| `FileNotFoundError` or FFmpeg not found | Install FFmpeg, then open a new terminal |
| OpenGL or context error | Update your graphics driver |

## 💡 Make it yours

Open any project folder and change the colors, timing or shapes. Each README shows where to look.

## 📜 License and credit

All rights reserved. You are welcome to run, study and learn from the code, but please don't repost it or use it commercially without permission. The [LICENSE](LICENSE) has the full terms.

## ⭐ Support

If you enjoy these, give the repository a star and follow along for the next one.
