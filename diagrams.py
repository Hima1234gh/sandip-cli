"""Turns ```dot blocks in an AI answer into PNG images using Graphviz."""

import os
import re
import shutil
import subprocess
import sys
import time

FOLDER = os.path.join("answers", "diagrams")
DOT_BLOCK = re.compile(r"```(?:dot|graphviz)[ \t]*\n(.*?)```", re.DOTALL)

NODE = r'(?:"[^"\n]*"|\w+)'
EDGE = re.compile(
    rf'^([ \t]*{NODE}[ \t]*)(->|-\.->|-->)([ \t]*{NODE})'
    r'(?:[ \t]+(label[ \t]*=[ \t]*"(?:[^"\\\n]|\\.)*"))?[ \t]*;?[ \t]*$',
    re.MULTILINE,
)


def repair(code: str) -> str:
    """Fix mistakes small models often make: labels without [ ] and -.-> arrows."""

    def fix(match):
        start, arrow, end, label = match.groups()
        attributes = [label] if label else []
        if arrow != "->":
            attributes.append("style=dashed")
        extra = f" [{', '.join(attributes)}]" if attributes else ""
        return f"{start}->{end}{extra};"

    return EDGE.sub(fix, code)


def render(answer: str):
    """Return (answer with image links, list of PNG paths).

    A block is left as text if Graphviz is missing or the code has an error.
    """
    images = []
    if not shutil.which("dot"):
        if DOT_BLOCK.search(answer):
            answer += "\n\n*Install Graphviz to get this diagram as an image.*"
        return answer, images

    stamp = int(time.time())

    def replace(match):
        os.makedirs(FOLDER, exist_ok=True)
        name = f"diagram_{stamp}_{len(images) + 1}.png"
        path = os.path.join(FOLDER, name)
        try:
            subprocess.run(["dot", "-Tpng", "-Gdpi=150", "-o", path], input=repair(match.group(1)),
                           text=True, encoding="utf-8", capture_output=True,
                           check=True, timeout=30)
        except (subprocess.SubprocessError, OSError):
            return match.group(0) + "\n\n*This diagram code has an error, so no image was made.*"
        images.append(path)
        return f"![Diagram](diagrams/{name})\n\n*Diagram saved: {name}*"

    return DOT_BLOCK.sub(replace, answer), images


def open_image(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path)
    else:
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.Popen([opener, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)