#!/usr/bin/env bash
set -euo pipefail
if [[ $# == 1 && $1 == --help ]]; then
  echo 'Usage: bash uninstall.sh [--disable|--remove]'; exit 0
fi
[[ $# -le 1 && ( ${1:---disable} == --disable || ${1:---disable} == --remove ) ]] || { echo 'Invalid arguments; use --help' >&2; exit 1; }
[[ $EUID != 0 ]] || { echo 'Do not run as root' >&2; exit 1; }
/usr/bin/python3 -B "$(dirname -- "$0")/lifecycle.py" "${1:---disable}"
