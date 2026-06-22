from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def verify_dataset(path: Path) -> int:
    df = pd.read_csv(path)

    required_columns = {"text", "label"}
    missing = required_columns.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    row_count = len(df)
    label_counts = df["label"].value_counts(dropna=False)

    print(f"Rows: {row_count}")
    print("Label counts:")
    print(label_counts.to_string())

    if row_count < 200:
        print("WARNING: dataset has fewer than 200 rows.")

    largest_share = (label_counts.max() / row_count) if row_count else 0.0
    if largest_share > 0.70:
        print("WARNING: one label accounts for more than 70% of the dataset.")

    if df["text"].isna().any():
        print("WARNING: some rows have missing text.")

    if df["label"].isna().any():
        print("WARNING: some rows have missing labels.")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a TakeMeter CSV.")
    parser.add_argument("csv_path", type=Path, help="Path to the labeled CSV.")
    args = parser.parse_args()
    return verify_dataset(args.csv_path)


if __name__ == "__main__":
    raise SystemExit(main())
