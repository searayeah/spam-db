import argparse
import os
import re
import shutil
from pathlib import Path

import pandas as pd
from community_database_loader import get_database_size, load_from_file
from downloader import download_and_extract_zip


def write_blocklists(df, output_csv, strict_min_negative):
    """Write the YACB negative majority list and a stricter subset for SpamBlocker."""
    output = Path(output_csv)
    candidates = df[df["Number"].between(70_000_000_000, 79_999_999_999)]

    # Collapse identical rows, then discard conflicting records before checking votes.
    candidates = candidates.drop_duplicates().drop_duplicates(subset="Number", keep=False)
    negative = candidates["Negative Ratings"]
    spam = candidates[
        negative > candidates["Positive Ratings"] + candidates["Neutral Ratings"]
    ].sort_values("Number")
    strict = spam[spam["Negative Ratings"] >= strict_min_negative]

    standard_path = output.with_name("spam.csv")
    spam[["Number"]].to_csv(standard_path, index=False)
    strict[["Number"]].to_csv(output.with_name("spam_strict.csv"), index=False)
    # Preserve the download URL used by the existing Fork workflow on the phone.
    shutil.copyfile(standard_path, output.with_name(f"filtered_{output.name}"))
    print(f"Spam numbers: {len(spam):,} standard, {len(strict):,} strict")


def create_database(folder_path, output_csv, strict_min_negative=3):
    all_data = []

    for file_name in os.listdir(folder_path):
        if re.match(r"^data_slice_\d+\.dat$", file_name):
            file_path = os.path.join(folder_path, file_name)

            numbers, pos_counts, neg_counts, neu_counts, unknowns, categories = (
                load_from_file(file_path)
            )

            for i in range(len(numbers)):
                all_data.append(
                    [
                        numbers[i],
                        pos_counts[i],
                        neg_counts[i],
                        neu_counts[i],
                        unknowns[i],
                        categories[i],
                    ],
                )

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
    info_path = os.path.join(folder_path, "data_slice_info.dat")

    assert df.shape[0] == get_database_size(info_path)

    df.to_csv(output_csv, index=False)
    write_blocklists(df, output_csv, strict_min_negative)
    output = Path(output_csv)
    df.sample(20).to_csv(output.with_name(f"example_{output.name}"), index=False)

    shutil.rmtree(folder_path)

    print(f"The folder {folder_path} and its contents have been deleted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("link")
    parser.add_argument("folder_path")
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--strict-min-negative", type=int, default=3, metavar="N")
    args = parser.parse_args()
    if not 1 <= args.strict_min_negative <= 255:
        parser.error("--strict-min-negative must be between 1 and 255")
    if args.output_csv.name in {"spam.csv", "spam_strict.csv"}:
        parser.error("output_csv must be distinct from the blocklist filenames")
    download_and_extract_zip(args.link, args.folder_path)
    create_database(args.folder_path, args.output_csv, args.strict_min_negative)
