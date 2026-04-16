# Contest Data Splitter

Splits a COMAP MCM/ICM math contest results CSV file into two normalized CSV files ready for SQL import:

- **Institutions.csv** — one row per unique institution
- **Teams.csv** — one row per team, linked to its institution via `Institution ID`

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/your-username/your-repo-name.git
cd your-repo-name
```

### 2. Check your Python version

No third-party packages are required — just Python 3.6 or later.

```bash
python --version
```

If you need to install Python, download it from [python.org](https://www.python.org/downloads/).

### 3. Add your data file

Place your contest CSV file (e.g. `2015.csv`) in the project folder. If the CSV is already included in the repo, skip this step.

### 4. Run the script

```bash
python split_contest_data.py 2015.csv
```

`Institutions.csv` and `Teams.csv` will be written to the same folder as the input file. To write them somewhere else:

```bash
python split_contest_data.py 2015.csv --output-dir ./output
```

---

## Usage

```bash
python split_contest_data.py <input_csv> [--output-dir <directory>]
```

| Argument | Description |
|---|---|
| `input_csv` | Path to the source contest CSV file (e.g. `2015.csv`) |
| `--output-dir` | Folder where output files are written. Defaults to the same folder as the input file. |

### Examples

```bash
# Write output files next to 2015.csv
python split_contest_data.py 2015.csv

# Write output files to a specific folder
python split_contest_data.py 2015.csv --output-dir ./output

# Process a different year's file
python split_contest_data.py 1999.csv --output-dir /data/results
```

---

## Output Files

### Institutions.csv

| Column | Description |
|---|---|
| `Institution ID` | Auto-generated unique integer identifier |
| `Institution Name` | Name of the institution |
| `City` | City where the institution is located |
| `State/Province` | State or province (may be blank) |
| `Country` | Country |

### Teams.csv

| Column | Description |
|---|---|
| `Team Number` | The team's original registration number |
| `Advisor` | Faculty advisor's name |
| `Problem` | Problem chosen (A, B, C, or D) |
| `Ranking` | Final ranking designation |
| `Institution ID` | Foreign key referencing `Institutions.csv` |

---

## How It Works

1. The script reads the input CSV (handling UTF-8 BOM automatically).
2. It detects the relevant columns by name using a list of common aliases, so minor column-name variations across contest years are handled gracefully.
3. Each unique combination of `(Institution Name, City, State/Province, Country)` is assigned a sequential `Institution ID`.
4. Teams are written with their `Institution ID` reference, and any duplicate team numbers are skipped.

---

## Compatibility

Works with MCM/ICM contest result files from any year (the contest has been held since 1985). The script tolerates:

- UTF-8 files with or without a BOM header
- Minor variations in column names across years (e.g. `Advisor` vs `Faculty Advisor`)
- Missing `State/Province` values
- Institution names that contain commas (handled via standard CSV quoting)
