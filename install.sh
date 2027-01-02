#!/usr/bin/env bash
# Installs the "erp" command on Linux and macOS. Run: bash install.sh
set -euo pipefail

CMD_NAME="erp"
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"

PYTHON="$(command -v python3 || command -v python)" || { echo "Python 3 is not installed."; exit 1; }

echo "[1/3] Creating virtual environment..."
"$PYTHON" -m venv "$APP_DIR/.venv"
VENV_PY="$APP_DIR/.venv/bin/python"

echo "[2/3] Installing packages..."
"$VENV_PY" -m pip install --quiet typer rich readchar pyfiglet requests beautifulsoup4
for req in requirements.txt requirment.txt; do
    if [ -f "$APP_DIR/$req" ]; then "$VENV_PY" -m pip install --quiet -r "$APP_DIR/$req"; fi
done

"$VENV_PY" "$APP_DIR/configure.py"

echo "[3/3] Creating the '$CMD_NAME' command..."
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/$CMD_NAME" <<WRAPPER
#!/usr/bin/env bash
cd "$APP_DIR" && exec "$VENV_PY" run.py "\$@"
WRAPPER
chmod +x "$BIN_DIR/$CMD_NAME"

echo "Done."
case ":$PATH:" in
    *":$BIN_DIR:"*) echo "Type '$CMD_NAME' to start." ;;
    *) echo "Add this line to ~/.zshrc (macOS) or ~/.bashrc (Linux), then reopen the terminal:"
       echo '  export PATH="$HOME/.local/bin:$PATH"' ;;
esac