import pandas as pd
import streamlit as st

import api_client
import charts
import ui

ui.header("Demand Forecasting", "Actual demand and the predicted days that follow it")

sales = ui.load_sales()
products = ui.load(api_client.get_products)

left, right = st.columns([2, 1])
name = left.selectbox("Product", products["product_name"])
horizon = right.selectbox("Forecast horizon (days)", [7, 14, 30, 60])

pid = products.loc[products["product_name"] == name, "product_id"].iloc[0]
history = sales[sales["product_id"] == pid]

with st.spinner("Training and testing the model..."):
    result = ui.load(api_client.get_forecast, pid, horizon)
forecast = None
if result and result.get("predictions"):
    forecast = pd.DataFrame(result["predictions"])
    forecast["date"] = pd.to_datetime(forecast["date"])

if forecast is None:
    st.info(
        "**Forecasting is not yet available.** No model is connected to the backend, "
        "so only actual demand is shown."
    )

ui.plot(charts.history_and_forecast(history, forecast, f"{name}: units per day"))

st.subheader("Model evaluation")
metrics = (result or {}).get("metrics")
if metrics:
    ui.kpi_row([
        (label, f"{metrics[key]:,.2f}{suffix}" if metrics.get(key) is not None else "-")
        for label, key, suffix in (("MAE", "mae", ""), ("RMSE", "rmse", ""), ("MAPE", "mape", "%"))
    ])
    base = result["baseline"]
    st.caption(
        f"{result['model']}, tested on {result['test_start']} to {result['test_end']}. "
        f"Simply repeating the previous week gives MAE {base['mae']:,.2f} "
        f"and RMSE {base['rmse']:,.2f}."
    )
    if metrics["mae"] >= base["mae"]:
        st.warning("The model is no better than repeating last week, so do not rely on it.")
    if metrics["mape"] is None:
        st.caption("MAPE is left blank because some test days had no sales.")
else:
    st.caption("MAE, RMSE and MAPE are not available because no model has been evaluated.")
