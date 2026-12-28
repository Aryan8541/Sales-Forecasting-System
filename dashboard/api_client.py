import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

REORDER_NUM_COLS = [
    "current_stock",
    "lead_time_days",
    "avg_daily_demand",
    "demand_std",
    "safety_stock",
    "reorder_point",
    "days_of_cover",
    "reorder_qty",
]


class ApiError(Exception):
  pass


def _get(path, params=None, timeout=10):
  try:
    res = requests.get(f"{API_URL}{path}", params=params, timeout=timeout)
    res.raise_for_status()
    return res.json()
  except requests.ConnectionError:
    raise ApiError(f"Can't connect to {API_URL} — is the backend running?")
  except requests.HTTPError:
    try:
      msg = res.json().get("detail") or res.reason
    except ValueError:
      msg = res.reason
    raise ApiError(f"{path} returned {res.status_code}: {msg}")
  except (requests.RequestException, ValueError) as e:
    raise ApiError(f"Failed calling {path}: {e}")


@st.cache_data(ttl=60, show_spinner="Loading data...")
def get_sales(start=None, end=None, product_ids=None):
  params = {"start": start, "end": end, "product_id": product_ids}
  df = pd.DataFrame(_get("/sales", params))
  if not df.empty:
    df["date"] = pd.to_datetime(df["date"])
  return df


@st.cache_data(ttl=60, show_spinner=False)
def get_products():
  data = _get("/products")
  return pd.DataFrame(data["products"])


@st.cache_data(ttl=60, show_spinner=False)
def get_reorder_plan(settings):
  df = pd.DataFrame(_get("/reorder", settings))
  df[REORDER_NUM_COLS] = df[REORDER_NUM_COLS].apply(pd.to_numeric)
  return df


def get_forecast(product_id, horizon):
  # older backend versions don't expose /forecast, so treat 404 as disabled
  try:
    res = requests.get(
        f"{API_URL}/forecast",
        params={"product_id": product_id, "horizon": horizon},
        timeout=120,
    )
    if res.status_code == 404:
      return None
    res.raise_for_status()
    return res.json()
  except (requests.RequestException, ValueError) as e:
    raise ApiError(f"Forecast request failed: {e}")