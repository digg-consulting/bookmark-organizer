#!/usr/bin/env bash
# update.sh - update an existing bookmark-organizer installation.
#
#   curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/update.sh | bash
#
# Accepts the same environment variables as install.sh.

set -euo pipefail

REPO="digg-consulting/bookmark-organizer"
REF="${BOOKMARK_ORGANIZER_REF:-main}"
INSTALL_DIR="${XDG_DATA_HOME:-${HOME}/.local/share}/digg/bookmark-organizer"

if [ ! -f "${INSTALL_DIR}/pyproject.toml" ]; then
    echo "Error: bookmark-organizer is not installed at ${INSTALL_DIR}. Run install.sh first." >&2
    exit 1
fi

export FORCE_INSTALL=1
if [ -n "${BOOKMARK_ORGANIZER_SOURCE:-}" ]; then
    exec bash "${BOOKMARK_ORGANIZER_SOURCE}/install.sh"
fi
SCRIPT="$(curl -fsSL "https://raw.githubusercontent.com/${REPO}/${REF}/chromium/install.sh")"
exec bash -c "${SCRIPT}"
