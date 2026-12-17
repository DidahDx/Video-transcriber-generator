#!/bin/sh
# Guided web setup for macOS and Linux.
set -eu
# Filter credentials before running setup tools. See transcriber.credentials.
unset ANTHROPIC_API_KEY AZURE_OPENAI_API_KEY ELEVEN_API_KEY
unset ELEVENLABS_API_KEY GEMINI_API_KEY GOOGLE_API_KEY
unset GROQ_API_KEY OPENAI_API_KEY OPENAI_ADMIN_KEY
cd "$(dirname "$0")"

PYTHON_VERSION=3.12
UV_INSTALLER=https://astral.sh/uv/install.sh
UV_LOCAL="$HOME/.local/bin/uv"

approve() {
    printf '%s [y/N] ' "$1" >&2
    [ -t 0 ] && IFS= read -r answer || return 1
    case "$answer" in
        [yY]|[yY][eE][sS]) return 0 ;;
        *) return 1 ;;
    esac
}

stop() {
    printf '%s\n' "$1" >&2
    exit 1
}

install_uv() {
    approve "Download and install uv from Astral's official installer?" ||
        stop "Setup stopped. The uv download was declined."
    installer=$(mktemp)
    trap 'rm -f "$installer"' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$UV_INSTALLER" -o "$installer"
    elif command -v wget >/dev/null 2>&1; then
        wget -O "$installer" "$UV_INSTALLER"
    else
        stop "Install curl or wget with your system's package manager and try again."
    fi
    UV_INSTALL_DIR=$(dirname "$UV_LOCAL") UV_NO_MODIFY_PATH=1 sh "$installer"
}

uv_bin=$(command -v uv || true)
if [ -z "$uv_bin" ]; then
    uv_bin=$UV_LOCAL
    [ -x "$uv_bin" ] || install_uv
fi

PATH=$(dirname "$uv_bin"):$PATH
export PATH

if ! "$uv_bin" python find --system --offline --no-python-downloads "$PYTHON_VERSION" >/dev/null 2>&1; then
    approve "Download Python $PYTHON_VERSION with uv?" ||
        stop "Setup stopped. The Python download was declined."
    "$uv_bin" python install "$PYTHON_VERSION"
fi

"$uv_bin" run --no-project --offline --no-python-downloads --python "$PYTHON_VERSION" -- python start_web.py "$@"
