from pathlib import Path
import pandas as pd

# set up file paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "datasets" / "sample_data.csv"
CLEAN_DATA_PATH = BASE_DIR / "datasets" / "cleaned_sales_data.csv"

REQUIRED_COLUMNS = [
    "date",
    "product_id",
    "product_name",
    "category",
    "quantity_sold",
    "unit_price",
    "inventory_level",
    "supplier_lead_time_days",
    "promotion",
]

NUMERIC_COLUMNS = [
    "quantity_sold",
    "unit_price",
    "inventory_level",
    "supplier_lead_time_days",
    "promotion",
]

ESSENTIAL_COLUMNS = [
    "date",
    "product_id",
    "product_name",
    "category",
    "quantity_sold",
    "unit_price",
    "supplier_lead_time_days",
    "promotion",
]


def load_data(file_path=DATASET_PATH):
  if not file_path.exists():
    raise FileNotFoundError(f"Dataset not found: {file_path}")

  df = pd.read_csv(file_path)
  print("Dataset loaded successfully!")
  return df


def inspect_data(df):
  print("\n--- DATASET INFORMATION ---")
  print("\nFirst five records:")
  print(df.head())

  print("\nDataset shape:")
  print(df.shape)

  print("\nColumn information:")
  df.info()

  print("\nMissing values:")
  print(df.isnull().sum())

  print("\nDuplicate records:")
  print(df.duplicated().sum())


def clean_data(df):
  df = df.copy()

  # check if any required columns are missing
  missing_columns = []
  for col in REQUIRED_COLUMNS:
    if col not in df.columns:
      missing_columns.append(col)

  if len(missing_columns) > 0:
    raise ValueError(f"Missing required columns: {missing_columns}")

  # fix date and number column types
  df["date"] = pd.to_datetime(df["date"], errors="coerce")
  for col in NUMERIC_COLUMNS:
    df[col] = pd.to_numeric(df[col], errors="coerce")

  # drop duplicates and rows missing key info
  df = df.drop_duplicates()
  df = df.dropna(subset=ESSENTIAL_COLUMNS)

  # keep only valid rows
  valid_qty = df["quantity_sold"] >= 0
  valid_price = df["unit_price"] > 0
  valid_lead = df["supplier_lead_time_days"] > 0
  valid_inv = df["inventory_level"].isna() | (df["inventory_level"] >= 0)
  valid_promo = df["promotion"].isin([0, 1])

  df = df[valid_qty & valid_price & valid_lead & valid_inv & valid_promo]

  # fill missing inventory using each product's median
  medians = df.groupby("product_id")["inventory_level"].transform("median")
  df["inventory_level"] = df["inventory_level"].fillna(medians)

  # sort and reset index
  df = df.sort_values(by=["product_id", "date"])
  df = df.reset_index(drop=True)

  print("\nData cleaning completed!")
  return df


def save_clean_data(df):
  df.to_csv(CLEAN_DATA_PATH, index=False)
  print("\nCleaned dataset saved at:")
  print(CLEAN_DATA_PATH)


if __name__ == "__main__":
  raw_data = load_data()
  inspect_data(raw_data)

  cleaned_data = clean_data(raw_data)
  save_clean_data(cleaned_data)

  print("\n--- CLEANING SUMMARY ---")
  print("Original records:", len(raw_data))
  print("Cleaned records:", len(cleaned_data))
  print("Removed records:", len(raw_data) - len(cleaned_data))

  print("\nFinal dataset preview:")
  print(cleaned_data.head())