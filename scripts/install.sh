#!/usr/bin/env bash
set -euo pipefail

MARKER_DIR="${HOME}/.local/share/browser-pilot"
MARKER="${MARKER_DIR}/.installed"
LIBS_DIR="${HOME}/.local/lib/browser-pilot-deps"

# Check if already installed
if [[ -f "$MARKER" ]]; then
    echo "browser-pilot already installed ($(cat "$MARKER"))"
    exit 0
fi

# Check prerequisites
if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is required but not found" >&2
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)

if [[ "$PYTHON_MAJOR" -lt 3 ]] || { [[ "$PYTHON_MAJOR" -eq 3 ]] && [[ "$PYTHON_MINOR" -lt 9 ]]; }; then
    echo "ERROR: Python 3.9+ required, found $PYTHON_VERSION" >&2
    exit 1
fi

if ! command -v node &>/dev/null; then
    echo "ERROR: node is required but not found" >&2
    exit 1
fi

echo "Setting up browser-pilot..."
mkdir -p "$MARKER_DIR"

# Try venv first, fall back to user pip install
VENV_DIR="${MARKER_DIR}/venv"
if python3 -m venv "$VENV_DIR" 2>/dev/null; then
    echo "Installing playwright in venv..."
    "${VENV_DIR}/bin/pip" install --quiet playwright
    echo "Installing Chromium browser..."
    "${VENV_DIR}/bin/playwright" install chromium
    "${VENV_DIR}/bin/playwright" install-deps chromium 2>/dev/null || true
    PW_VERSION=$("${VENV_DIR}/bin/pip" show playwright | grep Version | cut -d' ' -f2)
else
    echo "venv not available, installing playwright via pip (user)..."
    pip3 install --user playwright 2>&1 | tail -3
    echo "Installing Chromium browser..."
    python3 -m playwright install chromium
    python3 -m playwright install-deps chromium 2>/dev/null || true
    PW_VERSION=$(pip3 show playwright | grep Version | cut -d' ' -f2)
fi

# Install Chromium system library dependencies if not already present
# Some systems (WSL2, containers) may lack libnspr4, libnss3, libasound2
install_chromium_libs() {
    local TMPDIR
    TMPDIR=$(mktemp -d)
    mkdir -p "$LIBS_DIR"

    echo "Checking Chromium system library dependencies..."
    local CHROME_BIN
    CHROME_BIN=$(find "${HOME}/.cache/ms-playwright" -name "chrome-headless-shell" -o -name "chrome" 2>/dev/null | head -1)

    if [[ -z "$CHROME_BIN" ]]; then
        echo "WARNING: Could not find Chromium binary to check dependencies"
        rm -rf "$TMPDIR"
        return 0
    fi

    local MISSING
    MISSING=$(ldd "$CHROME_BIN" 2>&1 | grep "not found" || true)
    if [[ -z "$MISSING" ]]; then
        echo "All Chromium dependencies satisfied"
        rm -rf "$TMPDIR"
        return 0
    fi

    echo "Missing libraries detected, attempting to resolve..."
    cd "$TMPDIR"

    # Download required library packages
    local PKGS=()
    echo "$MISSING" | grep -q "libnspr4" && PKGS+=(libnspr4)
    echo "$MISSING" | grep -q "libnss3\|libnssutil\|libsmime\|libsoftokn" && PKGS+=(libnss3)
    echo "$MISSING" | grep -q "libasound" && PKGS+=(libasound2)

    if [[ ${#PKGS[@]} -eq 0 ]]; then
        rm -rf "$TMPDIR"
        return 0
    fi

    if apt-get download "${PKGS[@]}" 2>/dev/null; then
        for deb in *.deb; do
            dpkg-deb -x "$deb" extracted/ 2>/dev/null
        done
        if [[ -d extracted/usr/lib ]]; then
            find extracted/usr/lib -name "*.so*" -exec cp {} "$LIBS_DIR/" \;
        fi
        echo "Installed missing libraries to $LIBS_DIR"
    else
        echo "WARNING: Could not download library packages. Chromium may not work."
        echo "Try: sudo apt-get install ${PKGS[*]}"
    fi

    rm -rf "$TMPDIR"
}

install_chromium_libs

# Write marker
echo "installed=$(date -Iseconds) playwright=${PW_VERSION}" > "$MARKER"
echo "browser-pilot setup complete!"
