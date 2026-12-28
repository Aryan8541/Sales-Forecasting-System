import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TEST_DAYS = 61
VALIDATION_DAYS = 61
LOOKBACK = 28

MODEL_NAMES = ["Ridge regression", "Random forest"]


# create a fresh model by name
def create_model(name):
  if name == "Ridge regression":
    return make_pipeline(StandardScaler(), Ridge(alpha=1.0))
  elif name == "Random forest":
    return RandomForestRegressor(
        n_estimators=100,
        min_samples_leaf=3,
        random_state=42,
    )
  else:
    raise ValueError(f"Unknown model: {name}")


# build input features for one day using only past sales
def make_row(history, date, day_number):
  weekday = []
  for d in range(7):
    if date.dayofweek == d:
      weekday.append(1)
    else:
      weekday.append(0)

  last_week_val = history[-7]
  two_weeks_ago_val = history[-14]
  avg_7_days = np.mean(history[-7:])
  avg_28_days = np.mean(history[-28:])

  row = weekday + [
      day_number,
      last_week_val,
      two_weeks_ago_val,
      avg_7_days,
      avg_28_days,
  ]
  return row


def train(name, series):
  values = series.to_numpy(dtype=float)

  X_list = []
  for i in range(LOOKBACK, len(values)):
    past_values = values[:i]
    date = series.index[i]
    row = make_row(past_values, date, i)
    X_list.append(row)

  X = np.array(X_list)
  y = values[LOOKBACK:]

  model = create_model(name)
  model.fit(X, y)
  return model


# predict one day at a time and feed each prediction back in
def predict_ahead(model, past, days):
  history = list(past.to_numpy(dtype=float))
  start_date = past.index[-1] + pd.Timedelta(days=1)
  dates = pd.date_range(start_date, periods=days)

  for date in dates:
    row = make_row(history, date, len(history))
    pred_array = model.predict(np.array([row]))
    value = pred_array[0]

    if value < 0:
      value = 0
    history.append(value)

  recent_preds = history[-days:]
  return pd.Series(recent_preds, index=dates)


def repeat_last_week(past, days):
  start_date = past.index[-1] + pd.Timedelta(days=1)
  dates = pd.date_range(start_date, periods=days)
  week = past.to_numpy(dtype=float)[-7:]
  repeated = np.resize(week, days)
  return pd.Series(repeated, index=dates)


# test forecasting every 7 days over the test window
def backtest_model(series, test_days, horizon, model):
  actual = []
  predicted = []
  first = len(series) - test_days

  for start in range(first, len(series) - horizon + 1, 7):
    past = series.iloc[:start]
    forecast = predict_ahead(model, past, horizon)
    actual.extend(series.iloc[start : start + horizon])
    predicted.extend(forecast)

  return np.array(actual, dtype=float), np.array(predicted)


def backtest_baseline(series, test_days, horizon):
  actual = []
  predicted = []
  first = len(series) - test_days

  for start in range(first, len(series) - horizon + 1, 7):
    past = series.iloc[:start]
    forecast = repeat_last_week(past, horizon)
    actual.extend(series.iloc[start : start + horizon])
    predicted.extend(forecast)

  return np.array(actual, dtype=float), np.array(predicted)


def scores(actual, predicted):
  error = actual - predicted

  # skip MAPE if any actual day has 0 sales
  mape = None
  if (actual > 0).all():
    mape = float(np.mean(np.abs(error) / actual) * 100)

  mae = float(np.mean(np.abs(error)))
  rmse = float(np.sqrt(np.mean(error**2)))

  return {
      "mae": mae,
      "rmse": rmse,
      "mape": mape,
  }


def forecast_product(sales, product_id, horizon):
  rows = sales[sales["product_id"] == product_id]
  series = rows.set_index("date")["quantity_sold"].sort_index()
  series = series.asfreq("D")

  if series.isna().any():
    raise ValueError("Forecasting needs a sales record for every day")
  if len(series) < TEST_DAYS + VALIDATION_DAYS + 90:
    raise ValueError("Not enough history to train and test a model")

  # pick the best model using validation data
  before_test = series.iloc[:-TEST_DAYS]
  train_data = before_test.iloc[:-VALIDATION_DAYS]

  errors = {}
  for name in MODEL_NAMES:
    val_model = train(name, train_data)
    val_actual, val_pred = backtest_model(
        before_test, VALIDATION_DAYS, horizon, val_model
    )
    errors[name] = scores(val_actual, val_pred)["mae"]

  best_name = min(errors, key=errors.get)

  # test the chosen model on unseen test data
  test_model = train(best_name, before_test)
  test_actual, test_pred = backtest_model(
      series, TEST_DAYS, horizon, test_model
  )
  metrics = scores(test_actual, test_pred)

  base_actual, base_pred = backtest_baseline(series, TEST_DAYS, horizon)
  baseline = scores(base_actual, base_pred)

  # train on all data and predict the future
  final