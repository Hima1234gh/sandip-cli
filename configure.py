"""Setup questions: AI choice and login details. Saved to .env next to this file."""

import os
import shutil
import subprocess
import sys
from getpass import getpass
from pathlib import Path

ENV_FILE = Path(__file__).with_name(".env")
MODEL = "qwen3.5:4b"


def read_env() -> dict:
    if not ENV_FILE.exists():
        return {}
    lines = ENV_FILE.read_text(encoding="utf-8-sig").splitlines()
    pairs = (line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))
    return {key.strip(): value.strip() for key, value in pairs}


def ask(values: dict, key: str, secret: bool = False) -> None:
    have = values.get(key) or os.environ.get(key)
    prompt = f"{key}{' (Enter to keep current)' if have else ''}: "
    while True:
        entered = (getpass if secret else input)(prompt).strip()
        if entered:
            values[key] = entered
        if entered or have:
            return
        print("  This value is required.")


def ask_login(values: dict) -> None:
    print("\nLogin details (passwords stay hidden while you type)")
    ask(values, "EMAIL_ID")
    ask(values, "EMAIL_APP_PASSWORD", secret=True)
    ask(values, "SIGNIN_USERNAME")
    ask(values, "ERP_PASSWORD", secret=True)


def save(values: dict) -> None:
    ENV_FILE.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")
    ENV_FILE.chmod(0o600)
    print(f"Saved to {ENV_FILE}")


def find_ollama():
    windows_path = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe"
    return shutil.which("ollama") or (str(windows_path) if windows_path.is_file() else None)


def setup_ollama() -> None:
    if not find_ollama():
        if sys.platform == "win32":
            command = "winget install -e --id Ollama.Ollama"
        elif sys.platform == "darwin":
            command = "brew install ollama && brew services start ollama"
        else:
            command = "curl -fsSL https://ollama.com/install.sh | sh"

        if input(f"Ollama is not installed. Run '{command}' now? [y/N]: ").strip().lower() == "y":
            subprocess.run(command, shell=True)

    ollama = find_ollama()
    if not ollama:
        print(f"Install Ollama from https://ollama.com, then run: ollama pull {MODEL}")
        return

    print(f"Downloading {MODEL} (about 3.4 GB)...")
    if subprocess.run([ollama, "pull", MODEL]).returncode != 0:
        print(f"Download failed. Start Ollama, then run: ollama pull {MODEL}")


def main() -> None:
    values = read_env()

    if "--login" in sys.argv:  # only update login details and keys
        ask_login(values)
        if values.get("SOLVER") == "gemini":
            ask(values, "GEMINI_API_KEY", secret=True)
        save(values)
        return
    print("\nAI solver for assignment questions (optional)")
    print("  1) Ollama  [recommended] - offline, private, no usage quota. Needs a 3.4 GB download")
    print("  2) Gemini  - no download, works on any PC. Needs internet and an API key")
    print("  3) No AI")
    choice = ""
    while choice not in ("1", "2", "3"):
        choice = input("Choose 1, 2 or 3 [1]: ").strip() or "1"
    values["SOLVER"] = {"1": "ollama", "2": "gemini", "3": "none"}[choice]

    ask_login(values)
    if values["SOLVER"] == "gemini":
        ask(values, "GEMINI_API_KEY", secret=True)

    save(values)

    if values["SOLVER"] == "ollama":
        setup_ollama()


if __name__ == "__main__":
    main()