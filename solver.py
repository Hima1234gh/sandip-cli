"""Answers assignment questions with Gemini, falling back to a local Ollama model."""

import json
import os

import requests

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
LOCAL_MODEL = os.environ.get("SOLVER_MODEL", "qwen3.5:4b")
MODEL = GEMINI_MODEL if API_KEY else LOCAL_MODEL  # name shown by app.py

GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:streamGenerateContent?alt=sse"
OLLAMA_URL = "http://localhost:11434/api/chat"

SYSTEM_PROMPT = """You are helping me solve my college assignment. I will send one question at a time as text.

How to solve:
1. Keep each answer short enough to fit on one A4 page. If the question gives marks, match the length to them.
2. Use simple, exam-style English that I can understand and write by hand.
3. For theory: give a definition, an explanation in points, an example, a diagram where useful and a short conclusion.
4. For numericals, proofs and constructions: show every step, say why each step is done and check the final result. Do not skip steps to save space.
5. If a question is unclear, unreadable or seems wrong, tell me instead of guessing.

Your answer is shown in a terminal, so use plain Markdown, do not use LaTeX.

Diagrams must be simple enough to copy by hand in two minutes. Write them as Graphviz DOT code in a ```dot code block, never as text art, and follow these rules:
- At most 6 boxes. Show only the main idea.
- Labels of 1 to 3 words, and label an arrow only if it adds meaning.
- Black and white: no colours, fills or special shapes. Use rankdir=LR and node [shape=box].
- Put edge attributes in square brackets: A -> B [label="next"];
- Do not list the nodes and connections in the answer.
Automata are an exception to the limit of 6 and the box shape: include every state, use circles, doublecircle for final states and a point node before the start state."""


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

    choice = os.environ.get("SOLVER")
    if choice == "none":
        raise RuntimeError("AI solver is turned off. Run the installer again to set it up.")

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
        if choice == "gemini":  # no local model was set up
            raise RuntimeError(f"Gemini failed: {error}") from None
        reason = "Gemini: no connection" if isinstance(error, requests.RequestException) else str(error)
        yield f"*{reason}. Answered by the local model {LOCAL_MODEL}.*\n\n"
        yield from ask_ollama(prompt)