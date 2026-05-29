#!/usr/bin/env python3
"""
Multi-Agent Code Review System
================================
Accepts a code snippet (pasted) or a file path, then runs it through
four specialized AI agents in sequence:
  1. Bug Detection Agent
  2. Security Analysis Agent
  3. Style & Quality Agent
  4. Critic / Checker Agent

Every run is saved to runs/<timestamp>.json.
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from pipeline import run
from report import print_report, console
from logger import save_run

BANNER = """
╔══════════════════════════════════════════════════════════╗
║         Multi-Agent Code Review System                   ║
║  Bug · Security · Style · Critic                         ║
╚══════════════════════════════════════════════════════════╝
"""


def _get_user_input() -> tuple[str | None, str | None]:
    """
    Prompt the user interactively.
    Returns (code_text, file_path) — one of them will be None.
    """
    print(BANNER)
    print("How would you like to provide the code?\n")
    print("  [1] Paste code directly")
    print("  [2] Provide a file path")
    print("  [q] Quit\n")

    choice = input("Your choice: ").strip().lower()

    if choice == "q":
        print("Exiting.")
        sys.exit(0)

    if choice == "2":
        file_path = input("Enter the file path: ").strip()
        if not file_path:
            print("[Error] No file path entered.")
            sys.exit(1)
        return None, file_path

    # Default: paste mode
    print("\nPaste your code below.")
    print("When finished, enter a line containing only '---' and press Enter:\n")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip() == "---":
            break
        lines.append(line)

    code = "\n".join(lines).strip()
    if not code:
        print("[Error] No code was entered.")
        sys.exit(1)
    return code, None


def main() -> None:
    code, file_path = _get_user_input()

    try:
        result = run(
            code=code,
            code_source="paste" if code else str(file_path),
            file_path=file_path,
            verbose=True,
        )
    except FileNotFoundError as exc:
        error_msg = str(exc)
        console.print(f"\n[bold red][Error][/bold red] {error_msg}")
        save_run(result=None, error=error_msg)
        sys.exit(1)
    except EnvironmentError as exc:
        console.print(f"\n[bold red][Error][/bold red] {exc}")
        sys.exit(1)
    except Exception as exc:
        error_msg = f"Unexpected error: {exc}"
        console.print(f"\n[bold red][Error][/bold red] {error_msg}")
        try:
            save_run(result=None, error=error_msg)
        except Exception:
            pass
        raise

    # Print structured report
    print_report(result)

    # Save run trace
    trace_path = save_run(result)
    console.print(f"[dim]Run trace saved → {trace_path}[/dim]\n")


if __name__ == "__main__":
    main()
