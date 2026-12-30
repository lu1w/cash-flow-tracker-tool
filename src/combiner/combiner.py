import glob
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

# Support import from project root
project_root = str(Path(__file__).parent.parent.parent)
sys.path.append(project_root)
from src.config.config import FileConfig, PipelineConfig
from src.models.transaction_entry_model import TransactionEntryFieldAlias, TransactionEntryModel
from src.utils.file_io_util import read_csv, write_csv
from src.utils.logger import logger


def merge_by_month():
    """
    Group CSV files by the YYYY-MM pattern found in their filenames,
    and merges matching months into individual sorted files.

    Reads and writes `TransactionEntryModel` rows, so every row is validated
    and the monthly file always has the model's schema with current columns.
    """
    search_path = Path(FileConfig.CATEGORIZED_DATA_DIR)
    all_files = list(search_path.rglob("*.csv"))

    if not all_files:
        logger.error(f"No categorized CSV files found with path '{search_path}'")
        return

    monthly_files: defaultdict[str, list[Path]] = defaultdict(list)
    # `(` without backslack captures the string that it's surrounding as a group
    # `(?: ... )` is used to group the logic for OR relationship, without capturing a group
    # `\d` means any digits
    # `\.` means the character dot, not "matching any character" in regex
    # `$‌` anchors the end of the string
    month_regex = re.compile(r"\((20\d{2}-(?:0[1-9]|1[0-2]))\)\.csv$")

    for file_path in all_files:
        match = month_regex.search(file_path.name)

        if not match:
            logger.warning(f"Skipping file without `(YYYY-MM).csv` pattern in the filename: {file_path.name}")
        elif not PipelineConfig.is_allowed_year_month(yyyymm := match.group(1)):
            logger.info(f"Skipping file that is not allowed based on configuration: {file_path.name}")
        else:
            monthly_files[yyyymm].append(file_path)

    # Process each month individually
    for month_key, files in monthly_files.items():
        logger.info(f"Processing Group [{month_key}] with {len(files)} files...")
        entries: list[TransactionEntryModel] = []

        for file in files:
            try:
                entries.extend(read_csv(file, TransactionEntryModel))
            except Exception:
                # read_csv() already logged the full validation error
                logger.warning(f"Skipping file due to read error: {file.name}")
                raise

        if not entries:
            logger.warning(f"No valid data for month {month_key}. Skipping combination.")
            continue

        entries.sort(key=lambda entry: entry.date, reverse=True)

        final_output_path = Path(FileConfig.OUTPUT_MONTHLY_DATA_DIR) / f"{month_key}.csv"
        write_csv(final_output_path, entries)
        logger.info(f"Saved monthly file to: {final_output_path}")


def merge_by_month_v1():  # before pydantic models
    """
    Group CSV files by the YYYY-MM pattern found in their filenames,
    and merges matching months into individual sorted files.
    """
    search_path = os.path.join(FileConfig.CATEGORIZED_DATA_DIR, "**", "*.csv")
    all_files = glob.glob(search_path, recursive=True)

    if not all_files:
        logger.error(f"No categorized CSV files found with path '{search_path}'")
        return

    monthly_files: defaultdict[str, list[str]] = defaultdict(list)
    month_regex = re.compile(r"^.*\((20\d{2}-(?:0[1-9]|1[0-2]))\)\.csv$")

    for file_path in all_files:
        filename = os.path.basename(file_path)
        match = month_regex.search(filename)

        if match:
            yyyymm = match.group(1)
            monthly_files[yyyymm].append(file_path)
        else:
            logger.warning(f"Skipping file without `(YYYY-MM).csv` pattern in the filename: {filename}")

    # Ensure output directory exists before writing files
    os.makedirs(FileConfig.OUTPUT_MONTHLY_DATA_DIR, exist_ok=True)

    # Process each month individually
    for month_key, files in monthly_files.items():
        logger.info(f"Processing Group [{month_key}] with {len(files)} files...")
        df_list = []

        for file in files:
            try:
                df = pd.read_csv(file)
                if TransactionEntryFieldAlias.DATE not in df.columns:
                    logger.warning(
                        f"Column '{TransactionEntryFieldAlias.DATE}' missing in {os.path.basename(file)}. Skipping."
                    )
                    continue
                df_list.append(df)
            except Exception as e:
                logger.exception(f"Error reading {os.path.basename(file)}: {e}")
                raise

        if not df_list:
            logger.warning(f"No valid data for month {month_key}. Skipping combination.")
            continue

        # Concatenate, parse dates, and sort the monthly block
        combined_df = pd.concat(df_list, ignore_index=True)
        combined_df[TransactionEntryFieldAlias.DATE] = pd.to_datetime(
            combined_df[TransactionEntryFieldAlias.DATE],
            format="mixed",  # `mixed` since some accounts have time information, and some doesn't
            errors="raise",  # or `coerce` to treat bad value as NaT instead of failing the script
        )
        combined_df = combined_df.sort_values(by=TransactionEntryFieldAlias.DATE, ascending=False)

        final_filename = f"{month_key}.csv"
        final_output_path = os.path.join(FileConfig.OUTPUT_MONTHLY_DATA_DIR, final_filename)

        combined_df.to_csv(final_output_path, index=False)
        logger.info(f"Saved monthly file to: {final_output_path}")


# --- RUN EXECUTION ---
if __name__ == "__main__":
    merge_by_month()
