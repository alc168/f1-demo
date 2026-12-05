"""One-line output helpers: green ticks, red crosses. No colour when output is not a terminal."""
import sys

_TTY = sys.stdout.isatty()


def _c(code: str, s: str) -> str:
    return f"\033[{code}m{s}\033[0m" if _TTY else s


def ok(msg: str) -> None:
    print(_c("32", "✔ ") + msg)


def bad(msg: str, hint: str = "") -> None:
    print(_c("31", "✘ ") + msg + (f"  → {hint}" if hint else ""))


def info(msg: str) -> None:
    print("  " + msg)
