#!/bin/bash
# Start a second, separate copy of Smpl3D from the latest release build, in the background (it
# never comes to the front), with its own settings and projects folder and a control port, for
# checking a change without touching the installed app. Extra arguments go to the app.
#   EXTRA_ENV="--env NAME=value" ./preview.sh
W="${SMPL3D_PREVIEW_DIR:-$HOME/Library/Caches/Smpl3DPreview}"
HERE="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$(cd "$HERE/../.." && pwd)"
mkdir -p "$W/ctl" "$W/settings" "$W/proj"
pkill -f "Smpl3DPreview.app"; sleep 1
if [ ! -d "$W/Smpl3DPreview.app" ]; then
  cp -R /Applications/Smpl3D.app "$W/Smpl3DPreview.app"
  /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier com.adham.smpl3d.preview" "$W/Smpl3DPreview.app/Contents/Info.plist"
  /usr/libexec/PlistBuddy -c "Set :CFBundleName Smpl3DPreview" "$W/Smpl3DPreview.app/Contents/Info.plist"
fi
[ -f "$W/settings/app.ron" ] || cp "$HOME/Library/Application Support/Smpl3D/app.ron" "$W/settings/app.ron" 2>/dev/null
sed -e 's/fullscreen:true/fullscreen:false/' -i '' "$W/settings/app.ron" 2>/dev/null
cp "$APP_DIR/target/release/smpl3d" "$W/Smpl3DPreview.app/Contents/MacOS/Smpl3D"
codesign --force --deep -s - "$W/Smpl3DPreview.app" >/dev/null 2>&1
open -n -g "$W/Smpl3DPreview.app" --env SMPL3D_SETTINGS_DIR="$W/settings" --env SMPL3D_CONTROL_DIR="$W/ctl" --env SMPL3D_PROJECTS="$W/proj" $EXTRA_ENV --args --control 47901 "$@"
sleep 6
