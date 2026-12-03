# Ultrawide Windows-Style Snap for Mac

**Got an ultrawide monitor on a Mac and miss Windows snapping?** Drag a window to the top to fill the left, middle or right third. Drag one to the bottom and it shares that column with the window already there. Works alongside [Rectangle](https://rectangleapp.com).

*Not affiliated with Microsoft, Apple or Rectangle.*

## How it works

### 3 windows

Drag a window to the top left, top middle or top right. It fills that whole column.

![Three windows, each filling one column](images/three-windows.svg)

### 6 windows

Drag a window down to the bottom of any column. It takes the bottom half.

![Six windows, two in each column](images/six-windows.svg)

### Splitting a column

If a full-height window is already in that column, it shrinks to the top half so neither covers the other.

![Dragging a window to the bottom of a column splits that column in two](images/drag-to-split.svg)

You can mix them: one column split, the other two full. Portrait screens are left alone.

## Install

Needs macOS, Python 3 (or `uv`) and Rectangle (`brew install --cask rectangle`, then open it once).

```bash
git clone https://github.com/geekoutwithraf/ultrawide-windows-snap-for-mac.git
cd ultrawide-windows-snap-for-mac
./install.sh
```

1. Allow **Python** and **Rectangle** in System Settings > Privacy & Security > Accessibility.
2. Restart the helper: `launchctl kickstart -k gui/$(id -u)/com.ultrawide-snap-mac.helper`
3. Turn off macOS's own edge tiling in System Settings > Desktop & Dock, so the two don't compete.

**About the permission:** macOS grants Accessibility to the Python app, so other scripts run by that same Python may be able to control windows too. The helper itself makes no network connections.

**What the installer changes:** it replaces Rectangle's landscape snap areas and adds a login item. `./uninstall.sh` removes the helper and restores your previous snap areas.

## Adjust

`BOTTOM` near the top of `window_split.py` is the height of the bottom snap area, in points (240 by default). Change it and run `./install.sh` again.

## Use with Claude Code

Clone the repo into `~/.claude/skills/ultrawide-snap-mac` and ask Claude to install, adjust, fix or remove it.

## Known limits

- After a Python upgrade, macOS may ask for the Accessibility permission again.
- Closing the bottom window doesn't re-expand the top one. Drag it to the top again.
- A window dragged away from a bottom half may keep its half-height size.
- Some apps refuse to shrink to half height.
- Tested on one Mac with a 3440x1440 display.

Log: `~/Library/Logs/ultrawide-snap-mac.log`
