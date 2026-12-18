#!/usr/bin/env bash
# pdf-pro installer for macOS and Linux (also works in Git Bash on Windows):
#
#   curl -fsSL https://pdf-pro.setabyte.com/install.sh | bash
#
# 1. Copies the pdf-pro skill into the skills folder of every AI agent it finds.
# 2. Runs scripts/setup.py: a private Python environment, the pinned packages, a test PDF.
#    If Pango is missing it asks before installing it (set PDF_PRO_YES=1 to skip the question).
# Run it again at any time to update. Source: https://github.com/subothr14/pdf-pro
set -euo pipefail

REPO="${PDF_PRO_REPO:-subothr14/pdf-pro}"
REF="${PDF_PRO_REF:-main}"
FILES="SKILL.md README.md LICENSE CHANGELOG.md requirements.txt scripts assets references examples"

say() { printf '%s\n' "$*"; }
ok() { printf '  [ok] %s\n' "$*"; }
warn() { printf '  [!!] %s\n' "$*"; }

interactive() { (exec </dev/tty) 2>/dev/null; }

ask_yes() { # default yes
  [ "${PDF_PRO_YES:-}" = "1" ] && return 0
  interactive || return 1
  printf '%s [Y/n] ' "$1" >/dev/tty
  local a; read -r a </dev/tty || a=n
  case "$a" in ""|y|Y|yes|YES) return 0 ;; *) return 1 ;; esac
}

find_python() {
  local c
  for c in python3.14 python3.13 python3.12 python3.11 python3 python /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    command -v "$c" >/dev/null 2>&1 || continue
    if "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
      echo "$c"; return 0
    fi
  done
  if command -v py >/dev/null 2>&1 && py -3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
    echo "py -3"; return 0
  fi
  return 1
}

install_to() { # $1 = skills folder, $2 = label
  local dir="$1" dest="$1/pdf-pro"
  if [ -L "$dest" ]; then ok "$2: linked copy, updated through its target"; return; fi
  if [ -e "$dest" ] && ! grep -q '^name: pdf-pro' "$dest/SKILL.md" 2>/dev/null; then
    warn "$2: $dest exists and is not pdf-pro, skipped"; return
  fi
  mkdir -p "$dir"
  rm -rf "$dest.tmp.$$"; mkdir "$dest.tmp.$$"
  for f in $FILES; do [ -e "$SRC/$f" ] && cp -R "$SRC/$f" "$dest.tmp.$$/"; done
  rm -rf "$dest"; mv "$dest.tmp.$$" "$dest"
  ok "$2: $dest"
}

main() {
  say "pdf-pro installer"
  local here="" tmp=""
  [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/SKILL.md" ] && here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  SRC="${PDF_PRO_SOURCE:-$here}"
  if [ -z "$SRC" ]; then
    tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
    say "Downloading $REPO ($REF) ..."
    curl -fsSL "https://codeload.github.com/$REPO/tar.gz/$REF" | tar -xz -C "$tmp"
    SRC="$(find "$tmp" -mindepth 1 -maxdepth 1 -type d | head -1)"
  fi
  [ -f "$SRC/SKILL.md" ] || { warn "SKILL.md not found in $SRC"; exit 1; }

  say "Installing the skill:"
  install_to "$HOME/.agents/skills" "Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode, Windsurf and 40+ more"
  if [ -d "$HOME/.claude" ] || command -v claude >/dev/null 2>&1; then install_to "$HOME/.claude/skills" "Claude Code"; fi
  if [ -d "$HOME/.gemini/config" ] || [ -d "$HOME/.gemini/antigravity" ]; then install_to "$HOME/.gemini/config/skills" "Antigravity"; fi
  local d
  for d in .cursor/skills .gemini/skills .copilot/skills .codex/skills .gemini/antigravity/skills .kiro/skills .config/agents/skills; do
    [ -e "$HOME/$d/pdf-pro/SKILL.md" ] && install_to "$HOME/$d" "older copy in ~/$d"
  done

  local main_copy="$HOME/.agents/skills/pdf-pro" py
  if ! py="$(find_python)"; then
    warn "Python 3.11+ not found. Install it (https://www.python.org/downloads/ or 'brew install python'), then run this again."
    exit 1
  fi
  say "Setting up Python packages (with $py):"
  local code=0
  $py "$main_copy/scripts/setup.py" </dev/null || code=$?
  if [ "$code" = 2 ]; then
    if ask_yes "Install the Pango text engine now?"; then
      code=0
      if interactive; then $py "$main_copy/scripts/setup.py" --system </dev/tty || code=$?
      else $py "$main_copy/scripts/setup.py" --system </dev/null || code=$?; fi
    else
      say "Skipped. Run later: $py \"$main_copy/scripts/setup.py\" --system"
    fi
  fi
  say ""
  if [ "$code" = 0 ]; then
    say "Done. Restart your agent, then ask: \"Use pdf-pro to make a report.\""
  else
    say "The skill is installed, but setup is not finished (see above)."
    exit "$code"
  fi
}

main "$@"
