import pandas as pd

# columns needed in the csv file
REQUIRED_COLS = [
    "date",
    "product_id",
    "product_name",
    "category",
    "quantity_sold",
    "unit_price",
    "inventory_level",
    "supplier_lead_time_days",
]

NUMBER_COLS = [
    "quantity_sold",
    "unit_price",
    "inventory_level",
    "supplier_lead_time_days",
]


def load_sales(path):
  # read the csv
  df = pd.read_csv(path)

  # check if any required columns are missing
  missing_cols = []
  for col in REQUIRED_COLS:
    if col not in df.columns:
      missing_cols.append(col)

  if len(missing_cols) > 0:
    missing_text = ", ".join(missing_cols)
    raise ValueError(f"Missing columns in {path.name}: {missing_text}")

  # convert date and numeric columns
  df["date"] = pd.to_datetime(df["date"], errors="coerce")

  for col in NUMBER_COLS:
    df[col] = pd.to_numeric(df[col], errors="coerce")

  # drop rows missing important values (keep blank stock or lead time)
  important_cols = ["date", "product_id", "quantity_sold", "unit_price"]
  df = df.dropna(subset=important_cols)

  # remove duplicate rows
  df = df.drop_duplicates()

  # calculate revenue for each row
  df["revenue"] = df["quantity_sold"] * df["unit_price"]

  # sort by product and date, then reset row numbers
  df = df.sort_values(["product_id", "date"])
  df = df.reset_index(drop=True)

  return df