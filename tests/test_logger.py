# CDQAI file version: 2.6.0
import logging
from io import StringIO

from cdqai.core.logger import ConsoleFormatter, ProgressColorStream


def test_console_formatter_colors_only_info_level_tag():
    formatter = ConsoleFormatter(color=True)
    info = logging.LogRecord("cdqai", logging.INFO, "", 0, "started", (), None)
    warning = logging.LogRecord("cdqai", logging.WARNING, "", 0, "check", (), None)

    formatted_info = formatter.format(info)
    formatted_warning = formatter.format(warning)

    assert "\x1b[38;5;208m| INFO |\x1b[0m" in formatted_info
    assert formatted_info.endswith("started")
    assert "\x1b[" not in formatted_warning
    assert "| WARNING |" in formatted_warning


def test_file_formatter_does_not_add_color_codes():
    formatter = ConsoleFormatter()
    record = logging.LogRecord("cdqai", logging.INFO, "", 0, "started", (), None)

    assert "\x1b[" not in formatter.format(record)


def test_console_formatter_colors_path_and_filename_separately():
    formatter = ConsoleFormatter(color=True)
    path = r"D:\KTC Dropbox\Paul Ross\CDQAI\outputs\merged_sample.csv"
    record = logging.LogRecord("cdqai", logging.INFO, "", 0, f"Writing sample: {path}", (), None)

    formatted = formatter.format(record)

    assert "\x1b[34mD:\\KTC Dropbox\\Paul Ross\\CDQAI\\outputs\\\x1b[0m" in formatted
    assert "\x1b[36mmerged_sample.csv\x1b[0m" in formatted


def test_progress_stream_colors_only_the_progress_bar():
    stream = StringIO()
    colored_stream = ProgressColorStream(stream)
    text = "Loading weights: 100%|███████████████████████████| 103/103"

    colored_stream.write(text)

    assert stream.getvalue() == (
        "Loading weights: \x1b[33m100%|███████████████████████████|\x1b[0m 103/103"
    )


def test_console_formatter_highlights_project_root_and_outputs_prefix():
    formatter = ConsoleFormatter(color=True)
    root = r"D:\KTC Dropbox\Paul Ross\CDQAI"
    output_dir = root + r"\outputs\CDQAI-Results-12-15-2026_1227PM"
    root_record = logging.LogRecord("cdqai", logging.INFO, "", 0, f"Project root: {root}", (), None)
    output_record = logging.LogRecord(
        "cdqai", logging.INFO, "", 0, f"Run-specific outputs directory: {output_dir}", (), None
    )

    formatted_root = formatter.format(root_record)
    formatted_output = formatter.format(output_record)

    assert f"\x1b[33m{root}\x1b[0m" in formatted_root
    assert f"\x1b[33m{root}\\outputs\x1b[0m\\CDQAI-Results-" in formatted_output
