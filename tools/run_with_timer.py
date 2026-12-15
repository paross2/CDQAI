# CDQAI file version: 2.6.1
"""Run a child process while showing elapsed time in the Windows console title."""
from __future__ import annotations

import argparse
import ctypes
import subprocess
import sys
import time
from collections.abc import Callable, Sequence


def format_elapsed(seconds: float) -> str:
    total = max(0, int(seconds))
    days, remainder = divmod(total, 86_400)
    hours, remainder = divmod(remainder, 3_600)
    minutes, seconds = divmod(remainder, 60)
    clock = f"{hours:02}:{minutes:02}:{seconds:02}"
    return f"{days}d {clock}" if days else clock


def _console_title() -> str:
    buffer = ctypes.create_unicode_buffer(1024)
    ctypes.windll.kernel32.GetConsoleTitleW(buffer, len(buffer))
    return buffer.value


def _set_console_title(title: str) -> bool:
    return bool(ctypes.windll.kernel32.SetConsoleTitleW(title))


def run_command(
    command: Sequence[str],
    *,
    process_factory: Callable[..., subprocess.Popen] = subprocess.Popen,
    title_getter: Callable[[], str] = _console_title,
    title_setter: Callable[[str], bool] = _set_console_title,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    original_title = title_getter()
    process = process_factory(command)
    started = clock()
    title_available = title_setter("CDQAI | 00:00:00")
    if not title_available:
        print("Live elapsed timer is unavailable; the run will continue without it.", file=sys.stderr)

    try:
        last_elapsed = 0
        while process.poll() is None:
            elapsed = int(clock() - started)
            if title_available and elapsed != last_elapsed:
                title_setter(f"CDQAI | {format_elapsed(elapsed)}")
                last_elapsed = elapsed
            sleep(0.25)
        return int(process.returncode or 0)
    finally:
        process.wait()
        if title_available:
            title_setter(original_title)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        parser.error("Provide a command after --")
    return run_command(command)


if __name__ == "__main__":
    raise SystemExit(main())
