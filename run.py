#!/usr/bin/env python3
"""Pick an animation from a menu and run it.

    python run.py                    # menu
    python run.py 4                  # run number 4 directly
    python run.py 4 --video out.mp4  # extra options go to the animation
"""
import importlib.util
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent


def main():
    projects = sorted(p for p in ROOT.glob("*/*/*.py"))
    missing = [m for m in ("numpy", "moderngl", "pygame") if not importlib.util.find_spec(m)]
    if missing:
        raise SystemExit(f"Missing: {', '.join(missing)}\nRun: python -m pip install -r requirements.txt")

    args = sys.argv[1:]
    if not args:
        print("\nPY-Animation\n")
        for n, path in enumerate(projects, 1):
            print(f"  {n}. {path.parent.name.replace('-', ' ').title()}")
        args = [input("\nType a number and press Enter: ").strip()]

    if not (args[0].isdigit() and 1 <= int(args[0]) <= len(projects)):
        raise SystemExit(f"Choose a number from 1 to {len(projects)}.")
    script = projects[int(args[0]) - 1]
    print(f"Starting {script.parent.name} (the first frame can take a few seconds)...")
    raise SystemExit(subprocess.call([sys.executable, str(script), *args[1:]], cwd=script.parent))


if __name__ == "__main__":
    main()
