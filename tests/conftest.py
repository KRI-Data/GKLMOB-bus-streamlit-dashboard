"""Shared pytest fixtures: test data folders and a clean Streamlit cache."""

import shutil
from pathlib import Path

import pytest
import streamlit as st

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def clear_streamlit_cache():
    """
    Empty every st.cache_data cache before each test.

    Inputs: none

    Returns (None): loaders read their files again instead of reusing a
        result cached by an earlier test
    """
    st.cache_data.clear()


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """
    Copy the 3 small shared fixture files into a fresh temporary folder.

    Inputs:
        tmp_path (Path): pytest's per-test temporary folder

    Returns (Path): folder holding monthly_bpi.csv, daily_bpi.csv and
        stop_otp.csv (Aug and Sep 2026, one route per network)
    """
    return Path(shutil.copytree(FIXTURES / "shared", tmp_path / "data"))


@pytest.fixture
def month_dir(tmp_path: Path) -> Path:
    """
    Copy the 6 Analysis files for October 2026 into a temporary folder.

    Tests may edit or delete these copies freely.

    Inputs:
        tmp_path (Path): pytest's per-test temporary folder

    Returns (Path): folder holding the 6 *_202610.csv files
    """
    return Path(shutil.copytree(FIXTURES / "month_202610", tmp_path / "in"))
