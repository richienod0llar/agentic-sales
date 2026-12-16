#!/bin/bash
# Links this folder into Claude Code. Safe to run again.
#   ./install.sh            install
#   ./install.sh --remove   take the links out, your data stays
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd -P)"
claude="$HOME/.claude"
mode="${1:-}"
case "$mode" in ""|--remove) ;; *) echo "Usage: ./install.sh [--remove]" >&2; exit 2 ;; esac

link() { # source target
  if [ -e "$2" ] && [ ! -L "$2" ]; then echo "Stopped: a real file is in the way, nothing was overwritten: $2" >&2; exit 1; fi
  if [ -L "$2" ] && [ "$(readlink "$2")" != "$1" ]; then echo "Stopped: this already links somewhere else: $2 -> $(readlink "$2")" >&2; exit 1; fi
  if [ "$mode" = "--remove" ]; then rm -f "$2"; echo "removed $2"; else ln -sfn "$1" "$2"; echo "linked  $2"; fi
}

if [ -z "$mode" ]; then
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null || {
    echo "Python 3.9 or newer is needed. On a Mac: xcode-select --install" >&2; exit 1; }
  command -v claude >/dev/null || echo "Note: the 'claude' command was not found. Install Claude Code: https://code.claude.com/docs"
  mkdir -p "$claude/skills" "$claude/agents" "$here/businesses"
fi

link "$here/skill" "$claude/skills/sales"
for f in "$here"/agents/*.md; do link "$f" "$claude/agents/$(basename "$f")"; done

if [ -z "$mode" ]; then
  echo; echo "Done. Open a new Claude Code session and type: /sales"
  echo "Keep this folder where it is: $here"
else
  echo; echo "Removed. Your data is still in $here/businesses"
fi
