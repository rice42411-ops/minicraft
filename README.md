# MiniCraft 3D

A small Minecraft-inspired 3D sandbox game written in Python with Pygame.

## Features

- Procedurally generated block world
- Grass, dirt, stone, sand, water, trees and ores
- Mining, block placement and inventory
- Simple plank crafting
- Autonomous builder that constructs a small wooden house
- Keyboard, mouse and touch controls

## Run on desktop

```bash
python -m pip install -r requirements.txt
python main.py
```

## Build Android APK with GitHub Actions

1. Push this project to a GitHub repository.
2. Open the repository's **Actions** tab.
3. Select **Build Android APK** and click **Run workflow** (or push to `main`/`master`).
4. When the workflow finishes, open its run page and download the `MiniCraft-3D-APK` artifact.

The workflow uses Buildozer/python-for-android with the SDL2 bootstrap. It applies a small compatibility patch to the Pygame Android recipe based on a reported Android build issue. Android packaging is not guaranteed until the generated APK is installed and tested on a real device.

## Controls

- WASD: move
- Space: jump
- Arrow keys or drag: look around
- MINE / PLACE: mine or place the selected block
- CRAFT: turn one wood item into four planks

## Notes

This is an early prototype. The APK is intended for testing, not yet a Play Store release. The game currently uses fixed screen-coordinate touch controls, so some Android screen sizes may need UI adjustments.
