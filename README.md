# Automated Data Cleaning Pipeline

A Python pipeline that ingests raw CSV/Excel data, validates it, cleans it
(missing values, duplicates, type errors), and loads it into a database —
with a full before/after summary report for every run.

Two ways to use it:
- **`app.py`** — a web app you open in your browser, upload a file, and it
  cleans automatically (auto-detects column types, no setup needed). This is
  the one to use if you just want to hand it a file and get clean data back.
- **`main.py`** — a command-line pipeline driven by a config file, for when
  you want explicit control over cleaning rules per column (closer to a
  production ETL job).

Built to demonstrate: data validation, automated/config-driven transformation
logic, and ETL into a relational database — the core toolkit of a data
analyst role.

## Complete setup from scratch

If you're starting with nothing installed, do this in order.

**1. Install Python (3.10 or newer)**
- Windows: download from [python.org/downloads](https://www.python.org/downloads/) — during install, tick **"Add Python to PATH"**
- Mac: `brew install python3` (install [Homebrew](https://brew.sh) first if needed)
- Linux: `sudo apt install python3 python3-pip python3-venv`

Verify it worked:
```bash
python3 --version
pip3 --version
```

**2. Unzip this project and open a terminal in that folder**
```bash
cd data_cleaning_pipeline
```

**3. Create a virtual environment (keeps this project's packages isolated)**
```bash
python3 -m venv venv
```
Activate it:
```bash
# Mac/Linux:
source venv/bin/activate
# Windows (Command Prompt):
venv\Scripts\activate.bat
# Windows (PowerShell):
venv\Scripts\Activate.ps1
```
You'll know it worked because your terminal prompt now starts with `(venv)`.
Do this activation step every time you reopen a terminal for this project.

**4. Install every dependency in one command**
```bash
pip install -r requirements.txt
```
This installs pandas, numpy, SQLAlchemy, PyYAML, openpyxl, psycopg2, and
Streamlit — everything the project needs, in one shot.

**5. Run the web app**
```bash
streamlit run app.py
```
This opens automatically in your browser at `http://localhost:8501`. If it
doesn't open automatically, copy that URL into your browser manually.

That's the entire setup. You now have a working upload-and-clean tool.

## Using the web app (app.py) — the automatic version

1. Run `streamlit run app.py`
2. Click **"Upload a CSV or Excel file"** and pick your file (or use
   `python generate_sample_data.py` first to generate a sample messy file at
   `data/raw_sales.csv` to test with)
3. The app automatically:
   - Detects whether each column is numeric, a date, or text/category
   - Fills missing numeric values with the median
   - Fills missing text values with the most common value in that column
   - Forward/back-fills broken dates
   - Removes fully duplicate rows
4. You get a live report of every fix made, a before/after row and null
   count, and a preview of the cleaned data
5. Click **Download cleaned CSV**, or **Save to database** to push it into
   SQLite (or PostgreSQL if `DATABASE_URL` is set — see below)

No config file editing, no column names to specify — it works on any
reasonably tabular file.

## How the CLI pipeline (main.py) works

```
Raw CSV/Excel  →  Ingest  →  Validate  →  Clean  →  Validate again  →  Load (DB + CSV)
                                  ↑
                    All rules read from config/dataset_config.yaml
```

Nothing is hardcoded to one dataset. Point it at a different file, edit the
YAML config (required columns, dtypes, dedup keys, missing-value strategy),
and it works on that dataset too.

## Project structure

```
data_cleaning_pipeline/
├── config/
│   └── dataset_config.yaml     # Cleaning rules for the CLI pipeline
├── src/
│   ├── ingest.py                # Reads raw files, profiles data quality
│   ├── validate.py              # Schema + range + dtype checks
│   ├── clean.py                 # Config-driven cleaning (used by main.py)
│   ├── auto_clean.py            # Zero-config cleaning (used by app.py)
│   ├── load.py                  # Writes to Postgres/SQLite + CSV
│   └── pipeline.py              # Orchestrates the CLI flow
├── data/                        # Raw + cleaned data lives here (gitignored)
├── logs/                        # Run logs + JSON summary report
├── generate_sample_data.py      # Creates a realistic messy dataset to test on
├── app.py                       # Streamlit web app — upload & auto-clean
├── main.py                      # CLI entry point (config-driven)
└── requirements.txt
```

## Quickstart for the CLI version (main.py)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate a realistic messy sample dataset (2000+ rows, nulls, dupes, bad types)
python generate_sample_data.py

# 3. Run the pipeline
python main.py --input data/raw_sales.csv --config config/dataset_config.yaml
```

You'll see a full log of every fix made, and a summary like:

```
rows_before                        : 2080
rows_after                         : 1862
rows_removed                       : 218
nulls_before                       : 826
nulls_after                        : 0
duplicate_rows_found               : 80
```

By default the pipeline writes to a local SQLite file (`data/pipeline.db`) —
no database installation needed. To use real PostgreSQL instead, just set
an environment variable before running:

```bash
export DATABASE_URL="postgresql://user:password@host:5432/dbname"
python main.py --input data/raw_sales.csv --config config/dataset_config.yaml
```

## Using it on your own dataset

1. Put your raw file in `data/`
2. Edit `config/dataset_config.yaml`:
   - `required_columns`: columns that must exist
   - `dtypes`: expected type per column (`int`, `float`, `str`, `datetime`)
   - `dedup_keys`: which column(s) define a "duplicate" row
   - `missing_value_strategy`: per-column rule (`mean`, `median`, `mode`,
     `drop_row`, `ffill`, `bfill`, or `fill_value:<x>`)
3. Run: `python main.py --input data/your_file.csv --config config/dataset_config.yaml`

## Getting a free PostgreSQL database (for the "real" version)

Pick one — both have generous free tiers and give you a `DATABASE_URL` in ~2 minutes:

- **[Neon](https://neon.tech)** — serverless Postgres, free tier, instant connection string
- **[Supabase](https://supabase.com)** — Postgres + free dashboard UI to browse your cleaned data visually

Copy the connection string they give you into `DATABASE_URL` as shown above.

## Putting this on GitHub (do this)

```bash
cd data_cleaning_pipeline
git init
echo "data/*.db
data/*.csv
__pycache__/
*.pyc
.env" > .gitignore
git add .
git commit -m "Automated configurable data cleaning pipeline"
```

Then create a repo on GitHub and push:
```bash
git remote add origin https://github.com/<your-username>/data-cleaning-pipeline.git
git branch -M main
git push -u origin main
```

**Keep `generate_sample_data.py` and a screenshot of a run in the repo** —
recruiters and interviewers open READMEs, not code, first. Paste the
summary output block (rows before/after, nulls fixed) directly into the
README as proof it works.

## Making your resume bullets defensible

Once this is live, you can honestly say:
- "Built a configurable Python pipeline that validates, cleans, and loads
  messy datasets into PostgreSQL, removing 100% of nulls and duplicate
  records on a 2,000+ row test dataset"
- Be ready to explain in an interview: *why* median for numeric imputation
  (robust to outliers) vs mode for categoricals, why you log instead of
  silently drop out-of-range values (auditability), and why config-driven
  design matters (reusability across datasets without code changes).

That last point — being able to explain your design decisions, not just
that it runs — is what actually separates a real data analyst answer from
a copy-pasted project in an interview.
