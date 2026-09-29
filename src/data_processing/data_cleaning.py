import numpy as np
import pandas as pd

def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()

def normalize_name(text):
    text = clean_text(text).lower()
    for ch in [".", ",", "-", "_", "'"]:
        text = text.replace(ch, " ")
    return " ".join(text.split())

def to_numeric(series):
    return pd.to_numeric(series, errors="coerce")

def overs_to_balls(overs_value):
    if pd.isna(overs_value):
        return np.nan
    text = str(overs_value).strip()
    if not text or text.lower() == "nan":
        return np.nan
    if "." in text:
        whole, frac = text.split(".", 1)
        try:
            return int(whole) * 6 + int(frac[:1])
        except ValueError:
            return np.nan
    try:
        return int(float(text)) * 6
    except ValueError:
        return np.nan

def parse_opposition(text):
    value = clean_text(text)
    if value.lower().startswith("v "):
        return value[2:].strip()
    return value

def safe_date_format(series, fmt="%Y-%m-%d"):
    dt_series = pd.to_datetime(series, errors="coerce")
    return dt_series.apply(lambda d: d.strftime(fmt) if pd.notna(d) else "")
