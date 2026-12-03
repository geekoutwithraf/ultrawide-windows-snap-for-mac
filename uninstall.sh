#!/bin/bash
# Removes the helper and puts Rectangle's previous snap setting back.
set -euo pipefail
APP="$HOME/Library/Application Support/ultrawide-snap-mac"
LABEL=com.ultrawide-snap-mac.helper
RECT=com.knollsoft.Rectangle
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
if [ -f "$APP/snap-areas.backup" ]; then
  osascript -e 'tell application "Rectangle" to quit' >/dev/null 2>&1 || true
  sleep 2
  if [ -s "$APP/snap-areas.backup" ]; then
    defaults write "$RECT" landscapeSnapAreas -string "$(cat "$APP/snap-areas.backup")"
  else
    defaults delete "$RECT" landscapeSnapAreas 2>/dev/null || true
  fi
  open -a Rectangle || true
fi
rm -rf "$APP"
echo "Removed. You can also turn off Python under Privacy & Security > Accessibility."
