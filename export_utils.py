"""CSV export with Pandas."""
import pandas as pd


def _safe(value):
    """Stop spreadsheet apps from running a cell as a formula."""
    text = "" if pd.isna(value) else str(value)
    return "'" + text if text.startswith(("=", "+", "@")) else text


def to_csv(df):
    return df.apply(lambda column: column.map(_safe)).to_csv(index=False).encode("utf-8-sig")
