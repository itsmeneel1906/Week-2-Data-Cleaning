"""
Week 2 - Data Cleaning
Dataset: Kaggle Online Retail (data/data.csv, or data/online_retail.csv)

Run from the project root:
    python src/data_cleaning.py

Outputs:
    data/cleaned_online_retail.csv
    reports/data_quality_report.md
    reports/data_quality_summary.csv

The script keeps the original data unchanged. It logs quality issues and uses
conservative cleaning rules so returns and missing customer IDs are not
automatically treated as errors.
"""
from pathlib import Path
from typing import cast
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SUPPLIED_FILE = ROOT / "data" / "data.csv"
ORIGINAL_FILE = ROOT / "data" / "online_retail.csv"
INPUT_FILE = SUPPLIED_FILE if SUPPLIED_FILE.exists() else ORIGINAL_FILE
CLEAN_FILE = ROOT / "data" / "cleaned_online_retail.csv"
REPORT_DIR = ROOT / "reports"
REPORT_FILE = REPORT_DIR / "data_quality_report.md"
SUMMARY_FILE = REPORT_DIR / "data_quality_summary.csv"

EXPECTED_COLUMNS = [
    "InvoiceNo", "StockCode", "Description", "Quantity",
    "InvoiceDate", "UnitPrice", "CustomerID", "Country"
]

def read_dataset(path: Path) -> pd.DataFrame:
    """Read the provided Online Retail CSV using the correct text encoding."""
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}\n"
            "Place the Kaggle CSV in the project's data folder and name it "
            "'data.csv' or 'online_retail.csv'."
        )
    try:
        return pd.read_csv(path, encoding="cp1252", low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="utf-8", low_memory=False)

def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Remove whitespace from headers and validate expected columns."""
    df = df.copy()
    df.columns = df.columns.str.strip()
    missing = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(
            f"Missing expected columns: {missing}. "
            f"Columns found: {list(df.columns)}"
        )
    return df

def quality_snapshot(df: pd.DataFrame) -> dict:
    """Return common data-quality metrics for a dataframe."""
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_cells": int(df.isna().sum().sum()),
        "missing_customer_id": int(df["CustomerID"].isna().sum())
            if "CustomerID" in df else 0,
        "invalid_dates": int(
            pd.to_datetime(
                df["InvoiceDate"], errors="coerce", format="mixed"
            ).isna().sum()
        ) if "InvoiceDate" in df else 0,
        "non_positive_quantity": int((df["Quantity"] <= 0).sum())
            if "Quantity" in df else 0,
        "negative_unit_price": int((df["UnitPrice"] < 0).sum())
            if "UnitPrice" in df else 0,
        "cancelled_invoice_rows": int(
            df["InvoiceNo"].astype("string").str.startswith("C", na=False).sum()
        ) if "InvoiceNo" in df else 0,
    }

def clean_dataset(raw: pd.DataFrame):
    """
    Apply documented cleaning:
    - strip spaces in text fields
    - parse date and numeric fields
    - remove exact duplicate rows
    - remove rows with missing/invalid invoice date
    - remove records with missing invoice or stock code
    - remove records with non-positive unit price (clearly unsuitable for sales)
    - retain negative quantities because these may be returns
    - retain missing CustomerID and cancellation invoices; flag them instead
    """
    df = standardize_columns(raw)
    before = quality_snapshot(df)
    initial_rows = len(df)

    # Standardize text safely
    for col in ["InvoiceNo", "StockCode", "Description", "Country"]:
        text = df[col].astype("string").str.strip()
        df[col] = text.mask(text.eq(""), pd.NA)

    # Convert fields to appropriate types; unparseable values become missing
    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"], errors="coerce", format="mixed"
    )
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
    df["CustomerID"] = pd.to_numeric(df["CustomerID"], errors="coerce")
    df["CustomerID"] = df["CustomerID"].astype("Int64")

    # Remove exact duplicate records
    duplicates_removed = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()

    # Remove records without essential transaction identifiers
    missing_invoice_or_stock = df["InvoiceNo"].isna() | df["StockCode"].isna()
    essential_ids_removed = int(missing_invoice_or_stock.sum())
    df = df.loc[~missing_invoice_or_stock].copy()

    # Remove records whose date could not be parsed
    invalid_date_removed = int(df["InvoiceDate"].isna().sum())
    df = df.loc[df["InvoiceDate"].notna()].copy()

    # Remove missing quantities and prices
    missing_numeric_removed = int(
        (df["Quantity"].isna() | df["UnitPrice"].isna()).sum()
    )
    df = df.loc[df["Quantity"].notna() & df["UnitPrice"].notna()].copy()

    # Unit price <= 0 is excluded from this sales-analysis cleaned file.
    # Negative quantities remain to preserve return transactions.
    invalid_price_removed = int((df["UnitPrice"] <= 0).sum())
    df = df.loc[df["UnitPrice"] > 0].copy()

    # Helpful derived field; retains negative amounts for returns.
    df["LineAmount"] = df["Quantity"] * df["UnitPrice"]

    # Data quality flags allow later analysis rather than silently deleting rows
    df["IsCancelledInvoice"] = (
        df["InvoiceNo"].astype("string").str.startswith("C", na=False)
    )
    df["HasCustomerID"] = df["CustomerID"].notna()

    after = quality_snapshot(cast(pd.DataFrame, df))
    cleaning_actions = {
        "exact_duplicates_removed": duplicates_removed,
        "missing_invoice_or_stock_removed": essential_ids_removed,
        "invalid_dates_removed": invalid_date_removed,
        "missing_quantity_or_price_removed": missing_numeric_removed,
        "unit_price_zero_or_negative_removed": invalid_price_removed,
        "rows_removed_total": initial_rows - len(df),
        "rows_retained": len(df),
    }
    return df, before, after, cleaning_actions

def make_report(before: dict, after: dict, actions: dict, raw: pd.DataFrame,
                cleaned: pd.DataFrame) -> str:
    """Build a readable Markdown data-quality report."""
    input_name = INPUT_FILE.relative_to(ROOT).as_posix()
    raw_missing = raw.isna().sum()
    missing_lines = "\n".join(
        f"| {col} | {int(count)} |"
        for col, count in raw_missing.items()
    )
    action_lines = "\n".join(
        f"| {name.replace('_', ' ').title()} | {value} |"
        for name, value in actions.items()
    )
    return f"""# Week 2: Data Quality Report

## 1. Dataset overview
- **Dataset:** Kaggle Online Retail
- **Raw file:** `{input_name}`
- **Raw rows:** {before['rows']:,}
- **Raw columns:** {before['columns']}
- **Cleaned rows:** {after['rows']:,}
- **Cleaned columns:** {after['columns']}
- **Rows removed:** {actions['rows_removed_total']:,}

## 2. Data-quality checks before cleaning

| Check | Raw dataset count |
|---|---:|
| Exact duplicate rows | {before['duplicate_rows']:,} |
| Missing cells (all columns) | {before['missing_cells']:,} |
| Missing CustomerID | {before['missing_customer_id']:,} |
| Invalid/missing InvoiceDate after parsing | {before['invalid_dates']:,} |
| Quantity <= 0 (includes returns) | {before['non_positive_quantity']:,} |
| Negative UnitPrice | {before['negative_unit_price']:,} |
| Invoice rows beginning with C (cancellations) | {before['cancelled_invoice_rows']:,} |

### Missing values by column
| Column | Missing values |
|---|---:|
{missing_lines}

## 3. Cleaning actions

| Action | Count |
|---|---:|
{action_lines}

## 4. Decisions and rationale
- Exact duplicate rows were removed to avoid counting the same record more than once.
- Text columns were trimmed to remove leading/trailing whitespace.
- `InvoiceDate`, `Quantity`, `UnitPrice`, and `CustomerID` were converted to suitable types.
- Rows with missing invoice/stock identifiers, unparseable dates, or missing numeric quantity/price were removed because they cannot reliably support transaction analysis.
- Rows with `UnitPrice <= 0` were excluded from this sales-analysis file.
- Negative quantities were retained because they can represent customer returns or adjustments.
- Missing `CustomerID` values were retained because a transaction can still be analyzed without a customer identifier.
- Cancellation invoices were flagged, not automatically deleted. They can be excluded or analyzed separately depending on the business question.

## 5. Output
The cleaned file is saved as `data/cleaned_online_retail.csv`.
A numeric summary is saved as `reports/data_quality_summary.csv`.

## 6. Conclusion
The cleaning process standardized formats, removed duplicate and unusable transaction rows, and documented important exceptions. The original dataset was preserved so the cleaning decisions can be reviewed and reproduced.
"""

def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    raw = read_dataset(INPUT_FILE)
    raw = standardize_columns(raw)
    cleaned, before, after, actions = clean_dataset(raw)

    cleaned.to_csv(CLEAN_FILE, index=False, encoding="utf-8-sig")
    REPORT_FILE.write_text(
        make_report(before, after, actions, raw, cleaned),
        encoding="utf-8"
    )

    summary = pd.DataFrame([
        {"Metric": key, "Before": before.get(key), "After": after.get(key)}
        for key in before.keys()
    ])
    summary.to_csv(SUMMARY_FILE, index=False)

    print("\n========== DATA CLEANING COMPLETE ==========")
    print(f"Raw data shape       : {raw.shape}")
    print(f"Cleaned data shape   : {cleaned.shape}")
    print(f"Rows removed         : {actions['rows_removed_total']:,}")
    print(f"Cleaned CSV          : {CLEAN_FILE}")
    print(f"Quality report       : {REPORT_FILE}")
    print(f"Summary CSV          : {SUMMARY_FILE}")
    print("\nCleaned data preview:")
    print(cleaned.head())

if __name__ == "__main__":
    main()
