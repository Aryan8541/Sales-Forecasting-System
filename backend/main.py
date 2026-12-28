from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
import pandas as pd

from dashboard_data import load_sales
from forecasting import forecast_product
from inventory import latest_stock, stock_plan

# set up path to the cleaned csv file
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "datasets" / "cleaned_sales_data.csv"

app = FastAPI(
    title="Sales Forecasting System API",
    description="Backend API for sales demand forecasting and inventory management.",
    version="1.0.0",
)


# load the csv file for basic endpoints
def get_sales_data():
  if not DATA_PATH.exists():
    raise HTTPException(
        status_code=404,
        detail="Cleaned sales dataset not found.",
    )

  df = pd.read_csv(DATA_PATH)
  df["date"] = pd.to_datetime(df["date"])
  return df


# load the csv file using the dashboard helper
def load_dashboard_data():
  try:
    return load_sales(DATA_PATH)
  except FileNotFoundError:
    raise HTTPException(
        status_code=503, detail="Cleaned sales dataset not found."
    )
  except (ValueError, pd.errors.ParserError) as e:
    raise HTTPException(status_code=503, detail=str(e))


@app.get("/")
def home():
  return {
      "message": "Sales Forecasting System API",
      "status": "Running",
  }


@app.get("/health")
def health_check():
  return {
      "status": "healthy",
      "service": "Sales Forecasting Backend",
  }


@app.get("/summary")
def dataset_summary():
  df = get_sales_data()

  total_records = int(len(df))
  total_products = int(df["product_id"].nunique())
  total_units = int(df["quantity_sold"].sum())
  start_date = df["date"].min().date().isoformat()
  end_date = df["date"].max().date().isoformat()

  return {
      "total_records": total_records,
      "total_products": total_products,
      "total_units_sold": total_units,
      "start_date": start_date,
      "end_date": end_date,
  }


@app.get("/products")
def get_products():
  df = get_sales_data()

  product_cols = df[["product_id", "product_name", "category"]]
  unique_products = product_cols.drop_duplicates()
  products = unique_products.to_dict(orient="records")

  return {
      "total_products": len(products),
      "products": products,
  }


@app.get("/sales/{product_id}")
def get_product_sales(
    product_id: str,
    limit: int = Query(default=100, ge=1, le=1000),
):
  df = get_sales_data()
  product_data = df[df["product_id"] == product_id]

  if product_data.empty:
    raise HTTPException(status_code=404, detail="Product not found.")

  records = product_data.sort_values("date")
  records = records.tail(limit)
  records = records.copy()
  records["date"] = records["date"].dt.strftime("%Y-%m-%d")

  return {
      "product_id": product_id,
      "total_records": len(records),
      "sales": records.to_dict(orient="records"),
  }


# ---- routes used by the dashboard ----


@app.get("/sales")
def all_sales(
    start: date | None = None,
    end: date | None = None,
    product_id: list[str] | None = Query(None),
):
  df = load_dashboard_data()

  if start is not None:
    df = df[df["date"] >= pd.Timestamp(start)]
  if end is not None:
    df = df[df["date"] <= pd.Timestamp(end)]
  if product_id is not None:
    df = df[df["product_id"].isin(product_id)]

  df["date"] = df["date"].dt.strftime("%Y-%m-%d")

  # replace NaN with None so JSON stays valid
  df = df.astype(object)
  df = df.where(df.notna(), None)
  return df.to_dict(orient="records")


@app.get("/inventory")
def inventory():
  df = load_dashboard_data()
  return latest_stock(df)


@app.get("/reorder")
def reorder(
    window: int = Query(30, ge=14, le=180),
    service_level: Literal["90%", "95%", "97.5%", "99%"] = "95%",
    cover_days: int = Query(14, ge=7, le=60),
    max_cover: int = Query(45, ge=20, le=120),
):
  df = load_dashboard_data()
  plan = stock_plan(df, window, service_level, cover_days, max_cover)

  plan = plan.astype(object)
  plan = plan.where(plan.notna(), None)
  return plan.to_dict(orient="records")


# cache forecasts; file_time changes whenever the csv is updated
@lru_cache(maxsize=32)
def cached_forecast(product_id, horizon, file_time):
  df = load_dashboard_data()
  return forecast_product(df, product_id, horizon)


@app.get("/forecast")
def forecast(product_id: str, horizon: int = Query(30, ge=1, le=60)):
  df = load_dashboard_data()
  valid_products = list(df["product_id"].unique())

  if product_id not in valid_products:
    raise HTTPException(status_code=400, detail="Unknown product.")

  try:
    last_modified = DATA_PATH.stat().st_mtime
    return cached_forecast(product_id, horizon, last_modified)
  except ValueError as e:
    raise HTTPException(status_code=422, detail=str(e))