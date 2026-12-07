"""Loaders for stop_otp.csv: one row per network, route, stop and month."""

import pandas as pd
import streamlit as st

from config import MRT_FEEDER, RAPID_KL
from dataset.common import add_ratios, filter_network, read_shared


@st.cache_data
def stops() -> pd.DataFrame:
    """
    Load stop_otp.csv with trip totals and ratios added.

    Inputs: none

    Returns (pd.DataFrame): one row per network, route, stop and month,
        with n (trips at the stop) and the three ratio columns
    """
    df = read_shared("stop_otp")
    df["n"] = df["n_on_time"] + df["n_early"] + df["n_late"]
    return add_ratios(df)


@st.cache_data
def routes() -> list[str]:
    """
    List the routes running in the latest month, for the route picker.

    Inputs: none

    Returns (list[str]): route labels, sorted
    """
    df = stops()
    latest = df["month"] == df["month"].max()
    return sorted(df.loc[latest, "route"].unique())


# --- Old function names, kept so the pages work unchanged. Delete in PR 2.
OLD_NAMES = {
    "route": "route_id",
    "n_on_time": "on time",
    "n_early": "early",
    "n_late": "late",
    "n": "total",
}
OLD_COLS = [
    "route_id",
    "stop_name",
    "month",
    "on time",
    "early",
    "late",
    "total",
    "ratio_on_time",
    "ratio_early",
    "ratio_late",
]


def _old_format(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rename stop rows to the old column names the pages expect.

    Inputs:
        df (pd.DataFrame): rows from stops()

    Returns (pd.DataFrame): the OLD_COLS columns; route_id holds the
        route label, not the raw route_id
    """
    return df.drop(columns="route_id").rename(columns=OLD_NAMES)[OLD_COLS]


@st.cache_data
def stop_rapid_kl() -> pd.DataFrame:
    """Old name: Rapid KL stop counts and ratios in the old format."""
    return _old_format(filter_network(stops(), RAPID_KL))


@st.cache_data
def stop_mrt_feeder() -> pd.DataFrame:
    """Old name: MRT Feeder stop counts and ratios in the old format."""
    return _old_format(filter_network(stops(), MRT_FEEDER))


def list_route() -> list[str]:
    """Old name for routes()."""
    return routes()
