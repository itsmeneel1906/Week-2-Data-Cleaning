# Week 2: Data Quality Report

## 1. Dataset overview
- **Dataset:** Kaggle Online Retail
- **Raw file:** `data/data.csv`
- **Raw rows:** 541,909
- **Raw columns:** 8
- **Cleaned rows:** 534,129
- **Cleaned columns:** 11
- **Rows removed:** 7,780

## 2. Data-quality checks before cleaning

| Check | Raw dataset count |
|---|---:|
| Exact duplicate rows | 5,268 |
| Missing cells (all columns) | 136,534 |
| Missing CustomerID | 135,080 |
| Invalid/missing InvoiceDate after parsing | 0 |
| Quantity <= 0 (includes returns) | 10,624 |
| Negative UnitPrice | 2 |
| Invoice rows beginning with C (cancellations) | 9,288 |

### Missing values by column
| Column | Missing values |
|---|---:|
| InvoiceNo | 0 |
| StockCode | 0 |
| Description | 1454 |
| Quantity | 0 |
| InvoiceDate | 0 |
| UnitPrice | 0 |
| CustomerID | 135080 |
| Country | 0 |

## 3. Cleaning actions

| Action | Count |
|---|---:|
| Exact Duplicates Removed | 5268 |
| Missing Invoice Or Stock Removed | 0 |
| Invalid Dates Removed | 0 |
| Missing Quantity Or Price Removed | 0 |
| Unit Price Zero Or Negative Removed | 2512 |
| Rows Removed Total | 7780 |
| Rows Retained | 534129 |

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
