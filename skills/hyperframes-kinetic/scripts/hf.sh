#!/bin/bash
# hf.sh <hyperframes args...>: the pinned local CLI with telemetry off, no skill installs, and a local Chrome.
# Never use `npx hyperframes@latest`, `hyperframes usage`, `share`/`publish` or the `media-use` paid tools.
P="${HYPERFRAMES_HOME:-$HOME/.local/share/hyperframes}"
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_SKIP_SKILLS=1
if [ -z "${HYPERFRAMES_BROWSER_PATH:-}" ]; then
  for c in /opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell \
           "$HOME"/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell; do
    [ -x "$c" ] && export HYPERFRAMES_BROWSER_PATH="$c" && break
  done
fi
case "${1:-}" in usage|share|publish) echo "hf.sh: '$1' is blocked (sends data or credentials off this machine)"; exit 4;; esac
exec "$P/node_modules/.bin/hyperframes" "$@"
