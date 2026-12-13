#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
[[ $# == 1 && ${1:-} == --help ]] && { echo "Usage: bash install.sh --enable"; exit 0; }
[[ $EUID != 0 ]] || { echo 'Do not run as root'; exit 1; }
[[ $# == 1 && ${1:-} == --enable ]] || { echo 'Use --enable to authorize unattended restoration of your saved profile.'; exit 1; }
base="$HOME/.local/share/dock-display-restore"
auto="$HOME/.config/autostart/dock-display-restore.desktop"
profile="$HOME/.config/dock-display-restore-profile.xml"
[[ ! -e "$base" && ! -L "$base" && ! -e "$auto" && ! -L "$auto" ]] || { echo 'Existing installation found; uninstall first.'; exit 1; }
/usr/bin/python3 dock-display-restore.py --profile "$profile" --verify
mkdir -p "$(dirname "$base")" "$(dirname "$auto")"
mkdir -m 700 "$base"
trap 'rm -f -- "$base/profile.xml" "$base/dock-display-restore.py" "$base/dock-watch.py"; rmdir -- "$base" 2>/dev/null || true' EXIT
install -m 600 "$profile" "$base/profile.xml"
install -m 644 dock-display-restore.py dock-watch.py "$base/"
/usr/bin/python3 -B dock-display-restore.py --profile "$base/profile.xml" --verify
digest=$(sha256sum "$base/profile.xml" | cut -d' ' -f1)
# XDG autostart runs in the actual graphical session, not at boot.
/usr/bin/python3 - "$base" "$auto" "$digest" <<'PY2'
import sys
from pathlib import Path
base, auto, digest = sys.argv[1:]
# Desktop Exec quoting: escape reserved characters inside double quotes.
def quote(s):
    return '"' + s.replace('\\','\\\\\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%') + '"'
cmd = ['/usr/bin/systemd-cat','--identifier=dock-display-restore','/usr/bin/python3','-B',base+'/dock-watch.py','--profile',base+'/profile.xml','--sha256',digest]
Path(auto).write_text('[Desktop Entry]\nType=Application\nName=Dock Display Restore\nOnlyShowIn=GNOME;\nExec='+ ' '.join(map(quote,cmd))+'\n')
PY2
trap - EXIT
echo 'Installed. Starts at next GNOME login. No layout changed by installation.'
