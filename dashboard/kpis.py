CURRENCY = "₹"
SERVICE_LEVELS = ["90%", "95%", "97.5%", "99%"]

LOW = "▼ Low stock"
OVER = "▲ Overstock"
OK = "● Healthy"
UNKNOWN = "? No data"


def money(value):
    if value >= 1e7:
        return f"{CURRENCY}{value / 1e7:,.2f} Cr"
    if value >= 1e5:
        return f"{CURRENCY}{value / 1e5:,.2f} L"
    return f"{CURRENCY}{value:,.0f}"


def headline_numbers(sales):
    days = sales["date"].nunique()
    units = sales["quantity_sold"].sum()
    return {
        "revenue": sales["revenue"].sum(),
        "units": int(units),
        "products": sales["product_id"].nunique(),
        "avg_daily_units": units / days if days else 0,
        "days": days,
    }


def daily_totals(sales):
    return sales.groupby("date", as_index=False)[["quantity_sold", "revenue"]].sum()


def monthly_totals(sales):
    month = sales["date"].dt.to_period("M").dt.to_timestamp().rename("month")
    return sales.groupby(month)[["quantity_sold", "revenue"]].sum().reset_index()


def summarise_by(sales, columns):
    return (
        sales.groupby(columns, as_index=False)[["quantity_sold", "revenue"]]
        .sum()
        .sort_values("revenue", ascending=False)
    )
