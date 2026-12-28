import charts
import kpis
import ui

plan, _ = ui.build_plan()
sales = ui.load_sales()
numbers = kpis.headline_numbers(sales)

ui.header(
    "Executive Overview",
    f"{sales['date'].min():%d %b %Y} to {sales['date'].max():%d %b %Y}",
)

ui.kpi_row([
    ("Total sales", kpis.money(numbers["revenue"])),
    ("Units sold", f"{numbers['units']:,}"),
    ("Products", numbers["products"]),
    ("Avg daily units", f"{numbers['avg_daily_units']:,.1f}"),
])

ui.st.subheader("Inventory summary")
status = plan["status"]
ui.kpi_row([
    ("Units in stock", f"{plan['current_stock'].sum():,.0f}"),
    ("Low stock", int((status == kpis.LOW).sum())),
    ("Overstock", int((status == kpis.OVER).sum())),
    ("Healthy", int((status == kpis.OK).sum())),
])
ui.status_banner(plan)

ui.st.subheader("Sales history")
choice = ui.st.segmented_control("Show", ["Revenue", "Units"], default="Revenue")
value = "quantity_sold" if choice == "Units" else "revenue"
ui.plot(charts.daily_trend(kpis.daily_totals(sales), value, f"Daily {(choice or 'Revenue').lower()}"))
