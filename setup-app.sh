#!/bin/sh
# Starts the dashboard at login and puts Octavian.app in ~/Applications. Safe to run again, for example after a change to app/.
# To undo: launchctl bootout gui/$(id -u)/ai.octavian.dashboard, then delete the .plist below and ~/Applications/Octavian.app.
set -e
here="$(cd "$(dirname "$0")" && pwd)"; id=ai.octavian.dashboard
plist="$HOME/Library/LaunchAgents/$id.plist"; app="$HOME/Applications/Octavian.app"; work="$(mktemp -d)"

# The app
mkdir -p "$work/Octavian.app/Contents/MacOS" "$work/Octavian.app/Contents/Resources" "$work/icon.iconset" "$HOME/Applications"
for s in 16 32 128 256 512; do
  [ $s -le 32 ] && from=icon-small || from=icon      # fewer and thicker threads for the small ones
  sips -z $s $s "$here/app/$from.png" --out "$work/icon.iconset/icon_${s}x$s.png" >/dev/null
  sips -z $((s * 2)) $((s * 2)) "$here/app/$from.png" --out "$work/icon.iconset/icon_${s}x$s@2x.png" >/dev/null
done
iconutil -c icns "$work/icon.iconset" -o "$work/Octavian.app/Contents/Resources/icon.icns"
swiftc -O -swift-version 5 "$here/app/main.swift" "$here/app/Screen.swift" -o "$work/Octavian.app/Contents/MacOS/Octavian"
cat > "$work/Octavian.app/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleIdentifier</key><string>ai.octavian.app</string>
  <key>CFBundleName</key><string>Octavian</string>
  <key>CFBundleExecutable</key><string>Octavian</string>
  <key>CFBundleIconFile</key><string>icon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>LSMinimumSystemVersion</key><string>14.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSMicrophoneUsageDescription</key><string>So you can talk to Octavian. The sound stays on this Mac.</string>
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
P
# With a real signature macOS remembers what you allowed him (screen, microphone) after a rebuild. Without one it asks again each time.
as="$(security find-identity -v -p codesigning | awk '/"Apple Development/ { print $2; exit }')"
codesign --force --sign "${as:--}" "$work/Octavian.app" 2>/dev/null || codesign --force --sign - "$work/Octavian.app"
running=; if pkill -x -U "$(id -u)" Octavian; then running=1; sleep 1; fi      # the old app would go on with the old bar
who() { codesign -d -r- "$1" 2>/dev/null | sed 's/^# //'; }      # macOS ties a permission to this. With another signature the old switch still shows "on", but it no longer counts
if [ -d "$app" ] && [ "$(who "$app")" != "$(who "$work/Octavian.app")" ]; then for p in ScreenCapture Microphone; do tccutil reset $p ai.octavian.app >/dev/null 2>&1 || true; done; echo "Please allow the screen and the microphone once more."; fi
rm -rf "$app"; mv "$work/Octavian.app" "$app"
touch "$app"; /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$app"      # so macOS notices a new icon

# The server, at login and again if it ever stops
cat > "$plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$id</string>
  <key>ProgramArguments</key><array><string>$here/dashboard/start</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>ProcessType</key><string>Interactive</string>
  <key>StandardOutPath</key><string>$HOME/.octavian/dashboard.log</string>
  <key>StandardErrorPath</key><string>$HOME/.octavian/dashboard.log</string>
</dict></plist>
P
launchctl bootout "gui/$(id -u)/$id" 2>/dev/null || true
for i in 1 2 3 4 5 6 7 8; do launchctl bootstrap "gui/$(id -u)" "$plist" 2>/dev/null && break; sleep 1; done
for i in $(seq 40); do curl -sf -o /dev/null http://127.0.0.1:8420/ && { [ -z "$running" ] || open "$app"; echo "Octavian is ready: $app"; exit 0; }; sleep 0.5; done
echo "The dashboard did not start. See ~/.octavian/dashboard.log"; exit 1
