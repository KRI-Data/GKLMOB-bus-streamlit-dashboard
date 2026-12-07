"""Integration tests for scripts/append_month.py, run on temporary copies.

data_dir holds Aug + Sep 2026 shared files; month_dir holds 6 Analysis
files for Oct 2026 (2 + 3 + 2 new rows). See tests/fixtures/.
"""

import os
import sys
from pathlib import Path

import pandas as pd
import pytest

import dataset.common
from dataset import monthly_bpi
from scripts import append_month as am

SHARED = ["monthly_bpi", "daily_bpi", "stop_otp"]


def snapshot(folder: Path) -> dict[str, bytes]:
    """
    Read every file in a folder, including hidden temp files.

    Inputs:
        folder (Path): folder to read

    Returns (dict[str, bytes]): file name -> contents
    """
    return {p.name: p.read_bytes() for p in folder.iterdir()}


def fail_on_call(monkeypatch, number: int, error: BaseException, then=None):
    """
    Make os.replace raise `error` on its `number`-th call.

    Inputs:
        monkeypatch (pytest.MonkeyPatch): restores os.replace afterwards
        number (int): which call fails (1 = first)
        error (BaseException): what to raise
        then (BaseException | None): if given, every later call raises it

    Returns (None)
    """
    real_replace = os.replace
    calls = {"count": 0}

    def fake_replace(src, dst):
        calls["count"] += 1
        if calls["count"] == number:
            raise error
        if then is not None and calls["count"] > number:
            raise then
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", fake_replace)


# --- success -------------------------------------------------------------


def test_good_month_is_added(data_dir, month_dir):
    before = {n: len(pd.read_csv(data_dir / f"{n}.csv")) for n in SHARED}

    added = am.append_month("202610", month_dir, data_dir)

    assert {n: len(df) for n, df in added.items()} == {
        "monthly_bpi": 2,
        "daily_bpi": 3,
        "stop_otp": 2,
    }
    for name in SHARED:
        path = data_dir / f"{name}.csv"
        df = pd.read_csv(path)
        assert len(df) == before[name] + len(added[name])
        assert (df["month"] == "2026-10").sum() == len(added[name])
        assert path.read_bytes().endswith(b"\n")
    assert not list(data_dir.glob(".*.tmp"))


def test_dashboard_sees_new_month(monkeypatch, data_dir, month_dir):
    am.append_month("202610", month_dir, data_dir)
    monkeypatch.setattr(dataset.common, "DATA_DIR", data_dir)
    assert list(monthly_bpi.unique_months()) == [
        "2026-08",
        "2026-09",
        "2026-10",
    ]


def test_missing_final_newline_does_not_glue_rows(data_dir, month_dir):
    path = data_dir / "daily_bpi.csv"
    path.write_bytes(path.read_bytes().rstrip(b"\n"))
    am.append_month("202610", month_dir, data_dir)
    assert len(pd.read_csv(path)) == 4 + 3


# --- rejected input: nothing written -------------------------------------


def assert_rejected(data_dir, month_dir, match, yyyymm="202610"):
    """
    Check append_month raises ValueError and leaves data_dir unchanged.

    Inputs:
        data_dir (Path): shared files folder
        month_dir (Path): Analysis files folder
        match (str): regex the error message must contain
        yyyymm (str): month argument

    Returns (None)
    """
    before = snapshot(data_dir)
    with pytest.raises(ValueError, match=match):
        am.append_month(yyyymm, month_dir, data_dir)
    assert snapshot(data_dir) == before


@pytest.mark.parametrize("bad", ["2026", "2026-10", "abcdef", "2026100"])
def test_bad_month_format(data_dir, month_dir, bad):
    assert_rejected(data_dir, month_dir, "Month must look like", bad)


def test_month_already_loaded(data_dir, month_dir):
    am.append_month("202610", month_dir, data_dir)
    assert_rejected(data_dir, month_dir, "already has 2026-10")


def test_missing_file(data_dir, month_dir):
    (month_dir / "MRT_daily_bpi_202610.csv").unlink()
    assert_rejected(data_dir, month_dir, "Missing .*MRT_daily_bpi_202610")


def test_file_with_a_second_month(data_dir, month_dir):
    path = month_dir / "MRT_daily_bpi_202610.csv"
    with path.open("a") as f:
        f.write("T100,2026-09-30,2026-09,0.5\n")
    assert_rejected(data_dir, month_dir, r"also has rows for \['2026-09'\]")


def test_duplicate_rows(data_dir, month_dir):
    path = month_dir / "MRT_daily_bpi_202610.csv"
    with path.open("a") as f:
        f.write("T100,2026-10-01,2026-10,0.9\n")
    assert_rejected(data_dir, month_dir, "1 duplicate rows")


def test_bad_value_names_file_and_says_nothing_written(data_dir, month_dir):
    path = month_dir / "MRT_monthly_bpi_202610.csv"
    path.write_text(
        path.read_text().replace("T100,2026-10,5,", "T100,2026-10,0,")
    )
    assert_rejected(
        data_dir,
        month_dir,
        r"MRT_monthly_bpi_202610.csv: .*n = 0.*Nothing written",
    )


# --- write failures: all three files or none -----------------------------


def test_locked_file_leaves_all_files_unchanged(
    monkeypatch, data_dir, month_dir
):
    before = snapshot(data_dir)
    fail_on_call(monkeypatch, 2, PermissionError("file is open in Excel"))

    with pytest.raises(RuntimeError, match="All shared files left unchanged"):
        am.append_month("202610", month_dir, data_dir)
    assert snapshot(data_dir) == before


def test_ctrl_c_while_writing_rolls_back(monkeypatch, data_dir, month_dir):
    before = snapshot(data_dir)
    fail_on_call(monkeypatch, 2, KeyboardInterrupt())

    with pytest.raises(KeyboardInterrupt):
        am.append_month("202610", month_dir, data_dir)
    assert snapshot(data_dir) == before


def test_failed_restore_is_reported(monkeypatch, data_dir, month_dir):
    # 1st file replaced, 2nd fails, and putting the 1st back fails too
    fail_on_call(
        monkeypatch, 2, PermissionError("locked"), then=OSError("disk")
    )

    with pytest.raises(RuntimeError, match="may be out of sync"):
        am.append_month("202610", month_dir, data_dir)
    assert not list(data_dir.glob(".*.tmp"))


# --- command line ---------------------------------------------------------


def run_main(monkeypatch, data_dir, *args):
    """
    Call main() as if run from the command line, writing to data_dir.

    Inputs:
        monkeypatch (pytest.MonkeyPatch): sets sys.argv and DATASET
        data_dir (Path): used instead of the real dataset/ folder
        *args (str): command-line arguments after the script name

    Returns (None)
    """
    monkeypatch.setattr(sys, "argv", ["append_month.py", *args])
    monkeypatch.setattr(am, "DATASET", data_dir)
    am.main()


def test_main_prints_rows_added(monkeypatch, capsys, data_dir, month_dir):
    run_main(monkeypatch, data_dir, "202610", str(month_dir))
    assert (
        "monthly_bpi.csv: added 2 rows for 202610" in capsys.readouterr().out
    )


def test_main_wrong_arguments_prints_usage(monkeypatch, data_dir):
    with pytest.raises(SystemExit) as exit_info:
        run_main(monkeypatch, data_dir, "202610")
    assert "Usage" in str(exit_info.value.code)


def test_main_error_exits_with_message(monkeypatch, data_dir, month_dir):
    with pytest.raises(SystemExit) as exit_info:
        run_main(monkeypatch, data_dir, "2026", str(month_dir))
    assert str(exit_info.value.code).startswith("Error: Month must look like")
