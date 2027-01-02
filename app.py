"""Interactive CLI for Your ERP.

Install:  pip install typer rich readchar pyfiglet
"""

import os
import re
import sys
import io

import pyfiglet
import readchar
import typer
from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.markdown import Markdown
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from configure import read_env

os.environ.update(read_env())  # must run before erp and solver are imported

from diagrams import open_image, render
from erp import Login
from solver import MODEL, solve

if os.name == "nt":
    os.system("")  # turns on ANSI support in Windows cmd (must run before Console())
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

app = typer.Typer(help="Interactive CLI for Your ERP")
console = Console()

CLEAR = "\033[H\033[2J\033[3J"  # cursor to top, wipe screen, wipe scrollback

MIN_ATTENDANCE = 75
GRADIENT = ["bright_cyan", "cyan", "deep_sky_blue1", "dodger_blue1", "blue_violet", "medium_purple"]


# ───────────────────────── Screen control ─────────────────────────

def clear() -> None:
    """Remove everything, including earlier commands, and start at the top."""
    if os.name == "nt":
        os.system("cls")
    console.file.write(CLEAR)
    console.file.flush()


def draw(renderable) -> None:
    """Replace the whole screen in a single write, so it doesn't flicker."""
    with console.capture() as capture:
        console.print(renderable)
    console.file.write(CLEAR + capture.get())
    console.file.flush()


def pager(renderable, hotkeys=None):
    """Show content from its top; scroll with arrows if it is taller than the window.

    Returns the hotkey pressed, or None when the person goes back.
    """
    hotkeys = hotkeys or {}
    top = 0
    while True:
        with console.capture() as capture:
            console.print(renderable)
        lines = capture.get().splitlines()
        height = max(3, console.height - 3)
        last = max(0, len(lines) - height)
        top = min(top, last)

        keys = (["↑/↓ scroll"] if last else []) + [f"{k} {label}" for k, label in hotkeys.items()]
        hint = "  •  ".join(keys + ["q back"])
        with console.capture() as footer:
            console.print(Text(hint, style="dim"), justify="center")
        console.file.write(CLEAR + "\n".join(lines[top:top + height]) + "\n" + footer.get())
        console.file.flush()

        key = readchar.readkey()
        if key in (readchar.key.UP, "k"):
            top = max(0, top - 1)
        elif key in (readchar.key.DOWN, "j"):
            top = min(last, top + 1)
        elif key.lower() in hotkeys:
            return key.lower()
        elif key.lower() == "q" or key in (readchar.key.ENTER, "\r", "\n"):
            return


# ───────────────────────── Visual helpers ─────────────────────────

def banner():
    """Big gradient heading. Shrinks automatically on small terminals."""
    if console.height >= 30:
        for font in ("ansi_shadow", "standard", "small"):
            try:
                art = pyfiglet.figlet_format("YOUR ERP", font=font, width=200)
            except pyfiglet.FontNotFound:
                continue
            lines = [line.rstrip() for line in art.splitlines() if line.strip()]
            width = max(map(len, lines))
            if width <= console.width:
                text = Text()
                for i, line in enumerate(lines):
                    text.append(line.ljust(width) + "\n", style=f"bold {GRADIENT[i % len(GRADIENT)]}")
                return Group(
                    Align.center(text),
                    Align.center(Text("I N T E R A C T I V E   C L I", style="dim")),
                )
    return Panel(box=box.SQUARE, renderable=Align.center(Text("Interactive CLI ERP", style="bold cyan")), border_style="cyan")


def parse_pct(value: str):
    try:
        return float(value.replace("%", "").strip())
    except (ValueError, AttributeError):
        return None


def pct_color(value: float) -> str:
    if value >= MIN_ATTENDANCE:
        return "green"
    return "yellow" if value >= 65 else "red"


def bar(value, width: int = 20) -> Text:
    if value is None:
        return Text("—", style="dim")
    filled = round(min(max(value, 0), 100) / 100 * width)
    text = Text("█" * filled, style=pct_color(value))
    text.append("░" * (width - filled), style="grey37")
    return text


def status_badge(status: str) -> Text:
    status = status.strip()
    if status.lower() == "pending":
        return Text(f"• {status}", style="bold yellow")
    return Text(f"√ {status}", style="bold green")


def pause() -> None:
    console.print("\n[dim]Press any key to go back...[/dim]")
    readchar.readkey()


# ───────────────────────── Selectable table ───────────────────────

def select_table(title, columns, rows, summary=None, hotkeys=None, start=0):
    """Show a table and let the user move through it and pick a row.

    columns : list of (header, add_column kwargs)
    rows    : list of lists of str / Text
    hotkeys : {key: description} for extra actions
    returns : (action, index), where action is "enter", "back" or a hotkey
    """
    hotkeys = hotkeys or {}
    cursor = min(start, max(len(rows) - 1, 0))

    def render():
        header = banner()
        used = len(console.render_lines(header))
        if summary is not None:
            used += len(console.render_lines(summary))
        visible = max(3, console.height - used - 8)
        first = max(0, min(cursor - visible // 2, len(rows) - visible))

        table = Table(
            title=f"[bold]{title}[/bold]",
            box=box.SQUARE,
            header_style="bold cyan",
            border_style="cyan",
            expand=True,
        )
        table.add_column("", width=1)
        for name, options in columns:
            table.add_column(name, no_wrap=True, overflow="ellipsis", **options)

        for i in range(first, min(first + visible, len(rows))):
            active = i == cursor
            table.add_row(
                "►" if active else "",
                *rows[i],
                style="bold on grey23" if active else "",
            )

        keys = ["↑/↓ move", "Enter select", "1-9 jump"]
        keys += [f"{k} {label}" for k, label in hotkeys.items()]
        keys.append("q back")
        position = f"Row {cursor + 1 if rows else 0}/{len(rows)}"

        parts = [header]
        if summary is not None:
            parts.append(summary)
        parts += [table, Text(f"{position}  |  " + "  •  ".join(keys), style="dim", justify="center")]
        return Group(*parts)

    while True:
        draw(render())
        key = readchar.readkey()
        if key in (readchar.key.UP, "k") and rows:
            cursor = (cursor - 1) % len(rows)
        elif key in (readchar.key.DOWN, "j") and rows:
            cursor = (cursor + 1) % len(rows)
        elif key in (readchar.key.ENTER, "\r", "\n") and rows:
            return "enter", cursor
        elif key in "123456789" and len(key) == 1 and int(key) <= len(rows):
            cursor = int(key) - 1
        elif key.lower() == "q":
            return "back", cursor
        elif key.lower() in hotkeys:
            return key.lower(), cursor


# ───────────────────────── Login ──────────────────────────────────

def perform_login(erp: Login) -> bool:
    """CAPTCHA -> Login -> OTP -> Verify, shown as numbered steps."""
    clear()
    console.print(banner())

    def step(number, message, action, spinner_animation="line"):
        with console.status(f"[cyan][{number}/5] {message}...", spinner=spinner_animation):
            result = action()
        console.print(f"  [green]√[/green] [dim][{number}/5][/dim] {message}")
        return result

    try:
        step(1, "Solving CAPTCHA and loading session", erp.load_session)
        status = step(2, "Submitting credentials", erp.do_login)
        console.print(f"        [dim]HTTP {status}[/dim]")
        step(3, "Waiting for email OTP", erp.request_otp, spinner_animation="bouncingBar")
        if not erp.otp:
            console.print("[bold red]× OTP was not received.[/bold red]")
            return False
        step(4, "Verifying OTP", erp.verify_otp)

        def load():
            erp.home()
            erp.assignment()

        step(5, "Fetching home page and assignments", load)
        return True

    except Exception as e:
        console.print(f"[bold red]× Login failed:[/bold red] {escape(str(e))}")
        return False


# ───────────────────────── Screens ────────────────────────────────

def show_attendance(erp: Login) -> None:
    clear()
    with console.status("[cyan]Fetching attendance...", spinner="line"):
        data = erp.attendance()

    if not data:
        clear()
        console.print("[yellow]No attendance data found.[/yellow]")
        pause()
        return

    values = [parse_pct(row["percentage"]) for row in data]
    known = [v for v in values if v is not None]
    summary = None
    if known:
        average = sum(known) / len(known)
        low = sum(v < MIN_ATTENDANCE for v in known)
        line = Text("Subject average  ", style="bold")
        line.append_text(bar(average, 30))
        line.append(f"  {average:.1f}%", style=f"bold {pct_color(average)}")
        line.append(f"   |   Below {MIN_ATTENDANCE}%: {low}", style="red" if low else "green")
        summary = Panel(box=box.SQUARE, renderable=Align.center(line), border_style=pct_color(average))

    columns = [
        ("Subject", {"ratio": 1}),
        ("Code", {"style": "dim"}),
        ("Progress", {}),
        ("Attendance", {"justify": "right"}),
    ]
    rows = [
        [
            Text(row["subject"].strip()),
            Text(row["code"]),
            bar(value, max(8, min(20, console.width // 6))),
            Text(row["percentage"], style=f"bold {pct_color(value)}" if value is not None else "dim"),
        ]
        for row, value in zip(data, values)
    ]

    index = 0
    while True:
        action, index = select_table("Attendance", columns, rows, summary, start=index)
        if action == "back":
            return

        row, value = data[index], values[index]
        body = Text(f"Code: {row['code']}\nAttendance: {row['percentage']}\n\n")
        body.append_text(bar(value, 40))
        if value is not None:
            gap = value - MIN_ATTENDANCE
            where = "above" if gap >= 0 else "below"
            body.append(f"\n\n{abs(gap):.1f} points {where} the {MIN_ATTENDANCE}% mark", style=pct_color(value))
        pager(Panel(box=box.SQUARE, renderable=body, title=Text(row["subject"].strip()), border_style="cyan", padding=(1, 2)))


def answer_question(question: str, item: dict, number: int) -> None:
    subject = item["subject"].strip()
    clear()
    console.print(Panel(box=box.SQUARE, renderable=Text(question), title=f"Question {number}", border_style="magenta"))
    console.print(f"[dim]{MODEL} is writing... (Ctrl+C to stop)[/dim]\n")

    parts = []
    try:
        for piece in solve(question, subject):
            parts.append(piece)
            console.out(piece, end="", highlight=False)
    except KeyboardInterrupt:
        return
    except Exception as e:
        console.print(f"\n[bold red]× {escape(str(e))}[/bold red]")
        pause()
        return

    answer, images = render("".join(parts).strip())
    for path in images:
        open_image(path)
    view = Group(
        Panel(box=box.SQUARE, renderable=Text(question), title=f"Question {number}", border_style="magenta"),
        Markdown(answer),
    )
    hotkeys = {"w": "save"}
    if images:
        hotkeys["o"] = "open diagram"
    while (key := pager(view, hotkeys=hotkeys)) == "o":
        for path in images:
            open_image(path)
    if key == "w":
        os.makedirs("answers", exist_ok=True)
        name = re.sub(r"[^A-Za-z0-9]+", "_", f"{subject}_{item['title']}").strip("_")
        path = os.path.join("answers", f"{name}.md")
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"## Q{number}. {question}\n\n{answer}\n\n")
        console.print(f"\n[green]√[/green] Saved to {escape(path)}")
        pause()


def show_questions(erp: Login, item: dict) -> None:
    clear()
    if not item.get("link"):
        console.print("[yellow]No link found for this assignment.[/yellow]")
        pause()
        return

    with console.status("[cyan]Fetching questions...", spinner="line"):
        questions = erp.subject_assignment(item["link"])

    if not questions:
        console.print("[yellow]No questions found.[/yellow]")
        pause()
        return

    table = Table(box=box.SQUARE, show_lines=True, header_style="bold cyan", border_style="cyan", expand=True)
    table.add_column("Q", justify="right", style="bold cyan")
    table.add_column("Question", overflow="fold", ratio=1)
    for number, question in enumerate(questions, start=1):
        table.add_row(str(number), Text(str(question)))  # Text() keeps [brackets] intact

    info = Text(f"{item['title'].strip()}\n", style="bold")
    info.append_text(status_badge(item["status"]))
    info.append(f"   Due: {item['due-date'] or 'N/A'}   Questions: {len(questions)}", style="dim")

    view = Group(Panel(box=box.SQUARE, renderable=info, title=Text(item["subject"].strip()), border_style="magenta"), table)
    index = 0
    while pager(view, hotkeys={"s": "solve with AI"}) == "s":
        rows = [[str(n), Text(str(q))] for n, q in enumerate(questions, start=1)]
        columns = [("#", {"justify": "right"}), ("Question", {"ratio": 1})]
        while True:
            action, index = select_table("Pick a question to solve", columns, rows, start=index)
            if action == "back":
                break
            answer_question(str(questions[index]), item, index + 1)


def show_assignments(erp: Login) -> None:
    mode, index = "a", 0
    columns = [
        ("#", {"justify": "right", "style": "dim"}),
        ("Subject", {"ratio": 1}),
        ("Title", {"ratio": 1}),
        ("Status", {}),
        ("Due Date", {}),
    ]

    while True:
        views = {
            "a": ("All assignments", erp.assignments),
            "p": ("Pending assignments", erp.pending_assignment),
            "s": ("Submitted assignments", erp.submitted_assignment),
        }
        title, items = views[mode]
        rows = [
            [
                str(item["sr_no"]),
                Text(item["subject"].strip()),
                Text(item["title"].strip()),
                status_badge(item["status"]),
                item["due-date"] or "—",
            ]
            for item in items
        ]

        counts = Text(justify="center")
        counts.append(f" Total {len(erp.assignments)} ", style="bold black on cyan")
        counts.append("   ")
        counts.append(f" Pending {len(erp.pending_assignment)} ", style="bold black on yellow")
        counts.append("   ")
        counts.append(f" Submitted {len(erp.submitted_assignment)} ", style="bold black on green")

        action, index = select_table(
            title, columns, rows, counts,
            hotkeys={"a": "all", "p": "pending", "s": "submitted"},
            start=index,
        )
        if action == "back":
            return
        if action in views:
            mode, index = action, 0
        else:
            show_questions(erp, items[index])


def download_pdf(erp: Login) -> None:
    clear()
    with console.status("[cyan]Downloading Attendance.pdf...", spinner="line"):
        erp.download_attendance()
    console.print("[green]√[/green] Download finished.")
    pause()


def refresh(erp: Login) -> None:
    clear()
    with console.status("[cyan]Refreshing assignments...", spinner="line"):
        erp.assignment()
    console.print("[green]√[/green] Assignments refreshed.")
    pause()


def main_menu(erp: Login) -> None:
    menu = [
        ("View Attendance", "Subject-wise percentage with progress bars", show_attendance),
        ("Assignments & Questions", "Browse, filter and open assignments", show_assignments),
        ("Download Attendance PDF", "Save Attendance.pdf", download_pdf),
        ("Refresh Assignments", "Fetch the latest list", refresh),
        ("Exit", "Close the CLI", None),
    ]
    columns = [("#", {"style": "dim"}), ("Option", {"style": "bold"}), ("Description", {"ratio": 1})]
    rows = [[str(n), name, text] for n, (name, text, _) in enumerate(menu, start=1)]

    index = 0
    while True:
        action, index = select_table("Main Menu", columns, rows, start=index)
        handler = menu[index][2]
        if action == "back" or handler is None:
            return
        try:
            handler(erp)
        except Exception as e:  # one failed request shouldn't close the app
            console.print(f"[bold red]× Error:[/bold red] {escape(str(e))}")
            pause()


@app.command()
def start() -> None:
    """Launch the interactive ERP CLI."""
    erp = Login()
    if not perform_login(erp):
        raise typer.Exit(code=1)
    main_menu(erp)
    clear()
    console.print("[bold cyan]Goodbye![/bold cyan]")


if __name__ == "__main__":
    try:
        app()
    except KeyboardInterrupt:
        clear()
        console.print("\n[dim]Exited.[/dim]")