# CDQAI file version: 2.6.2
from __future__ import annotations

import logging
import os
import re
import sys
from datetime import datetime
from pathlib import Path


WINDOWS_FILE_PATH = re.compile(
    r"(?P<directory>(?:[A-Za-z]:\\|\\\\)[^\r\n]*?\\)"
    r"(?P<filename>[^\\/\r\n]+?\.[A-Za-z0-9][A-Za-z0-9_-]{0,9})"
    r"(?=$|[\s,;)\]])"
)
PROJECT_ROOT_PATH = re.compile(
    r"(?<=Project root: )(?P<path>(?:[A-Za-z]:\\|\\\\)[^\r\n]+)"
)
RUN_OUTPUTS_PREFIX = re.compile(
    r"(?<=Run-specific outputs directory: )"
    r"(?P<path>(?:[A-Za-z]:\\|\\\\)[^\r\n]*?\\outputs)(?=\\|$)",
    re.IGNORECASE,
)
PROGRESS_BAR = re.compile(r"(?P<bar>\b\d{1,3}%\|[^|\r\n]*\|)")


class ProgressColorStream:
    """Color tqdm progress bars written directly to the console stream."""

    def __init__(self, stream) -> None:
        self.stream = stream

    def write(self, text: str) -> int:
        colored = PROGRESS_BAR.sub(
            lambda match: f"\x1b[33m{match.group('bar')}\x1b[0m",
            text,
        )
        return self.stream.write(colored)

    def __getattr__(self, name):
        return getattr(self.stream, name)


class ConsoleFormatter(logging.Formatter):
    """Color console log levels and file paths without coloring log files."""

    def __init__(self, *, color: bool = False) -> None:
        super().__init__(
            fmt="%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        self.color = color

    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)
        if not self.color:
            return message
        if record.levelno == logging.INFO:
            message = message.replace(
                "| INFO |",
                "\x1b[38;5;208m| INFO |\x1b[0m",
                1,
            )
        message = PROJECT_ROOT_PATH.sub(
            lambda match: f"\x1b[33m{match.group('path')}\x1b[0m",
            message,
        )
        message = RUN_OUTPUTS_PREFIX.sub(
            lambda match: f"\x1b[33m{match.group('path')}\x1b[0m",
            message,
        )
        return WINDOWS_FILE_PATH.sub(
            lambda match: (
                f"\x1b[34m{match.group('directory')}\x1b[0m"
                f"\x1b[36m{match.group('filename')}\x1b[0m"
            ),
            message,
        )


def _console_supports_color(stream) -> bool:
    if not stream.isatty():
        return False
    if os.name != "nt":
        return True

    import ctypes

    handle = ctypes.windll.kernel32.GetStdHandle(-12)
    mode = ctypes.c_uint()
    if not ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        return False
    return bool(ctypes.windll.kernel32.SetConsoleMode(handle, mode.value | 0x0004))


def setup_logger(logs_dir: Path, level: str = "INFO") -> logging.Logger:
    logs_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("cdqai")
    logger.handlers.clear()
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False

    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    log_path = logs_dir / f"CDQAI_{timestamp}.log"

    console_stream = sys.stderr
    color_enabled = _console_supports_color(console_stream)
    if color_enabled and not isinstance(console_stream, ProgressColorStream):
        sys.stderr = ProgressColorStream(console_stream)
        console_stream = sys.stderr
    console_handler = logging.StreamHandler(console_stream)
    console_handler.setFormatter(
        ConsoleFormatter(color=color_enabled)
    )

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(ConsoleFormatter())

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    logger.info("Logging initialized.")
    logger.info("Log file: %s", log_path)

    return logger
