import argparse
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import pandas as pd
from community_database_loader import get_database_info, load_from_file
from downloader import download_and_extract_zip
from loguru import logger

MAX_VOTES = 255  # Each vote count occupies one unsigned byte.


def write_blocklists(
    df: pd.DataFrame,
    output: Path,
    strict_min_negative: int,
) -> tuple[int, int]:
    candidates = df[df["Number"].between(70_000_000_000, 79_999_999_999)]
    candidates = candidates.drop_duplicates().drop_duplicates(subset="Number", keep=False)

    negative = candidates["Negative Ratings"]
    positive = candidates["Positive Ratings"]
    neutral = candidates["Neutral Ratings"]

    spam = candidates[negative > positive + neutral].sort_values("Number")
    strict = spam[spam["Negative Ratings"] >= strict_min_negative]

    spam[["Number"]].to_csv(output.with_name("spam.csv"), index=False)
    strict[["Number"]].to_csv(output.with_name("spam_strict.csv"), index=False)
    return len(spam), len(strict)


def create_database(folder: Path, output: Path, strict_min_negative: int = 3) -> str:
    version, expected_count = get_database_info(folder / "data_slice_info.dat")
    logger.info("Reading database version {} ({:,} records)", version, expected_count)

    all_data = []
    for path in folder.iterdir():
        if re.fullmatch(r"data_slice_[0-9]+\.dat", path.name):
            all_data.extend(load_from_file(path, version))

    if len(all_data) != expected_count:
        raise ValueError(f"Expected {expected_count:,} records, got {len(all_data):,}")

    df = pd.DataFrame(
        all_data,
        columns=[
            "Number",
            "Positive Ratings",
            "Negative Ratings",
            "Neutral Ratings",
            "Unknown Data",
            "Category",
        ],
    )
    df.to_csv(output, index=False)
    standard, strict = write_blocklists(df, output, strict_min_negative)
    df.sample(min(20, len(df))).to_csv(
        output.with_name(f"example_{output.name}"),
        index=False,
    )
    logger.info("Wrote CSV files to {}", output.parent)
    return (
        f"Database version {version} ({expected_count:,} source records)\n\n"
        f"- `spam.csv` — {standard:,} numbers\n"
        f"- `spam_strict.csv` — {strict:,} numbers\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("link")
    parser.add_argument("folder_path", type=Path)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--release-notes", type=Path)
    parser.add_argument("--strict-min-negative", type=int, default=3, metavar="N")
    args = parser.parse_args()
    if not 1 <= args.strict_min_negative <= MAX_VOTES:
        parser.error("--strict-min-negative must be between 1 and 255")
    if args.output_csv.name in {"spam.csv", "spam_strict.csv"}:
        parser.error("output_csv must be distinct from the blocklist filenames")
    args.folder_path.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.folder_path) as staging:
        folder = Path(staging)
        download_and_extract_zip(args.link, folder)
        notes = create_database(folder, args.output_csv, args.strict_min_negative)
        logger.info(notes)
        if args.release_notes:
            args.release_notes.write_text(notes, encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, BadZipFile, RuntimeError) as exc:
        logger.error("Database conversion failed: {}", exc)
        raise SystemExit(1) from None
