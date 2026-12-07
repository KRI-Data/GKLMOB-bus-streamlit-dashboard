"""Regression tests: each old loader name returns the same table as before.

The pages still call these names (the "Delete in PR 2" shims), so their
columns, order and values must not change. Expected values below are
worked out by hand from tests/fixtures/shared.
"""

from pathlib import Path

import pandas as pd
import pytest

import dataset.common
from dataset import daily_bpi, monthly_bpi, stop_otp

RAPID_ROUTE = "T200 (Gombak ~ UIA)"


@pytest.fixture(autouse=True)
def use_fixture_data(monkeypatch: pytest.MonkeyPatch, data_dir: Path):
    """
    Point read_shared at the fixture copy instead of the real dataset/.

    Inputs:
        monkeypatch (pytest.MonkeyPatch): undoes the change after the test
        data_dir (Path): folder with the 3 fixture shared files

    Returns (None)
    """
    monkeypatch.setattr(dataset.common, "DATA_DIR", data_dir)


def test_ratio_rapid_kl():
    expected = pd.DataFrame(
        {
            "route_short_name": ["T200", "T200"],
            "route_long_name": ["Gombak ~ UIA", "Gombak ~ UIA"],
            "month": ["2026-08", "2026-09"],
            "n": [20, 8],
            "n_on_time": [15, 6],
            "n_early": [3, 1],
            "n_late": [2, 1],
            "ratio_on_time": [0.75, 0.75],
            "ratio_early": [0.15, 0.125],
            "ratio_late": [0.1, 0.125],
        }
    )
    pd.testing.assert_frame_equal(monthly_bpi.ratio_rapid_kl(), expected)


def test_ratio_mrt_feeder():
    expected = pd.DataFrame(
        {
            "route_id": ["T100", "T100"],
            "month": ["2026-08", "2026-09"],
            "n": [10, 4],
            "n_on_time": [8, 3],
            "n_early": [1, 0],
            "n_late": [1, 1],
            "ratio_on_time": [0.8, 0.75],
            "ratio_early": [0.1, 0.0],
            "ratio_late": [0.1, 0.25],
        }
    )
    pd.testing.assert_frame_equal(monthly_bpi.ratio_mrt_feeder(), expected)


def test_bpi_rapid_kl_caps_rmae_at_one():
    expected = pd.DataFrame(
        {
            "route_short_name": ["T200", "T200"],
            "route_long_name": ["Gombak ~ UIA", "Gombak ~ UIA"],
            "rMAE": [1.0, 0.4],  # mae_ratio 1.5 is capped at 1
            "OTP": [0.75, 0.75],
            "month": ["2026-08", "2026-09"],
            "BPI": [0.0, 0.45],
        }
    )
    pd.testing.assert_frame_equal(monthly_bpi.bpi_rapid_kl(), expected)


def test_bpi_mrt_feeder():
    expected = pd.DataFrame(
        {
            "route_id": ["T100", "T100"],
            "rMAE": [0.1, 0.2],
            "OTP": [0.8, 0.75],
            "month": ["2026-08", "2026-09"],
            "BPI": [0.72, 0.6],
        }
    )
    pd.testing.assert_frame_equal(monthly_bpi.bpi_mrt_feeder(), expected)


def test_unique_months_sorted():
    assert list(monthly_bpi.unique_months()) == ["2026-08", "2026-09"]


def test_daily_rapid_kl():
    expected = pd.DataFrame(
        {
            "Route": [RAPID_ROUTE, RAPID_ROUTE],
            "Date": ["2026-08-31", "2026-09-01"],
            "month": ["2026-08", "2026-09"],
            "BPI": [0.0, 0.45],
        }
    )
    pd.testing.assert_frame_equal(daily_bpi.daily_rapid_kl(), expected)


def test_daily_mrt_feeder():
    expected = pd.DataFrame(
        {
            "Route": ["T100", "T100"],
            "Date": ["2026-08-31", "2026-09-01"],
            "month": ["2026-08", "2026-09"],
            "BPI": [0.7, 0.6],
        }
    )
    pd.testing.assert_frame_equal(daily_bpi.daily_mrt_feeder(), expected)


def test_stop_rapid_kl():
    expected = pd.DataFrame(
        {
            "route_id": [RAPID_ROUTE, "T300 (Old ~ Route)", RAPID_ROUTE],
            "stop_name": ["STOP B", "STOP C", "STOP B"],
            "month": ["2026-08", "2026-08", "2026-09"],
            "on time": [15, 1, 6],
            "early": [3, 0, 1],
            "late": [2, 0, 1],
            "total": [20, 1, 8],
            "ratio_on_time": [0.75, 1.0, 0.75],
            "ratio_early": [0.15, 0.0, 0.125],
            "ratio_late": [0.1, 0.0, 0.125],
        }
    )
    pd.testing.assert_frame_equal(stop_otp.stop_rapid_kl(), expected)


def test_stop_mrt_feeder():
    expected = pd.DataFrame(
        {
            "route_id": ["T100", "T100"],
            "stop_name": ["STOP A", "STOP A"],
            "month": ["2026-08", "2026-09"],
            "on time": [8, 3],
            "early": [1, 0],
            "late": [1, 1],
            "total": [10, 4],
            "ratio_on_time": [0.8, 0.75],
            "ratio_early": [0.1, 0.0],
            "ratio_late": [0.1, 0.25],
        }
    )
    pd.testing.assert_frame_equal(stop_otp.stop_mrt_feeder(), expected)


def test_list_route_only_latest_month():
    # T300 only ran in August, so it is not offered (review item 4)
    assert list(stop_otp.list_route()) == ["T100", RAPID_ROUTE]


def test_cache_is_cleared_between_tests(data_dir: Path):
    # the autouse fixture in conftest.py must stop results leaking
    (data_dir / "monthly_bpi.csv").write_text(
        "network,route_id,route,route_short_name,route_long_name,month,"
        "n,n_on_time,n_early,n_late,otp,mae_ratio,BPI\n"
        "MRT Feeder,T999,T999,,,2027-01,1,1,0,0,1.0,0.0,1.0\n"
    )
    assert list(monthly_bpi.unique_months()) == ["2027-01"]
