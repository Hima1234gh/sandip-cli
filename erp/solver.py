"""Answers assignment questions with Gemini, falling back to a local Ollama model."""

import json
import os

import requests

API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
LOCAL_MODEL = os.environ.get("SOLVER_MODEL", "qwen3.5:4b")
MODEL = GEMINI_MODEL if API_KEY else LOCAL_MODEL  # name shown by app.py

GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:streamGenerateContent?alt=sse"
OLLAMA_URL = "http://localhost:11434/api/chat"

SYSTEM_PROMPT = (
    "You are a tutor for a university student. Answer the question in exam style: "
    "a short definition, then the explanation or step-by-step working, and an example "
    "if it helps. If the question is unclear or you are unsure, say so."
)


def ask_gemini(prompt: str):
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
    }
    with requests.post(GEMINI_URL, headers={"x-goog-api-key": API_KEY}, json=payload,
                       stream=True, timeout=(10, 120)) as response:
        if response.status_code != 200:
            reasons = {429: "quota limit reached", 404: "model not found",
                       400: "bad request or API key", 403: "API key not allowed"}
            raise RuntimeError(f"Gemini: {reasons.get(response.status_code, response.status_code)}")
        for line in response.iter_lines():
            if not line.startswith(b"data:"):
                continue
            data = json.loads(line[5:])
            for candidate in data.get("candidates", []):
                for part in candidate.get("content", {}).get("parts", []):
                    if not part.get("thought"):
                        yield part.get("text", "")


def ask_ollama(prompt: str):
    payload = {
        "model": LOCAL_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "think": False,
        "stream": True,
    }
    try:
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=(5, 600)) as response:
            if response.status_code == 404:
                raise RuntimeError(f"Local model not found. Run: ollama pull {LOCAL_MODEL}")
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                data = json.loads(line)
                if "error" in data:
                    raise RuntimeError(data["error"])
                yield data.get("message", {}).get("content", "")
    except requests.ConnectionError:
        raise RuntimeError("Ollama is not running. Start it, then try again.") from None


def solve(question: str, subject: str):
    """Yield the answer piece by piece as the model writes it."""
    prompt = f"Subject: {subject}\nQuestion: {question}"

    if not API_KEY:
        yield from ask_ollama(prompt)
        return

    started = False
    try:
        for piece in ask_gemini(prompt):
            started = True
            yield piece
        if not started:
            raise RuntimeError("Gemini returned no answer")
    except (requests.RequestException, RuntimeError) as error:
        if started:
            raise RuntimeError("Gemini stopped partway. Please try again.") from None
        reason = "Gemini: no connection" if isinstance(error, requests.RequestException) else str(error)
        yield f"*{reason}. Answered by the local model {LOCAL_MODEL}.*\n\n"
        yield from ask_ollama(prompt)