#!/usr/bin/env bash
# Reset Bambu Studio's network plugin on macOS when Studio crashes at launch
# or immediately after the plugin downloads. Safe for printer/filament presets:
# only touches plugins/ and installed_networking in BambuStudio.conf.

set -euo pipefail

ROOT="${HOME}/Library/Application Support/BambuStudio"
BACKUP="${HOME}/Desktop/BambuStudio-plugin-backup"
TS="$(date +%Y%m%d-%H%M%S)"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "This script must run on your Mac (Darwin). Current OS: $(uname -s)"
  exit 1
fi

mkdir -p "$BACKUP"

echo "Closing Bambu Studio if it is running..."
osascript -e 'quit app "BambuStudio"' 2>/dev/null || true
sleep 1
pkill -x BambuStudio 2>/dev/null || true

for dir in "$ROOT/plugins" "$ROOT/plugins/backup"; do
  if [[ -d "$dir" ]]; then
    base="$(basename "$dir")"
    parent="$(basename "$(dirname "$dir")")"
    dest="$BACKUP/${parent}-${base}-${TS}"
    mv "$dir" "$dest"
    echo "Moved $dir -> $dest"
  fi
done

if [[ -f "$ROOT/BambuNetworkEngine.conf" ]]; then
  mv "$ROOT/BambuNetworkEngine.conf" "$BACKUP/BambuNetworkEngine.conf-${TS}"
  echo "Moved BambuNetworkEngine.conf to backup"
fi

CONF="$ROOT/BambuStudio.conf"
if [[ -f "$CONF" ]]; then
  python3 - "$CONF" <<'PY'
import re, sys
path = sys.argv[1]
text = open(path, encoding="utf-8").read()
text2, n = re.subn(r'"installed_networking"\s*:\s*"1"', '"installed_networking": "0"', text)
open(path, "w", encoding="utf-8").write(text2)
print(f"Set installed_networking=0 (replacements={n})")
PY
else
  echo "Warning: no $CONF — presets may live elsewhere; plugins were still removed if present."
fi

LAUNCHER="${HOME}/Desktop/Launch Bambu Studio (ignore SIGPIPE).command"
cat >"$LAUNCHER" <<'EOF'
#!/usr/bin/env bash
trap '' PIPE
exec /Applications/BambuStudio.app/Contents/MacOS/BambuStudio
EOF
chmod +x "$LAUNCHER"
echo "Created launcher: $LAUNCHER (use if Device tab kills Studio with exit 141)"

echo ""
echo "Next: open Bambu Studio from Applications."
echo "If it opens, you can slice; use Bambu Connect to send prints without reinstalling the plugin."
echo "If it prompts for the network plugin and crashes again, re-run this script before accepting the download."

if [[ -d "/Applications/BambuStudio.app" ]]; then
  open -a BambuStudio || true
fi