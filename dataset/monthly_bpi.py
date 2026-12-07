"""Loaders for monthly_bpi.csv: one row per network, route and month."""

import pandas as pd
import streamlit as st

from config import MRT_FEEDER, RAPID_KL
from dataset.common import add_ratios, filter_network, read_shared


@st.cache_data
def monthly() -> pd.DataFrame:
    """
    Load monthly_bpi.csv with trip ratios and capped delay ratio added.

    Inputs: none

    Returns (pd.DataFrame): one row per network, route and month; otp is
        renamed OTP and rMAE is mae_ratio capped at 1
    """
    df = add_ratios(read_shared("monthly_bpi"))
    df["rMAE"] = df["mae_ratio"].clip(upper=1)
    return df.rename(columns={"otp": "OTP"})


@st.cache_data
def months() -> list[str]:
    """
    List the months in the data, oldest first.

    Inputs: none

    Returns (list[str]): months as "YYYY-MM"
    """
    return sorted(monthly()["month"].unique())


# --- Old function names, kept so the pages work unchanged. Delete in PR 2.
RATIO_COLS = [
    "month",
    "n",
    "n_on_time",
    "n_early",
    "n_late",
    "ratio_on_time",
    "ratio_early",
    "ratio_late",
]
RAPID_NAME_COLS = ["route_short_name", "route_long_name"]
BPI_COLS = ["rMAE", "OTP", "month", "BPI"]


@st.cache_data
def ratio_rapid_kl() -> pd.DataFrame:
    """Old name: Rapid KL trip counts and ratios, by route name."""
    return filter_network(monthly(), RAPID_KL)[[*RAPID_NAME_COLS, *RATIO_COLS]]


@st.cache_data
def ratio_mrt_feeder() -> pd.DataFrame:
    """Old name: MRT Feeder trip counts and ratios, by route_id."""
    return filter_network(monthly(), MRT_FEEDER)[["route_id", *RATIO_COLS]]


@st.cache_data
def bpi_rapid_kl() -> pd.DataFrame:
    """Old name: Rapid KL rMAE, OTP and BPI, by route name."""
    return filter_network(monthly(), RAPID_KL)[[*RAPID_NAME_COLS, *BPI_COLS]]


@st.cache_data
def bpi_mrt_feeder() -> pd.DataFrame:
    """Old name: MRT Feeder rMAE, OTP and BPI, by route_id."""
    return filter_network(monthly(), MRT_FEEDER)[["route_id", *BPI_COLS]]


def unique_months() -> list[str]:
    """Old name for months()."""
    return months()
