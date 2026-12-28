#!/bin/bash
# Starts the built app on one iPhone and one iPad simulator, looks that it stays up, and takes pictures. simulator.sh <App.app> <folder for pictures>
set -euo pipefail
app="$1"; out="$2"; id=com.trailcheat.app; mkdir -p "$out"
for kind in iPhone iPad; do
  dev=$(xcrun simctl list devices available -j | python3 -c "
import json,sys
d=[x['udid'] for r,l in sorted(json.load(sys.stdin)['devices'].items()) if 'iOS' in r for x in l if x['name'].startswith('$kind')]
print(d[-1] if d else '')")
  [ -n "$dev" ] || { echo "no $kind simulator"; exit 1; }
  xcrun simctl boot "$dev" || true; xcrun simctl bootstatus "$dev" -b
  xcrun simctl install "$dev" "$app"
  xcrun simctl privacy "$dev" grant location "$id"; xcrun simctl location "$dev" set 44.8097,-118.4175      # the middle of the town of Granite, the map's own start
  xcrun simctl launch "$dev" "$id"; sleep 45
  xcrun simctl io "$dev" screenshot "$out/$kind-map.png"
  xcrun simctl spawn "$dev" launchctl list | grep -q "$id" || { echo "the app is not running on the $kind any more"; exit 1; }
  echo "$kind: started, still running after 45 seconds"
  xcrun simctl shutdown "$dev"
done
