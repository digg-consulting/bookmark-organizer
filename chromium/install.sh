#!/usr/bin/env bash
# install.sh - install (or reinstall) the bookmark-organizer CLI.
#
#   curl -fsSL https://raw.githubusercontent.com/digg-consulting/bookmark-organizer/main/chromium/install.sh | bash
#
# Environment:
#   BOOKMARK_ORGANIZER_REF     git branch or tag to install (default: main). Prefer a release tag.
#   BOOKMARK_ORGANIZER_SHA256  expected SHA-256 of the downloaded tarball; install aborts on mismatch.
#   BOOKMARK_ORGANIZER_SOURCE  install from this local checkout of chromium/ instead of downloading.
#   FORCE_INSTALL=1            replace an existing installation without asking.

set -euo pipefail

REPO="digg-consulting/bookmark-organizer"
REF="${BOOKMARK_ORGANIZER_REF:-main}"
CLI_NAME="bookmark-organizer"

XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
XDG_CACHE_HOME="${XDG_CACHE_HOME:-${HOME}/.cache}"
XDG_DATA_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}"
INSTALL_DIR="${XDG_DATA_HOME}/digg/${CLI_NAME}"
CONFIG_DIR="${XDG_CONFIG_HOME}/digg/${CLI_NAME}"
CACHE_DIR="${XDG_CACHE_HOME}/digg/${CLI_NAME}"
BIN_DIR="${HOME}/.local/bin"
CLI_BIN="${BIN_DIR}/${CLI_NAME}"
export PATH="${BIN_DIR}:${PATH}"

die() { echo "Error: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "'$1' is required but not found in PATH."; }

sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
    else shasum -a 256 "$1" | awk '{print $1}'; fi
}

need uv

echo "==> Installing ${CLI_NAME}"
echo "    Install dir: ${INSTALL_DIR}"

if [ -e "${INSTALL_DIR}" ] && [ "${FORCE_INSTALL:-0}" != "1" ]; then
    if [ -t 0 ]; then
        read -r -p "Existing installation found. Replace it? [y/N] " reply
        [[ "${reply}" =~ ^[Yy]$ ]] || { echo "Installation cancelled."; exit 0; }
    else
        echo "    Existing installation found; replacing it (non-interactive)."
    fi
fi

WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/${CLI_NAME}.XXXXXX")"
STAGE_DIR="${INSTALL_DIR}.new.$$"
trap 'rm -rf "${WORK_DIR}" "${STAGE_DIR}"' EXIT

if [ -n "${BOOKMARK_ORGANIZER_SOURCE:-}" ]; then
    [ -f "${BOOKMARK_ORGANIZER_SOURCE}/pyproject.toml" ] || die "${BOOKMARK_ORGANIZER_SOURCE} is not the chromium/ project folder."
    echo "==> Using local source ${BOOKMARK_ORGANIZER_SOURCE}"
    SOURCE_DIR="${BOOKMARK_ORGANIZER_SOURCE}"
else
    need curl
    need tar
    TARBALL="${WORK_DIR}/source.tar.gz"
    echo "==> Downloading ${REPO}@${REF}"
    curl -fsSL "https://github.com/${REPO}/archive/${REF}.tar.gz" -o "${TARBALL}"
    if [ -n "${BOOKMARK_ORGANIZER_SHA256:-}" ]; then
        actual="$(sha256_of "${TARBALL}")"
        [ "${actual}" = "${BOOKMARK_ORGANIZER_SHA256}" ] || die "checksum mismatch: expected ${BOOKMARK_ORGANIZER_SHA256}, got ${actual}"
        echo "    SHA-256 verified."
    else
        echo "    Note: set BOOKMARK_ORGANIZER_SHA256 to verify the download."
    fi
    mkdir "${WORK_DIR}/src"
    tar -xzf "${TARBALL}" -C "${WORK_DIR}/src" --strip-components=1
    SOURCE_DIR="${WORK_DIR}/src/chromium"
    [ -f "${SOURCE_DIR}/pyproject.toml" ] || die "downloaded archive has no chromium/pyproject.toml"
fi

# Stage the new copy next to the old one, then swap, so a failed copy never
# leaves a half-installed directory.
mkdir -p "$(dirname "${INSTALL_DIR}")" "${CONFIG_DIR}" "${CACHE_DIR}" "${BIN_DIR}"
mkdir "${STAGE_DIR}"
(cd "${SOURCE_DIR}" && tar --exclude=.venv --exclude=__pycache__ --exclude='.*_cache' -cf - .) | (cd "${STAGE_DIR}" && tar -xf -)
rm -rf "${INSTALL_DIR}"
mv "${STAGE_DIR}" "${INSTALL_DIR}"

cd "${INSTALL_DIR}"
echo "==> Pinning dependencies to uv.lock"
uv export --frozen --no-dev --no-emit-project --no-hashes --quiet -o constraints.txt

echo "==> Installing CLI on PATH (uv tool install)"
uv tool uninstall "${CLI_NAME}" >/dev/null 2>&1 || true
uv tool install --force --quiet --constraints constraints.txt .
[ -x "${CLI_BIN}" ] || die "expected executable at ${CLI_BIN} after uv tool install"
BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1 "${CLI_BIN}" --version >/dev/null 2>&1 || die "installed CLI failed to run"

echo ""
echo "==> Installed ${CLI_BIN}"
echo ""
echo "Next steps:"
echo "  - Make sure ${BIN_DIR} is on your PATH."
echo "  - ${CLI_NAME} scan                  # report duplicates in every browser (read-only)"
echo "  - ${CLI_NAME} dedupe --dry-run      # show what dedupe would change"
