"""One-off: merge every Analysis CSV in dataset/ into the 3 shared files.

Kept as a record of how monthly_bpi.csv, daily_bpi.csv and stop_otp.csv
were first built (commit a9d7930). It cannot run on the current branch:
the per-month input files it reads were deleted once the shared files
existed. To re-run it, check out the commit before they were removed:

    git switch --detach bdfa991^
    python -m scripts.build_shared_files

For new months use scripts/append_month.py instead.

Note: Daily_BPI_MRT_Feeder_relative_new.csv repeats Apr-Jun 2025 from
Daily_BPI_MRT_Feeder_relative.csv. Rows with the same key are dropped,
keeping the last copy read (4,091 rows); the printout reports the count.
"""

from pathlib import Path

import pandas as pd

from config import MRT_FEEDER, RAPID_KL
from scripts.shared_format import KEYS, SOURCES, to_shared

DATASET = Path(__file__).resolve().parent.parent / "dataset"

# Apr-Nov 2025, from before the one-file-per-month format
LEGACY = {
    "monthly_bpi": {
        RAPID_KL: ["BPI_Rapid_KL_relative.csv", "BPI_Rapid_KL_new.csv"],
        MRT_FEEDER: ["BPI_MRT_Feeder_relative.csv", "BPI_MRT_Feeder_new.csv"],
    },
    "daily_bpi": {
        RAPID_KL: [
            "Daily_BPI_Rapid_KL_relative.csv",
            "Daily_BPI_Rapid_KL_relative_new.csv",
        ],
        MRT_FEEDER: [
            "Daily_BPI_MRT_Feeder_relative.csv",
            "Daily_BPI_MRT_Feeder_relative_new.csv",
        ],
    },
    "stop_otp": {
        RAPID_KL: [
            "Stop_OTP_Rapid_KL_relative.csv",
            "Stop_OTP_Rapid_KL_new.csv",
        ],
        MRT_FEEDER: [
            "Stop_OTP_MRT_Feeder_relative.csv",
            "Stop_OTP_MRT_Feeder_new.csv",
        ],
    },
}


def build(name: str) -> None:
    """
    Merge all legacy and monthly Analysis files into one shared file.

    Inputs:
        name (str): shared file name ("monthly_bpi", "daily_bpi" or
            "stop_otp")

    Returns (None): writes dataset/<name>.csv and prints a summary
    """
    parts = []
    for network, prefix in SOURCES[name].items():
        files = [DATASET / f for f in LEGACY[name][network]]
        files += sorted(DATASET.glob(f"{prefix}_*.csv"))
        parts += [
            to_shared(name, network, pd.read_csv(f), f.name) for f in files
        ]
    df = pd.concat(parts, ignore_index=True)

    # see the module docstring: one MRT daily file repeats Apr-Jun 2025
    dupes = df.duplicated(subset=KEYS[name], keep="last")
    df = df[~dupes].sort_values(["month", *KEYS[name]])

    df.to_csv(DATASET / f"{name}.csv", index=False, lineterminator="\n")
    print(
        f"{name}.csv: {len(df):,} rows, "
        f"{df['month'].min()} to {df['month'].max()}, "
        f"{int(dupes.sum()):,} duplicates dropped"
    )


def main() -> None:
    """
    Build all 3 shared files.

    Inputs: none

    Returns (None)
    """
    for name in SOURCES:
        build(name)


if __name__ == "__main__":
    main()
