"""
split_contest_data.py
---------------------
Reads a math contest results CSV file and splits it into two normalized
CSV files suitable for import into a SQL database:

  - Institutions.csv  (one row per unique institution)
  - Teams.csv         (one row per team, referencing Institution ID)

Usage:
    python split_contest_data.py <input_csv> [--output-dir <directory>]

Arguments:
    input_csv       Path to the source contest results CSV file (e.g. 2015.csv)
    --output-dir    Directory where output files will be written (default: same
                    directory as the input file)

Examples:
    python split_contest_data.py 2015.csv
    python split_contest_data.py 2015.csv --output-dir ./output
    python split_contest_data.py 1999.csv --output-dir /data/results
"""

import argparse
import csv
import os
import sys


# ---------------------------------------------------------------------------
# Column-name detection
# ---------------------------------------------------------------------------

# Each entry maps a logical name to candidate column-name variants (case-insensitive).
# The script tries each alias in order and uses the first one found in the file.
COLUMN_ALIASES = {
    "institution": ["institution", "school", "university", "college", "inst"],
    "team_number": ["team number", "team_number", "team no", "team#", "number"],
    "city":        ["city", "town", "municipality"],
    "state":       ["state/province", "state", "province", "state / province"],
    "country":     ["country", "nation"],
    "advisor":     ["advisor", "adviser", "faculty advisor", "faculty adviser", "coach"],
    "problem":     ["problem", "problem choice", "problem selection", "prob"],
    "ranking":     ["ranking", "rank", "designation", "result", "standing"],
}

# BOM sequences that may be embedded in column names from various editors/tools
_BOM_PREFIXES = ("\ufeff", "\xef\xbb\xbf", "ï»¿", "Ã¯Â»Â¿")


def _clean(name):
    """Strip leading BOM artefacts and whitespace from a column name."""
    for bom in _BOM_PREFIXES:
        if name.startswith(bom):
            name = name[len(bom):]
    return name.strip()


def find_column(fieldnames, aliases):
    """Return the first fieldname that matches any alias (case-insensitive)."""
    lower_fields = {_clean(f).lower(): f for f in fieldnames}
    for alias in aliases:
        if alias.lower() in lower_fields:
            return lower_fields[alias.lower()]
    return None


def resolve_columns(fieldnames):
    """
    Map logical column names to actual column names found in the file.
    Raises ValueError if a required column cannot be found.
    """
    mapping = {}
    for logical, aliases in COLUMN_ALIASES.items():
        actual = find_column(fieldnames, aliases)
        if actual is None:
            raise ValueError(
                f"Could not find a column for '{logical}'. "
                f"Expected one of: {aliases}. "
                f"File has columns: {fieldnames}"
            )
        mapping[logical] = actual
    return mapping


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def split_contest_csv(input_path, output_dir):
    """
    Read input_path, split into Institutions.csv and Teams.csv, and write
    them to output_dir.  Returns the two output file paths as a tuple.
    """
    # ---- Read source file -------------------------------------------------
    # Try utf-8-sig first (handles normal BOM); fall back to latin-1 for
    # older files that may use Windows-1252 / ISO-8859-1 encoding.
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            with open(input_path, encoding=encoding, newline="") as fh:
                reader = csv.DictReader(fh)
                if reader.fieldnames is None:
                    raise ValueError("The CSV file appears to be empty or has no header row.")
                col = resolve_columns(list(reader.fieldnames))
                rows = list(reader)
            break   # success
        except (UnicodeDecodeError, ValueError):
            if encoding == "latin-1":
                raise   # exhausted all options
            continue

    if not rows:
        raise ValueError("The CSV file contains a header but no data rows.")

    # ---- Build institutions -----------------------------------------------
    # Unique key: (institution_name, city, state, country)
    institution_key_to_id = {}
    institutions = []

    for row in rows:
        key = (
            row[col["institution"]].strip(),
            row[col["city"]].strip(),
            row[col["state"]].strip(),
            row[col["country"]].strip(),
        )
        if key not in institution_key_to_id:
            inst_id = len(institutions) + 1   # 1-based sequential ID
            institution_key_to_id[key] = inst_id
            institutions.append({
                "Institution ID":   inst_id,
                "Institution Name": key[0],
                "City":             key[1],
                "State/Province":   key[2],
                "Country":          key[3],
            })

    # ---- Build teams -------------------------------------------------------
    teams = []
    seen_team_numbers = set()

    for row in rows:
        team_number = row[col["team_number"]].strip()
        if team_number in seen_team_numbers:
            continue  # skip duplicate rows
        seen_team_numbers.add(team_number)

        key = (
            row[col["institution"]].strip(),
            row[col["city"]].strip(),
            row[col["state"]].strip(),
            row[col["country"]].strip(),
        )
        teams.append({
            "Team Number":    team_number,
            "Advisor":        row[col["advisor"]].strip(),
            "Problem":        row[col["problem"]].strip(),
            "Ranking":        row[col["ranking"]].strip(),
            "Institution ID": institution_key_to_id[key],
        })

    # ---- Write output files -----------------------------------------------
    os.makedirs(output_dir, exist_ok=True)

    inst_path  = os.path.join(output_dir, "Institutions.csv")
    teams_path = os.path.join(output_dir, "Teams.csv")

    inst_fields  = ["Institution ID", "Institution Name", "City", "State/Province", "Country"]
    teams_fields = ["Team Number", "Advisor", "Problem", "Ranking", "Institution ID"]

    with open(inst_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=inst_fields)
        writer.writeheader()
        writer.writerows(institutions)

    with open(teams_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=teams_fields)
        writer.writeheader()
        writer.writerows(teams)

    return inst_path, teams_path


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Split a math contest CSV into Institutions.csv and Teams.csv.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "input_csv",
        help="Path to the source contest results CSV file (e.g. 2015.csv)",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory for output files (default: same directory as input file)",
    )

    args = parser.parse_args()

    if not os.path.isfile(args.input_csv):
        print(f"Error: file not found: {args.input_csv}", file=sys.stderr)
        sys.exit(1)

    output_dir = args.output_dir or os.path.dirname(os.path.abspath(args.input_csv))

    try:
        inst_path, teams_path = split_contest_csv(args.input_csv, output_dir)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print("Done.")
    print(f"  Institutions : {inst_path}")
    print(f"  Teams        : {teams_path}")


if __name__ == "__main__":
    main()
