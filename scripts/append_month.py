"""Add one month of Analysis output to the 3 shared data files.

Usage, from the repo root:
    python -m scripts.append_month 202610 path/to/analysis/output

The folder must hold that month's 6 files, e.g.
Rapid_kl_monthly_bpi_202610.csv. Nothing is written unless all 6 files pass
every check, and the 3 shared files are either all updated or all left as
they were.
"""

import os
import sys
import tempfile
from pathlib import Path

import pandas as pd

from scripts.shared_format import KEYS, SOURCES, check_values, to_shared

DATASET = Path(__file__).resolve().parent.parent / "dataset"
MONTH_LENGTH = 6  # YYYYMM, e.g. 202610


def append_month(
    yyyymm: str, folder: Path, data_dir: Path
) -> dict[str, pd.DataFrame]:
    """
    Add one month of Analysis output to the 3 shared files in data_dir.

    Inputs:
        yyyymm (str): month to add, e.g. "202610"
        folder (Path): folder holding that month's 6 Analysis files
        data_dir (Path): folder holding the 3 shared files

    Returns (dict[str, pd.DataFrame]): rows added, keyed by shared file name

    Raises ValueError if the month or any input file is rejected (nothing
    written), RuntimeError if writing fails.
    """
    if len(yyyymm) != MONTH_LENGTH or not yyyymm.isdigit():
        raise ValueError(f"Month must look like 202610, got {yyyymm!r}")
    month = f"{yyyymm[:4]}-{yyyymm[4:]}"

    new_rows = new_rows_for(month, yyyymm, folder, data_dir)
    write_all(new_rows, data_dir)
    return new_rows


def new_rows_for(
    month: str, yyyymm: str, folder: Path, data_dir: Path
) -> dict[str, pd.DataFrame]:
    """
    Read and check all 6 Analysis files for one month.

    Inputs:
        month (str): month as stored in the shared files, e.g. "2026-10"
        yyyymm (str): month as used in file names, e.g. "202610"
        folder (Path): folder holding the 6 Analysis files
        data_dir (Path): folder holding the 3 shared files

    Returns (dict[str, pd.DataFrame]): rows to add, keyed by shared file
        name, sorted by that file's key columns

    Raises ValueError on any problem; nothing is written in that case.
    """
    new_rows = {}
    for name, networks in SOURCES.items():
        existing = pd.read_csv(data_dir / f"{name}.csv", usecols=["month"])
        if month in set(existing["month"]):
            raise ValueError(
                f"{name}.csv already has {month}. Nothing written."
            )

        parts = []
        for network, prefix in networks.items():
            path = Path(folder) / f"{prefix}_{yyyymm}.csv"
            if not path.exists():
                raise ValueError(f"Missing {path}. Nothing written.")
            try:  # a malformed CSV raises ParserError, a ValueError too
                raw = pd.read_csv(path, keep_default_na=False, na_values=[""])
                df = to_shared(name, network, raw, path.name)
                df = check_values(name, df, path.name)
            except ValueError as e:
                raise ValueError(f"{e}. Nothing written.") from e
            other_months = set(df["month"]) - {month}
            if other_months:
                raise ValueError(
                    f"{path.name} also has rows for {sorted(other_months)}. "
                    "Nothing written."
                )
            parts.append(df)

        df = pd.concat(parts, ignore_index=True)
        dupes = int(df.duplicated(subset=KEYS[name]).sum())
        if dupes:
            raise ValueError(
                f"{name}: {dupes} duplicate rows in the new files. "
                "Nothing written."
            )
        new_rows[name] = df.sort_values(KEYS[name])
    return new_rows


def write_all(new_rows: dict[str, pd.DataFrame], data_dir: Path) -> None:
    """
    Append rows to every shared file, or change none of them.

    Each file is rebuilt in a temp file next to it, then all temps replace
    the originals. If a replace fails (e.g. the file is open in Excel), the
    files already replaced are put back from their original bytes.

    Inputs:
        new_rows (dict[str, pd.DataFrame]): rows to add, keyed by shared
            file name (from new_rows_for)
        data_dir (Path): folder holding the 3 shared files

    Returns (None)

    Raises RuntimeError if a file cannot be written; the message says
    whether the shared files were all restored.
    """
    originals, temps = {}, {}
    try:
        for name, df in new_rows.items():
            target = data_dir / f"{name}.csv"
            originals[target] = old = target.read_bytes()
            fd, tmp = tempfile.mkstemp(
                dir=target.parent, prefix=f".{name}.", suffix=".tmp"
            )
            temps[target] = Path(tmp)
            with os.fdopen(fd, "wb") as f:
                f.write(old)
                if old and not old.endswith(b"\n"):
                    f.write(b"\n")
                rows = df.to_csv(
                    header=False, index=False, lineterminator="\n"
                )
                f.write(rows.encode("utf-8"))
            os.chmod(tmp, target.stat().st_mode)

        replaced = []
        try:
            for target, tmp in temps.items():
                # listed first: restoring an untouched file is harmless
                replaced.append(target)
                os.replace(tmp, target)
        # BaseException, not Exception: Ctrl-C must also roll back
        except BaseException as e:
            stuck = restore(replaced, originals)
            if stuck:
                names = ", ".join(p.name for p in stuck)
                raise RuntimeError(
                    f"Could not write the shared files ({e}) and could not "
                    f"put back {names}. The 3 files may be out of sync. "
                    "Run: git checkout -- dataset/*.csv"
                ) from e
            if isinstance(e, OSError):
                # not a type check on input, so TypeError would be wrong
                raise RuntimeError(  # noqa: TRY004
                    f"Could not write {target.name} ({e}). "
                    "All shared files left unchanged."
                ) from e
            raise
    finally:
        for tmp in temps.values():
            tmp.unlink(missing_ok=True)


def restore(targets: list[Path], originals: dict[Path, bytes]) -> list[Path]:
    """
    Put each file back to its original bytes.

    Writes via a temp file + replace, so a file is never half-written.
    Tries every file even if one fails.

    Inputs:
        targets (list[Path]): files to restore
        originals (dict[Path, bytes]): original contents of each file

    Returns (list[Path]): files that could not be restored
    """
    stuck = []
    for target in targets:
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(
                dir=target.parent, prefix=f".{target.stem}.", suffix=".tmp"
            )
            with os.fdopen(fd, "wb") as f:
                f.write(originals[target])
            os.replace(tmp, target)
        except OSError:
            stuck.append(target)
        finally:
            if tmp:
                Path(tmp).unlink(missing_ok=True)
    return stuck


def main() -> None:
    """
    Run append_month from the command line and report the result.

    Inputs: none; reads the month and folder from sys.argv

    Returns (None): prints rows added, or exits with an error message
    """
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    yyyymm, folder = sys.argv[1], Path(sys.argv[2])

    try:
        new_rows = append_month(yyyymm, folder, DATASET)
    except (ValueError, RuntimeError) as e:
        sys.exit(f"Error: {e}")

    for name, df in new_rows.items():
        print(f"{name}.csv: added {len(df):,} rows for {yyyymm}")


if __name__ == "__main__":
    main()
