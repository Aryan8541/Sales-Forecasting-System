import streamlit as st

import charts
import ui

plan, settings = ui.build_plan()

ui.header("Inventory Management", "Latest recorded stock for each product")
ui.status_banner(plan)
ui.plot(charts.stock_vs_reorder(plan))

columns = [
    "product_name", "category", "current_stock", "stock_date", "days_of_cover",
    "lead_time_days", "lead_time_min", "lead_time_max", "status",
]
st.dataframe(
    ui.status_style(plan[columns]), hide_index=True, width="stretch",
    column_config={
        "product_name": "Product",
        "category": "Category",
        "current_stock": "In stock",
        "stock_date": "As of",
        "days_of_cover": "Days of cover",
        "lead_time_days": "Lead time (median)",
        "lead_time_min": "Shortest",
        "lead_time_max": "Longest",
        "status": "Status",
    },
)

st.caption(
    f"Low stock: at or below the reorder point. Overstock: more than "
    f"{settings['max_cover']} days of cover at the average demand of the last "
    f"{settings['window']} days."
)
