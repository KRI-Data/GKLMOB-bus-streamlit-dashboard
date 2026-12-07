# Tests

```bash
uv run pytest          # all 44 tests, under 1 second
uv run pytest -v       # one line per test
uv run pytest tests/test_append_month.py -k locked   # one file / matching names
```

The tests never read or write the real files in `dataset/`. They use the small
files in `fixtures/`, copied into a fresh temporary folder for every test.

## Files

| File | Tests | What it covers |
|---|---|---|
| `conftest.py` | — | Shared setup used by all tests (see below) |
| `test_loaders.py` | 11 | The 10 loader functions the pages call return exactly the expected table |
| `test_shared_format.py` | 15 | `to_shared` and `check_values`: converting and checking one Analysis file |
| `test_append_month.py` | 18 | `append_month` end to end: adding a month, refusing bad input, safe writes, command line |

## Test data (`fixtures/`)

Small enough to check every expected value by hand.

- `fixtures/shared/`: the 3 shared files with Aug and Sep 2026, one route
  per network:
  - Rapid KL `T200 (Gombak ~ UIA)`
  - MRT `T100`
  - Rapid KL `T300 (Old ~ Route)`, in `stop_otp.csv` for August only, to
    test the route picker.

  Its Aug `mae_ratio` is 1.5, to test the cap at 1.
- `fixtures/month_202610/`: the 6 files for a fake October 2026, in the
  format the R pipeline writes (`on time`/`late`/`early` columns, Rapid KL
  name columns). Adding it gives 2 monthly, 3 daily and 2 stop rows.

## Setup in `conftest.py`

- **`clear_streamlit_cache`** (runs before every test): calls
  `st.cache_data.clear()`. Without it a loader would return the table cached
  by an earlier test instead of reading the test's own files.
- **`data_dir`**: a temporary copy of `fixtures/shared/`.
- **`month_dir`**: a temporary copy of `fixtures/month_202610/`. Tests may edit
  or delete these files freely.

`test_loaders.py` points the loaders at `data_dir` by replacing
`dataset.common.DATA_DIR` with pytest's `monkeypatch`, which puts it back after
each test.

## What is tested

### Loaders (`test_loaders.py`)

| Test | Checks |
|---|---|
| `test_ratio_rapid_kl`, `test_ratio_mrt_feeder` | Trip counts and on-time/early/late ratios, by route |
| `test_bpi_rapid_kl_caps_rmae_at_one`, `test_bpi_mrt_feeder` | rMAE, OTP, BPI; `mae_ratio` above 1 is shown as 1 |
| `test_unique_months_sorted` | Months for the month slider, oldest first |
| `test_daily_rapid_kl`, `test_daily_mrt_feeder` | Daily BPI with the old `Route`/`Date` column names |
| `test_stop_rapid_kl`, `test_stop_mrt_feeder` | Stop counts with the old `on time`/`total` names and ratios |
| `test_list_route_only_latest_month` | Route picker lists only routes in the latest month (current behaviour, review item 4) |
| `test_cache_is_cleared_between_tests` | The cache-clearing setup works |

Each expected table is written out in full, so a changed column, order or value
fails the test.

### Converting and checking one file (`test_shared_format.py`)

| Test | Checks |
|---|---|
| `test_rapid_kl_route_label_built_from_names` | Rapid KL `route` = `short (long)`; output columns in order |
| `test_rapid_kl_names_are_stripped_and_kept_as_text` | Spaces trimmed; all-digit names (read as numbers) still work |
| `test_mrt_route_is_route_id_and_names_blank` | MRT `route` = `route_id`; name columns blank |
| `test_old_column_names_are_renamed` | `on time`/`early`/`late` become `n_on_time`/`n_early`/`n_late` |
| `test_blank_rapid_kl_route_name_rejected` (×3) | Empty, spaces-only or missing name is refused, with the row number |
| `test_missing_column_rejected` | A missing column is refused and named |
| `test_good_values_pass_and_counts_become_int` | Good rows pass; counts stored as whole numbers |
| `test_fractional_count_rejected` | A count of 3.5 is refused |
| `test_negative_count_rejected` | A count of -1 is refused |
| `test_zero_trips_rejected` | `n = 0` is refused (ratios would divide by zero) |
| `test_zero_on_time_count_allowed` | 0 on-time trips is fine |
| `test_text_in_number_column_rejected` | `"abc"` in `BPI` is refused |
| `test_empty_cell_rejected` | An empty `otp` is refused |

### Adding a month (`test_append_month.py`)

**Success**

| Test | Checks |
|---|---|
| `test_good_month_is_added` | Right number of rows added to each file; files end with a newline; no temp files left |
| `test_dashboard_sees_new_month` | After adding, the month slider includes 2026-10 |
| `test_missing_final_newline_does_not_glue_rows` | A shared file without a final newline doesn't merge two rows |

**Refused input.** Each test also checks that all 3 shared files are byte-for-byte unchanged.

| Test | Checks |
|---|---|
| `test_bad_month_format` (×4) | `2026`, `2026-10`, `abcdef`, `2026100` |
| `test_month_already_loaded` | The same month twice |
| `test_missing_file` | One of the 6 files absent |
| `test_file_with_a_second_month` | A file that also has September rows |
| `test_duplicate_rows` | The same route and date twice |
| `test_bad_value_names_file_and_says_nothing_written` | Errors from `check_values` name the file and say nothing was written |

**Write failures (all 3 files or none)**

These replace `os.replace`, the call that swaps each new file into place, so
that it fails partway through.

| Test | Checks |
|---|---|
| `test_locked_file_leaves_all_files_unchanged` | 2nd file locked (e.g. open in Excel): 1st file is put back, all unchanged |
| `test_ctrl_c_while_writing_rolls_back` | Ctrl-C partway: files put back, then Ctrl-C is passed on |
| `test_failed_restore_is_reported` | Putting a file back also fails: error says files may be out of sync |

**Command line**

| Test | Checks |
|---|---|
| `test_main_prints_rows_added` | Success prints rows added per file |
| `test_main_wrong_arguments_prints_usage` | Wrong number of arguments prints the usage text |
| `test_main_error_exits_with_message` | An error exits with `Error: ...`, no traceback |

## Not tested

- Pages and charts (`sections/`, `graphs/`). To check them, run the app.
- The real data in `dataset/`. The tests check the code, not the numbers.
- Whether the BPI values themselves are correct. They come from the R pipeline.

## Adding a test

Put it in the file for the code it tests. Use the `data_dir` / `month_dir`
fixtures rather than real files, and `pytest.raises(ValueError, match="...")`
to check an error and its message.
