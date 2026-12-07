"""Helpers shared by the loaders in BPI_dt.py, Daily_bpi.py and Stop_dt.py."""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent
RATIO_DECIMALS = 4


def read_shared(name: str) -> pd.DataFrame:
    """
    Read one of the 3 shared data files.

    Inputs:
        name (str): "monthly_bpi", "daily_bpi" or "stop_otp"

    Returns (pd.DataFrame): the file's rows, both networks
    """
    return pd.read_csv(DATA_DIR / f"{name}.csv")


def add_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add the share of on-time, early and late trips to each row.

    Inputs:
        df (pd.DataFrame): rows with n, n_on_time, n_early and n_late

    Returns (pd.DataFrame): the same frame with ratio_on_time,
        ratio_early and ratio_late (count / n, rounded to 4 dp)
    """
    for ratio, count in [
        ("ratio_on_time", "n_on_time"),
        ("ratio_early", "n_early"),
        ("ratio_late", "n_late"),
    ]:
        df[ratio] = (df[count] / df["n"]).round(RATIO_DECIMALS)
    return df


def filter_network(df: pd.DataFrame, network: str) -> pd.DataFrame:
    """
    Keep the rows of one network.

    Inputs:
        df (pd.DataFrame): rows with a network column
        network (str): RAPID_KL or MRT_FEEDER, from config.py

    Returns (pd.DataFrame): matching rows, index reset to 0, 1, 2...
    """
    return df[df["network"] == network].reset_index(drop=True)
