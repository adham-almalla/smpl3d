#!/bin/bash
# A separate SolidCraft in the background, with its own home folder, for trying the plugin.
W="$HOME/Library/Caches/Smpl3DPluginTest"; mkdir -p "$W/home/Library/Application Support" "$W/ctl" "$W/set" "$W/rec"
pkill -f "Smpl3DPluginTest/SolidCraftTest.app"; sleep 1
if [ ! -d "$W/SolidCraftTest.app" ]; then
  cp -R /Applications/SolidCraft.app "$W/SolidCraftTest.app"
  /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier smpl3d.plugintest" "$W/SolidCraftTest.app/Contents/Info.plist"
  codesign --force --deep -s - "$W/SolidCraftTest.app" >/dev/null 2>&1
fi
open -n -g "$W/SolidCraftTest.app" --env HOME="$W/home" --env CFFIXED_USER_HOME="$W/home" --env SOLIDCRAFT_SETTINGS_DIR="$W/set" --env SOLIDCRAFT_RECOVERY_DIR="$W/rec" --env SOLIDCRAFT_CONTROL_DIR="$W/ctl" --args --control 47921
