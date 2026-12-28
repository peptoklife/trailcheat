#!/bin/bash
# Starts the built app on a simulator, looks that it stays up, and takes a picture of each screen. simulator.sh <iPhone | iPad | Duo> <App.app> <folder for pictures> [boot | map | record | pdf]
# In short parts on the cloud machine: one that freezes loses the log and the pictures of its part, so each keeps its own and shuts the simulator down. No part named: all of them.
set -euo pipefail
# A simulator can hang for good: no call may take longer than five minutes
xcrun() { perl -e 'alarm 300; exec @ARGV' xcrun "$@"; }
kind="$1"; app="$2"; out="$3"; part="${4:-all}"; id=com.trailcheat.app; mkdir -p "$out"
is() { [ "$part" = all ] || [ "$part" = "$1" ]; }
memory() { echo "$(date +%T) $1: $(memory_pressure -Q 2> /dev/null | tail -1); $(sysctl -n vm.swapusage)" | tee -a "$out/memory.txt"; }
dev=$(xcrun simctl list devices available -j | python3 -c "
import json, re, sys
want = {'Duo': r'iPhone Duo', 'iPhone': r'iPhone \d+$', 'iPad': r'iPad Air 11|iPad \(|iPad Pro 11'}['$kind']          # Duo: the folding one, with two screens
d = [(r, x['name'], x['udid']) for r, l in json.load(sys.stdin)['devices'].items() if 'iOS' in r for x in l if re.match(want, x['name'])]
print('|'.join(max(d)[1:]) if d else '')")
[ -n "$dev" ] || { echo "no $kind simulator"; xcrun simctl list devices available; exit 1; }
echo "$dev"; dev="${dev#*|}"
start() { xcrun simctl boot "$dev" || true; xcrun simctl bootstatus "$dev" -b > /dev/null; }
# off: at the end of a part, before its pictures are uploaded. A machine froze at that upload with the simulator still running.
# The numbers go out as a notice too: GitHub may keep that when the machine, its log and its pictures are lost
page() { local p; for p in $(pgrep -f 'com.apple.WebKit.WebContent' || true); do footprint -p "$p" 2> /dev/null | grep -E 'phys_footprint' | sed "s/^ */the map's process, /" || true; done | tee -a "$out/memory.txt"; }
off() { page; memory "$kind before the shutdown"; xcrun simctl shutdown "$dev" || true; memory "$kind shut down"; [ -z "${GITHUB_ACTIONS:-}" ] || echo "::notice title=$kind $part memory::$(sed 's/System-wide memory free percentage/free/; s/total = //; s/(encrypted)//' "$out/memory.txt" | tail -14 | tr '\n' '|')"; }
if is boot; then memory "before the start"; start; xcrun simctl install "$dev" "$app"; memory "started"; fi
case "$part" in record | pdf) start; memory "started";; esac                # the part before this one shut it down
# A slow walk around the middle of the town of Granite, the map's own start: a position that stands still comes only once on a simulator
town() { xcrun simctl location "$dev" start --speed=1.5 --interval=1 44.8097,-118.4175 44.8117,-118.4175 44.8097,-118.4175 44.8077,-118.4175 44.8097,-118.4175 44.8117,-118.4175 44.8097,-118.4175; }

bad=0
# full <picture>: false when the middle of the screen is one flat color. A page that never came up still "runs".
full() { sips -s format bmp -z 120 60 "$1" --out "$out/../small.bmp" > /dev/null && python3 - "$out/../small.bmp" <<'P'
import struct, sys
b = open(sys.argv[1], 'rb').read(); at, w, h, bits = struct.unpack('<I', b[10:14])[0], *struct.unpack('<ii', b[18:26]), struct.unpack('<H', b[28:30])[0]
row, n, h = (w * bits + 31) // 32 * 4, bits // 8, abs(h)
seen = {tuple(v >> 4 for v in b[at + y * row + x * n:][:3]) for y in range(h // 5, h * 4 // 5) for x in range(w)}
sys.exit(0 if len(seen) >= 4 else 1)
P
}
# shot <name> <seconds> [NAME=value for the app]: a fresh start, a wait, a picture, and is it still running?
shot() {
  local n="$1" s="$2"; shift 2
  xcrun simctl terminate "$dev" "$id" 2> /dev/null || true
  local ok=0 try; for try in 1 2; do env "$@" perl -e 'alarm 120; exec @ARGV' xcrun simctl launch "$dev" "$id" > /dev/null && { ok=1; break; }; echo "$kind $n: did not start, try $try"; done; [ $ok = 1 ] || bad=1
  sleep "$s"; memory "$kind $n"
  if [ "$kind" = Duo ]; then        # 1: the small screen outside, 3: the large one inside. Only one may be lit
    local d got=0; for d in 1-outside 3-inside; do xcrun simctl io "$dev" screenshot --display="${d%%-*}" "$out/$kind-$n-${d#*-}.png" 2> /dev/null && got=1 || echo "$kind $n: no picture of the screen ${d#*-}"; done
    [ $got = 1 ] || bad=1
  else xcrun simctl io "$dev" screenshot "$out/$kind-$n.png" 2> /dev/null || { echo "$kind $n: no picture"; bad=1; }; fi      # the later screens still get theirs
  local p; for p in "$out/$kind-$n"*.png; do [ "$kind" = Duo ] || [ ! -e "$p" ] || full "$p" || { echo "$kind $n: the picture is BLANK"; bad=1; }; done       # Duo: one of its screens is dark
  if xcrun simctl spawn "$dev" launchctl list | grep "$id" > /dev/null; then echo "$kind $n: running"; else echo "$kind $n: NOT RUNNING any more"; bad=1; fi
}
if is boot; then
curl -sfL --connect-timeout 20 --max-time 120 --retry 3 -o "$out/../Granite 6x6 Topo.pdf" https://github.com/peptoklife/trailcheat/releases/download/maps-v4/Granite_6x6_Topo.pdf
python3 - "$out/../Plain.pdf" <<'P'
import sys
o = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Kids[3 0 R]/Count 1>>', b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>']
s = b'BT /F 28 Tf 72 640 Td (A PDF without map coordinates) Tj ET'; o.append(b'<</Length %d>>stream\n%s\nendstream' % (len(s), s))
b, at = b'%PDF-1.4\n', []
for i, x in enumerate(o, 1): at.append(len(b)); b += b'%d 0 obj%s\nendobj\n' % (i, x)
x = len(b); b += b'xref\n0 5\n0000000000 65535 f \n' + b''.join(b'%010d 00000 n \n' % a for a in at) + b'trailer<</Size 5/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF' % x
open(sys.argv[1], 'wb').write(b)
P
fi
files="$(cd "$out/.." && pwd)"

[ "$part" = boot ] || town
if is map; then
shot 1-first-opening 75                                                                    # no question for the location here
xcrun simctl privacy "$dev" grant location "$id"
shot 3-map-with-position 40
shot 4-tools 30 "SIMCTL_CHILD_SHOT_PAGE=document.getElementById('tools-open').click()"
shot 8-satellite 40 "SIMCTL_CHILD_SHOT_PAGE=document.getElementById('base-sat').click()"
[ "$part" = all ] || off
fi
if is record; then
xcrun simctl privacy "$dev" grant location "$id"        # again: the map part may have stopped before it
shot 5-record-question 30 "SIMCTL_CHILD_SHOT_PAGE=document.getElementById('base-topo').click(); document.getElementById('tool-track').click()"
shot 6-recording 40 "SIMCTL_CHILD_SHOT_PAGE=document.getElementById('tool-track').click(); setTimeout(function(){ document.querySelector('.app-ask [value=yes]').click(); }, 500)"
shot 7-recording-ended 30
[ "$part" = all ] || off
fi
if is pdf; then
xcrun simctl privacy "$dev" grant location "$id"
shot 9-pdf-on-the-sheet 40 "SIMCTL_CHILD_SHOT_FILE=$files/Granite 6x6 Topo.pdf"
shot 10-pdf-no-coordinates 20 "SIMCTL_CHILD_SHOT_FILE=$files/Plain.pdf"
xcrun simctl location "$dev" set 45.3,-117.2
shot 11-pdf-off-the-sheet 25 "SIMCTL_CHILD_SHOT_FILE=$files/Granite 6x6 Topo.pdf"
town
shot 12-pdf-list 30 "SIMCTL_CHILD_SHOT_PAGE=document.getElementById('tool-pdf').click()"
# Last: the question stays on the screen of a simulator over everything that comes after it
xcrun simctl terminate "$dev" "$id" 2> /dev/null || true; xcrun simctl privacy "$dev" reset location "$id"
shot 13-location-question 40 "SIMCTL_CHILD_SHOT_PAGE=document.querySelector('#locate').click()"
off
fi
exit $bad
