import streamlit as st

import api_client
import charts
import kpis
import ui

ui.header("Sales Analytics", "Trends and comparisons for the period you pick")

everything = ui.load_sales()
products = ui.load(api_client.get_products)
first, last = everything["date"].min().date(), everything["date"].max().date()

left, right = st.columns([1, 2])
period = left.date_input("Date range", (first, last), min_value=first, max_value=last)
names = list(products["product_name"])
picked = right.multiselect("Products", names, default=names)

if len(period) != 2:
    st.info("Pick an end date to continue.")
    st.stop()
if not picked:
    st.info("Select at least one product.")
    st.stop()

ids = products.loc[products["product_name"].isin(picked), "product_id"].tolist()
sales = ui.load(api_client.get_sales, str(period[0]), str(period[1]), ids)
if sales.empty:
    st.info("No sales for this selection.")
    st.stop()

numbers = kpis.headline_numbers(sales)
ui.kpi_row([
    ("Sales", kpis.money(numbers["revenue"])),
    ("Units", f"{numbers['units']:,}"),
    ("Avg daily units", f"{numbers['avg_daily_units']:,.1f}"),
])

choice = st.segmented_control("Show trends as", ["Revenue", "Units"], default="Revenue")
value = "quantity_sold" if choice == "Units" else "revenue"

trend, by_product, by_category = st.tabs(["Trends", "Products", "Categories"])

with trend:
    ui.plot(charts.daily_trend(kpis.daily_totals(sales), value, "Daily trend"))
    ui.plot(charts.monthly_bars(kpis.monthly_totals(sales), value, "Monthly trend"))
    st.caption("A month cut by the date filter only shows the selected days.")

with by_product:
    summary = kpis.summarise_by(sales, "product_name")
    a, b = st.columns(2)
    with a:
        ui.plot(charts.ranked_bars(summary, "product_name", "revenue", f"Revenue ({kpis.CURRENCY})"))
    with b:
        ui.plot(charts.ranked_bars(summary, "product_name", "quantity_sold", "Units sold"))
    daily = sales[["date", "product_name", "quantity_sold"]]
    ui.plot(charts.product_lines(daily, names, "Units per day (7-day average)"))

with by_category:
    summary = kpis.summarise_by(sales, "category")
    a, b = st.columns(2)
    with a:
        ui.plot(charts.ranked_bars(summary, "category", "revenue", f"Revenue ({kpis.CURRENCY})"))
    with b:
        ui.plot(charts.ranked_bars(summary, "category", "quantity_sold", "Units sold"))
    summary["share"] = summary["revenue"] / summary["revenue"].sum() * 100
    st.dataframe(
        summary, hide_index=True, width="stretch",
        column_config={
            "category": "Category",
            "quantity_sold": "Units",
            "revenue": ui.money_column(),
            "share": st.column_config.NumberColumn("Revenue share", format="%.1f%%"),
        },
    )
