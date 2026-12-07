"""Loaders for daily_bpi.csv: one row per network, route and day."""

import pandas as pd
import streamlit as st

from config import MRT_FEEDER, RAPID_KL
from dataset.common import filter_network, read_shared


@st.cache_data
def daily() -> pd.DataFrame:
    """
    Load daily_bpi.csv.

    Inputs: none

    Returns (pd.DataFrame): one row per network, route and day
    """
    return read_shared("daily_bpi")


# --- Old function names, kept so the pages work unchanged. Delete in PR 2.
OLD_NAMES = {"route": "Route", "date": "Date"}
DAILY_COLS = ["route", "date", "month", "BPI"]


@st.cache_data
def daily_rapid_kl() -> pd.DataFrame:
    """Old name: Rapid KL daily BPI, columns Route, Date, month, BPI."""
    rows = filter_network(daily(), RAPID_KL)
    return rows[DAILY_COLS].rename(columns=OLD_NAMES)


@st.cache_data
def daily_mrt_feeder() -> pd.DataFrame:
    """Old name: MRT Feeder daily BPI, columns Route, Date, month, BPI."""
    rows = filter_network(daily(), MRT_FEEDER)
    return rows[DAILY_COLS].rename(columns=OLD_NAMES)
