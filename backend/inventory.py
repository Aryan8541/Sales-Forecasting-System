import numpy as np
import pandas as pd

# z value for each service level
Z_SCORES = {"90%": 1.28, "95%": 1.65, "97.5%": 1.96, "99%": 2.33}


def latest_stock(sales):
    """Last recorded stock and typical supplier lead time per product."""
    rows = []
    for pid, group in sales.groupby("product_id"):
        stock = group.dropna(subset=["inventory_level"]).sort_values("date")
        lead = group["supplier_lead_time_days"].dropna()
        rows.append({
            "product_id": pid,
            "product_name": group["product_name"].iloc[-1],
            "category": group["category"].iloc[-1],
            "current_stock": None if stock.empty else float(stock["inventory_level"].iloc[-1]),
            "stock_date": None if stock.empty else stock["date"].iloc[-1].strftime("%Y-%m-%d"),
            "lead_time_days": None if lead.empty else float(lead.median()),
            "lead_time_min": None if lead.empty else float(lead.min()),
            "lead_time_max": None if lead.empty else float(lead.max()),
        })
    return rows


def recent_demand(sales, window):
    """Mean and spread of daily sales over the last `window` days."""
    cutoff = sales["date"].max() - pd.Timedelta(days=window)
    recent = sales[sales["date"] > cutoff]
    demand = recent.groupby("product_id")["quantity_sold"].agg(["mean", "std"])
    return demand.rename(columns={"mean": "avg_daily_demand", "std": "demand_std"})


def stock_plan(sales, window=30, service_level="95%", cover_days=14, max_cover=45):
    plan = pd.DataFrame(latest_stock(sales))
    plan = plan.merge(recent_demand(sales, window), left_on="product_id",
                      right_index=True, how="left")

    for col in ["current_stock", "lead_time_days", "avg_daily_demand", "demand_std"]:
        plan[col] = pd.to_numeric(plan[col], errors="coerce")

    lead = plan["lead_time_days"]
    demand = plan["avg_daily_demand"]
    stock = plan["current_stock"]

    # safety stock = z * std of daily demand * sqrt(lead time)
    safety = Z_SCORES[service_level] * plan["demand_std"] * np.sqrt(lead)
    plan["z"] = Z_SCORES[service_level]
    plan["safety_stock"] = np.ceil(safety)
    plan["reorder_point"] = np.ceil(demand * lead + safety)
    plan["days_of_cover"] = stock / demand.replace(0, np.nan)

    target = demand * (lead + cover_days) + safety
    needs_order = stock <= plan["reorder_point"]
    plan["reorder_qty"] = np.where(needs_order, np.ceil(target - stock), 0)

    no_data = stock.isna() | plan["reorder_point"].isna()
    overstock = (plan["days_of_cover"] > max_cover) | (demand.eq(0) & stock.gt(0))
    plan.loc[no_data, "reorder_qty"] = np.nan
    plan["status"] = np.select(
        [no_data, overstock, needs_order],
        ["No data", "Overstock", "Low stock"],
        default="Healthy",
    )
    return plan
