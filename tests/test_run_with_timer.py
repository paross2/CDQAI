# CDQAI file version: 2.6.1
from tools.run_with_timer import format_elapsed, run_command


def test_format_elapsed_uses_clock_and_optional_days():
    assert format_elapsed(0) == "00:00:00"
    assert format_elapsed(3661) == "01:01:01"
    assert format_elapsed(90061) == "1d 01:01:01"


def test_run_command_updates_and_restores_console_title():
    class Process:
        returncode = 0

        def __init__(self):
            self.poll_count = 0
            self.waited = False

        def poll(self):
            self.poll_count += 1
            return None if self.poll_count < 3 else self.returncode

        def wait(self):
            self.waited = True
            return self.returncode

    process = Process()
    titles = []
    times = iter((0.0, 0.0, 1.0))

    result = run_command(
        ["fake-command"],
        process_factory=lambda command: process,
        title_getter=lambda: "Original title",
        title_setter=lambda title: titles.append(title) or True,
        clock=lambda: next(times),
        sleep=lambda _delay: None,
    )

    assert result == 0
    assert process.waited
    assert titles == [
        "CDQAI | 00:00:00",
        "CDQAI | 00:00:01",
        "Original title",
    ]


def test_run_command_preserves_child_failure_status():
    class Process:
        returncode = 7

        def poll(self):
            return self.returncode

        def wait(self):
            return self.returncode

    assert run_command(
        ["fake-command"],
        process_factory=lambda command: Process(),
        title_getter=lambda: "Original title",
        title_setter=lambda _title: True,
        clock=lambda: 0.0,
        sleep=lambda _delay: None,
    ) == 7
