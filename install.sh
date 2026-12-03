#!/bin/bash
# Installs the helper, starts it at login, and hands Rectangle's landscape bottom edge over to it.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
APP="$HOME/Library/Application Support/ultrawide-snap-mac"
LABEL=com.ultrawide-snap-mac.helper
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
RECT=com.knollsoft.Rectangle

[ "$(uname)" = Darwin ] || { echo "macOS only."; exit 1; }
[ -d /Applications/Rectangle.app ] || { echo "Install Rectangle first: brew install --cask rectangle (then open it once)"; exit 1; }
command -v uv >/dev/null || command -v python3 >/dev/null || { echo "Python 3 is needed: brew install python"; exit 1; }

mkdir -p "$APP" "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
cp "$SRC/window_split.py" "$APP/"
if command -v uv >/dev/null; then
  cd "$APP"
  [ -f pyproject.toml ] || uv init -q --bare --name ultrawide-snap-mac --python-preference system
  UV_PROJECT_ENVIRONMENT=venv uv add -q --python-preference system -r "$SRC/requirements.txt"
else
  [ -x "$APP/venv/bin/python" ] || python3 -m venv "$APP/venv"
  "$APP/venv/bin/python" -m pip install -q -r "$SRC/requirements.txt"
fi

# Save the current snap setting once, so uninstall.sh can put it back.
if [ ! -f "$APP/snap-areas.backup" ]; then
  defaults read "$RECT" landscapeSnapAreas > "$APP/snap-areas.backup" 2>/dev/null || : > "$APP/snap-areas.backup"
fi
osascript -e 'tell application "Rectangle" to quit' >/dev/null 2>&1 || true
sleep 2
# top-left, top, top-right = left, middle, right third; left and right edges as in Rectangle; nothing on the bottom
defaults write "$RECT" landscapeSnapAreas -string '[1,{"action":20},2,{"compound":-4},3,{"action":24},4,{"compound":-2},5,{"compound":-3}]'
open -a Rectangle

cat > "$PLIST" <<XML
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$APP/venv/bin/python</string><string>$APP/window_split.py</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/ultrawide-snap-mac.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/ultrawide-snap-mac.log</string>
</dict></plist>
XML
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
sleep 1
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed. Allow Python (and Rectangle) in System Settings > Privacy & Security > Accessibility."
echo "Then restart the helper: launchctl kickstart -k gui/$(id -u)/$LABEL"
