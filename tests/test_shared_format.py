"""Unit tests for to_shared and check_values in scripts/shared_format.py."""

import pandas as pd
import pytest

from config import MRT_FEEDER, RAPID_KL
from scripts.shared_format import COLUMNS, check_values, to_shared


def rapid_monthly(**changes) -> pd.DataFrame:
    """
    Build a 2-row Rapid KL monthly file as the Analysis step writes it.

    Inputs:
        **changes: column name -> list of 2 values, replacing the defaults

    Returns (pd.DataFrame): Analysis-format rows, not yet converted
    """
    data = {
        "route_id": ["T2000", "T3000"],
        "month": ["2026-10", "2026-10"],
        "n": [10, 4],
        "n_on_time": [9, 2],
        "n_early": [0, 1],
        "n_late": [1, 1],
        "mae_ratio": [0.1, 0.3],
        "otp": [0.9, 0.5],
        "BPI": [0.81, 0.35],
        "route_short_name": ["T200", "T300"],
        "route_long_name": ["Gombak ~ UIA", "Old ~ Route"],
    }
    data.update(changes)
    return pd.DataFrame(data)


def convert(df: pd.DataFrame) -> pd.DataFrame:
    """
    Run a Rapid KL monthly frame through to_shared then check_values.

    Inputs:
        df (pd.DataFrame): Analysis-format rows

    Returns (pd.DataFrame): checked rows in the shared format
    """
    shared = to_shared("monthly_bpi", RAPID_KL, df, "test.csv")
    return check_values("monthly_bpi", shared, "test.csv")


# --- to_shared -----------------------------------------------------------


def test_rapid_kl_route_label_built_from_names():
    df = to_shared("monthly_bpi", RAPID_KL, rapid_monthly(), "test.csv")
    assert list(df.columns) == COLUMNS["monthly_bpi"]
    assert list(df["network"]) == [RAPID_KL, RAPID_KL]
    assert list(df["route"]) == ["T200 (Gombak ~ UIA)", "T300 (Old ~ Route)"]


def test_rapid_kl_names_are_stripped_and_kept_as_text():
    # an all-digit short name is read by pandas as a number
    df = rapid_monthly(route_short_name=[" 750 ", 751])
    out = to_shared("monthly_bpi", RAPID_KL, df, "test.csv")
    assert list(out["route"]) == ["750 (Gombak ~ UIA)", "751 (Old ~ Route)"]


def test_mrt_route_is_route_id_and_names_blank():
    df = rapid_monthly().drop(columns=["route_short_name", "route_long_name"])
    out = to_shared("monthly_bpi", MRT_FEEDER, df, "test.csv")
    assert list(out["route"]) == ["T2000", "T3000"]
    assert out["route_short_name"].isna().all()


def test_old_column_names_are_renamed():
    df = pd.DataFrame(
        {
            "route_id": ["T100"],
            "stop_name": ["STOP A"],
            "month": ["2026-10"],
            "on time": [5],
            "late": [1],
            "early": [0],
        }
    )
    out = to_shared("stop_otp", MRT_FEEDER, df, "test.csv")
    assert out.loc[0, ["n_on_time", "n_early", "n_late"]].tolist() == [5, 0, 1]


@pytest.mark.parametrize("blank", ["", "   ", None])
def test_blank_rapid_kl_route_name_rejected(blank):
    df = rapid_monthly(route_long_name=["Gombak ~ UIA", blank])
    # data row 3 = 2nd data row, after the header line
    with pytest.raises(
        ValueError, match="no route_long_name; first at data row 3"
    ):
        to_shared("monthly_bpi", RAPID_KL, df, "test.csv")


def test_missing_column_rejected():
    df = rapid_monthly().drop(columns=["n"])
    with pytest.raises(ValueError, match=r"missing columns \['n'\]"):
        to_shared("monthly_bpi", RAPID_KL, df, "test.csv")


# --- check_values --------------------------------------------------------


def test_good_values_pass_and_counts_become_int():
    out = convert(rapid_monthly(n=[10.0, 4.0]))
    assert out["n"].dtype == "int64"
    assert out["n"].tolist() == [10, 4]


def test_fractional_count_rejected():
    with pytest.raises(ValueError, match="n_on_time must hold whole numbers"):
        convert(rapid_monthly(n_on_time=[3.5, 2]))


def test_negative_count_rejected():
    with pytest.raises(ValueError, match="n_late must hold whole numbers"):
        convert(rapid_monthly(n_late=[-1, 1]))


def test_zero_trips_rejected():
    with pytest.raises(ValueError, match="1 rows have n = 0"):
        convert(rapid_monthly(n=[0, 4]))


def test_zero_on_time_count_allowed():
    out = convert(rapid_monthly(n_on_time=[0, 2]))
    assert out["n_on_time"].tolist() == [0, 2]


def test_text_in_number_column_rejected():
    with pytest.raises(ValueError, match="BPI has 1 non-numeric values"):
        convert(rapid_monthly(BPI=[0.81, "abc"]))


def test_empty_cell_rejected():
    with pytest.raises(ValueError, match="empty cells"):
        convert(rapid_monthly(otp=[0.9, None]))
