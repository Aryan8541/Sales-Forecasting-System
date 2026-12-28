import streamlit as st

import kpis
import ui

plan, settings = ui.build_plan()
sales = ui.load_sales()

ui.header("Reports", "Preview and download as CSV")


def show(title, table, filename):
    st.subheader(title)
    st.dataframe(table, hide_index=True, width="stretch")
    # utf-8-sig so Excel reads the file correctly
    st.download_button(
        f"Download {title.lower()}",
        table.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename,
        mime="text/csv",
    )


last_day = f"{sales['date'].max():%Y-%m-%d}"

by_product = kpis.summarise_by(sales, ["product_id", "product_name", "category"])
show("Sales summary", by_product, f"sales_summary_{last_day}.csv")

month = sales["date"].dt.strftime("%Y-%m").rename("month")
monthly = sales.groupby([month, "product_name"], as_index=False)[["quantity_sold", "revenue"]].sum()
show("Monthly sales", monthly, f"monthly_sales_{last_day}.csv")

report = plan.drop(columns=["demand_std", "z"]).round({"avg_daily_demand": 2, "days_of_cover": 1})
report["status"] = report["status"].str[2:]
report = report.assign(**settings)
show("Inventory report", report, f"inventory_report_{last_day}.csv")
