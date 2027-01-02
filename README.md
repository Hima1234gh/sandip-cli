# Sandip ERP CLI

An interactive terminal app for the Sandip University student ERP. It is an unofficial student project, not affiliated with the university.

## Features

- Logs in with CAPTCHA and email OTP handling
- Shows subject-wise attendance with progress bars
- Lists all, pending and submitted assignments with their questions
- Downloads the attendance PDF
- Optional AI help with assignment questions (Gemini or Ollama)

## Requirements

- Python 3 and an internet connection
- Your own ERP student account
- An email app password for the account that receives the OTP
- For AI (optional): [Ollama](https://ollama.com) or a Gemini API key

## Installation

Run this from the project folder.

**Linux or macOS**

```bash
bash install.sh
```

**Windows**

```bat
install.bat
```

The installer asks whether you want AI help, then asks for your login details. Open a new terminal afterwards and run:

```bash
erp
```

## Configuration

The installer saves these values in `.env`, one `KEY=value` per line, without quotes or `export`.

| Variable | Purpose |
|---|---|
| `EMAIL_ID` | Email address that receives the OTP |
| `EMAIL_APP_PASSWORD` | App password for that email |
| `SIGNIN_USERNAME` | ERP username |
| `ERP_PASSWORD` | ERP password |
| `SOLVER` | `ollama`, `gemini` or `none` |
| `GEMINI_API_KEY` | Needed only for Gemini |

To change your login details or keys later:

```bash
python configure.py --login
```

Optional: `GEMINI_MODEL` and `SOLVER_MODEL` change the Gemini or Ollama model.

## Controls

| Key | Action |
|---|---|
| `↑` `↓` or `k` `j` | Move or scroll |
| `Enter` | Select |
| `1`–`9` | Jump to a row |
| `a` `p` `s` | Filter assignments: all, pending, submitted |
| `s` | Solve with AI (on the questions screen) |
| `w` | Save the answer to the `answers` folder |
| `q` | Go back |

## Project structure

```
app.py          Terminal interface
run.py          Loads .env and starts the app
configure.py    Setup questions
solver.py       Gemini and Ollama support
erp/            ERP login and page parsing
Assets/         CAPTCHA and OTP helpers
install.sh      Installer for Linux and macOS
install.bat     Installer for Windows
```

## Troubleshooting

- **`erp` not found:** open a new terminal. On Linux or macOS, add `~/.local/bin` to your `PATH`. In fish, run `fish_add_path ~/.local/bin`.
- **`KeyError` for a variable:** start the app with `erp` or `python run.py`, not `python app.py`.
- **Ollama is not running:** open the Ollama app, or run `ollama serve`.

## Security

`.env` holds your passwords as plain text. Never commit or share it. Add these lines to `.gitignore`:

```
.env
.venv/
venv/
home.html
Attendance.pdf
answers/
__pycache__/
```

## Responsible use

Use this only with your own account and follow your university's rules. AI answers can be wrong, so check them and make sure AI help is allowed for your assignment.