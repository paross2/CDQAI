# CDQAI file version: 2.5.2
from copy import deepcopy
from datetime import datetime

import pytest

from cdqai.core.config import CDQAIConfig, DEFAULT_CONFIG
from cdqai.main import _create_dated_output_directory, build_parser, main
from tools.ensure_dependencies import missing_requirements


def _config(tmp_path):
    raw = deepcopy(DEFAULT_CONFIG)
    raw["paths"]["outputs_dir"] = "outputs"
    (tmp_path / "outputs").mkdir()
    return CDQAIConfig(raw, tmp_path)


def test_dated_output_uses_requested_name_and_redirects_config(tmp_path):
    config = _config(tmp_path)

    output_dir = _create_dated_output_directory(
        config, datetime(2026, 11, 17, 10, 50)
    )

    assert output_dir == tmp_path / "outputs" / "CDQAI_TestRun-11-17-2026_1050AM"
    assert output_dir.is_dir()
    assert config.outputs_dir == output_dir


@pytest.mark.parametrize(
    ("run_time", "expected_name"),
    [
        (datetime(2026, 11, 17, 0, 5), "CDQAI_TestRun-11-17-2026_1205AM"),
        (datetime(2026, 11, 17, 12, 5), "CDQAI_TestRun-11-17-2026_1205PM"),
        (datetime(2026, 11, 17, 15, 8), "CDQAI_TestRun-11-17-2026_0308PM"),
    ],
)
def test_dated_output_uses_twelve_hour_time_and_meridiem(tmp_path, run_time, expected_name):
    config = _config(tmp_path)

    output_dir = _create_dated_output_directory(config, run_time)

    assert output_dir.name == expected_name


def test_dated_output_refuses_to_overwrite_an_existing_run(tmp_path):
    config = _config(tmp_path)
    run_time = datetime(2026, 11, 17, 15, 8)
    first = _create_dated_output_directory(config, run_time)

    config.raw["paths"]["outputs_dir"] = "outputs"
    with pytest.raises(FileExistsError):
        _create_dated_output_directory(config, run_time)

    assert first.is_dir()


def test_dated_output_archives_previous_runs(tmp_path):
    config = _config(tmp_path)
    first = _create_dated_output_directory(config, datetime(2026, 11, 17, 15, 8))
    (first / "dashboard.html").write_text("previous run", encoding="utf-8")

    config.raw["paths"]["outputs_dir"] = "outputs"
    second = _create_dated_output_directory(config, datetime(2026, 11, 17, 16, 8))

    archived = tmp_path / "outputs" / "older runs" / first.name
    assert archived.is_dir()
    assert (archived / "dashboard.html").read_text(encoding="utf-8") == "previous run"
    assert second.is_dir()
    assert not first.exists()


def test_dated_output_archives_legacy_run_folders(tmp_path):
    config = _config(tmp_path)
    legacy = tmp_path / "outputs" / "test_run_live_11__13_2026_15-08"
    legacy.mkdir()
    (legacy / "dashboard.html").write_text("legacy run", encoding="utf-8")

    output_dir = _create_dated_output_directory(config, datetime(2026, 11, 17, 10, 50))

    archived = tmp_path / "outputs" / "older runs" / legacy.name
    assert archived.is_dir()
    assert (archived / "dashboard.html").read_text(encoding="utf-8") == "legacy run"
    assert output_dir.is_dir()


def test_dated_output_option_is_only_valid_with_run_all():
    args = build_parser().parse_args(["--run-all", "--dated-output"])
    assert args.run_all
    assert args.dated_output

    with pytest.raises(SystemExit):
        main(["--dated-output"])


def test_dependency_check_selectively_identifies_missing_openpyxl():
    requirements = "pandas>=2.0\nopenpyxl>=3.1\n"

    missing = missing_requirements(
        requirements,
        module_exists=lambda module: module != "openpyxl",
    )

    assert missing == ["openpyxl>=3.1"]
