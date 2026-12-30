import sys

SCRIPT_NAME = "Trashify"


def print_error(message: str):
    print(f"{SCRIPT_NAME}: {message}", file=sys.stderr)


def confirm(question: str) -> bool:
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        print()
        return False
