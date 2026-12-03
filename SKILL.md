---
name: ultrawide-snap-mac
description: Install, adjust, troubleshoot or remove three-column drag-to-snap on a Mac (Rectangle plus a small helper). Use when someone wants Windows-style window snapping, thirds or sixths on an ultrawide, or auto-splitting a column on macOS.
---

# ultrawide-snap-mac

Files are in this skill's folder. Read README.md for behaviour and limits.

- **Install:** tell the user it replaces Rectangle's landscape snap areas and adds a login item, and get their OK. Then run `./install.sh`. They must allow Python and Rectangle under Accessibility themselves. Afterwards run `launchctl kickstart -k gui/$(id -u)/com.ultrawide-snap-mac.helper`.
- **Taller or shorter bottom snap area:** change `BOTTOM` in `window_split.py`, then run `./install.sh` again.
- **Not snapping:** check `~/Library/Logs/ultrawide-snap-mac.log` for "No Accessibility permission", `pgrep -fl window_split.py`, and that Rectangle is running. Turn off macOS edge tiling.
- **Remove:** `./uninstall.sh`

Simulated drags move the user's pointer and can resize their real windows. Ask first, record window positions, and restore them afterwards.
