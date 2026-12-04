#!/usr/bin/env bash
# uninstall.sh - remove the bookmark-organizer CLI. Backups next to your
# browser's Bookmarks file are never touched.

set -euo pipefail

CLI_NAME="bookmark-organizer"
XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
XDG_CACHE_HOME="${XDG_CACHE_HOME:-${HOME}/.cache}"
XDG_DATA_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}"
INSTALL_DIR="${XDG_DATA_HOME}/digg/${CLI_NAME}"
CONFIG_DIR="${XDG_CONFIG_HOME}/digg/${CLI_NAME}"
CACHE_DIR="${XDG_CACHE_HOME}/digg/${CLI_NAME}"
CLI_BIN="${HOME}/.local/bin/${CLI_NAME}"

echo "Uninstalling ${CLI_NAME}..."

if command -v uv >/dev/null 2>&1; then
    uv tool uninstall "${CLI_NAME}" >/dev/null 2>&1 || true
fi
rm -f "${CLI_BIN}"

if [ -d "${INSTALL_DIR}" ]; then
    echo "==> Removing ${INSTALL_DIR}"
    rm -rf "${INSTALL_DIR}"
fi

if [ -d "${CACHE_DIR}" ]; then
    echo "==> Removing ${CACHE_DIR}"
    rm -rf "${CACHE_DIR}"
fi

if [ -d "${CONFIG_DIR}" ]; then
    if [ -t 0 ]; then
        read -r -p "Remove config directory ${CONFIG_DIR}? [y/N] " reply
        if [[ "${reply}" =~ ^[Yy]$ ]]; then
            rm -rf "${CONFIG_DIR}"
            echo "Config removed."
        else
            echo "Config kept at ${CONFIG_DIR}."
        fi
    else
        echo "Config kept at ${CONFIG_DIR}. Remove it manually if you want."
    fi
fi

echo "Uninstall complete."
