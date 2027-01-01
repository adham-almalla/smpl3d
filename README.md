<p align="center"><img src="docs/icon.png" width="112" alt="Smpl3D icon"></p>

<h1 align="center">Smpl3D for SolidCraft</h1>

<p align="center">A plugin that makes it easier to move from Shapr3D to <a href="https://github.com/tangency-labs/solidcraft">SolidCraft</a>.</p>

<p align="center"><a href="docs/before-after.mp4"><img src="docs/before-after.gif" width="860" alt="SolidCraft before and after installing the plugin"></a></p>

<p align="center"><a href="docs/before-after.mp4">Watch the full video</a> · <a href="https://github.com/adham-almalla/smpl3d/releases/latest">Download</a></p>

## What you get

- **One ribbon with the everyday tools.** Sketch, model, transform, combine and colour, without switching tabs.
- **Simple forms with a live preview.** Pick, set a number, run.
- **A quieter look.** Line icons, and dark and light themes.
- **A normal SolidCraft design.** Every modelling step is an ordinary SolidCraft feature, so you can edit it later and share the file with people who don't have the plugin.

## Why a plugin

Smpl3D used to be a separate Mac app, a fork of SolidCraft. A fork falls behind, and it splits people up. As a plugin it sits on top of the SolidCraft you already have: you keep getting SolidCraft's own updates, and you stay in the same community, with the same files and the same bug fixes as everyone else.

## Install

1. Download `smpl3d-1.0.0.zip` from [Releases](https://github.com/adham-almalla/smpl3d/releases/latest). Don't unzip it.
2. In SolidCraft, open **Preferences › Plugins › Install plugin…** and choose the file.
3. Click the **Workspace** menu at the top left and pick **Smpl3D**.
4. In **Preferences › Appearance**, pick **Smpl3D Dark** or **Smpl3D Light**.

SolidCraft offers new versions of the plugin on its card in Preferences › Plugins. To go back, pick the Design workspace, or remove the plugin there.

Tested with SolidCraft 0.78 and 0.79 on a Mac.

## Coming from Shapr3D

These are SolidCraft's own settings and keys. The plugin can't change them for you, but they help:

| You want | In SolidCraft |
|---|---|
| Right-drag to orbit, Command + right-drag to pan | Preferences › Navigation › mouse mapping **Onshape (Right-drag orbit)** |
| Tools to appear when you select something | Turn on **Quick menu after a selection** |
| Pull a face with an arrow | Select the face, press `E` |
| Move a body with arrows | Select the body, press `M` |

## What it can't do

The plugin's own buttons open forms, not drag arrows. A plugin can't yet start SolidCraft's drag tools or change how the mouse works. Use `E` and `M` above for those.

## Build it

You need Rust and Python 3. `./build.sh` makes `smpl3d.zip`. `./build.sh test` also checks it with SolidCraft's own plugin tests. The tool list is in `make.py`.

## The old app

The standalone Mac app is no longer developed. Its code is in the [`app` branch](https://github.com/adham-almalla/smpl3d/tree/app), and its last version is [0.30.1](https://github.com/adham-almalla/smpl3d/releases/tag/v0.30.1).

## Licence and credits

MIT or Apache 2.0, your choice. `wit/plugin.wit` is SolidCraft's plugin interface, © SolidCraft contributors, under the same licences. The icons are drawn for Smpl3D.

Smpl3D is an independent project. It is not affiliated with or endorsed by SolidCraft, Tangency Labs or Shapr3D. Their names belong to their owners.
