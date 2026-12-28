import pandas as pd
import streamlit as st

import ui

plan, settings = ui.build_plan()

ui.header(
    "Reorder Recommendations",
    "Calculated from recent sales and the planning settings in the sidebar",
)
ui.status_banner(plan)

name = st.selectbox("Product", plan["product_name"])
row = plan[plan["product_name"] == name].iloc[0]


def number(value, digits=0):
    return "-" if pd.isna(value) else f"{value:,.{digits}f}"


ui.kpi_row([
    ("In stock", number(row["current_stock"])),
    ("Safety stock", number(row["safety_stock"])),
    ("Reorder point", number(row["reorder_point"])),
    ("Order quantity", number(row["reorder_qty"])),
])

with st.expander("How these are calculated"):
    st.markdown(
        f"""
- Average daily demand: **{number(row['avg_daily_demand'], 1)}** units, standard deviation **{number(row['demand_std'], 1)}**
- Lead time: **{number(row['lead_time_days'])}** days (median of recorded values)
- Safety stock = {row['z']} × standard deviation × √lead time
- Reorder point = average demand × lead time + safety stock
- Order quantity = average demand × (lead time + {settings['cover_days']}) + safety stock − stock, only when stock is at or below the reorder point
        """
    )
    st.caption("The data has no open purchase orders, so stock already on the way is not subtracted.")

st.subheader("All products")
columns = [
    "product_name", "current_stock", "avg_daily_demand", "lead_time_days",
    "safety_stock", "reorder_point", "reorder_qty", "status",
]
st.dataframe(
    ui.status_style(plan[columns]), hide_index=True, width="stretch",
    column_config={
        "product_name": "Product",
        "current_stock": "In stock",
        "avg_daily_demand": "Avg daily demand",
        "lead_time_days": "Lead time",
        "safety_stock": "Safety stock",
        "reorder_point": "Reorder point",
        "reorder_qty": "Order quantity",
        "status": "Status",
    },
)
