import streamlit as st

import api_client
import charts
from kpis import CURRENCY, LOW, OK, OVER, SERVICE_LEVELS, UNKNOWN


def header(title, subtitle):
    st.title(title)
    st.caption(subtitle)


def load(fetch, *args):
    """Call the API and stop the page with a readable message if it fails."""
    try:
        return fetch(*args)
    except api_client.ApiError as err:
        st.error(str(err))
        st.code("uvicorn backend.main:app --reload", language="powershell")
        st.stop()


def load_sales():
    sales = load(api_client.get_sales)
    if sales.empty:
        st.warning("The dataset has no usable rows.")
        st.stop()
    return sales


def kpi_row(items):
    for column, (label, value) in zip(st.columns(len(items)), items):
        column.metric(label, value, border=True)


def plot(fig):
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def money_column(label="Revenue"):
    return st.column_config.NumberColumn(f"{label} ({CURRENCY})", format="localized")


def _keep(name, default):
    # widget state is dropped on page change, so hold a copy of our own
    st.session_state.setdefault(name, default)
    st.session_state["_" + name] = st.session_state[name]


def _save(name):
    st.session_state[name] = st.session_state["_" + name]


def planning_settings():
    with st.sidebar:
        st.subheader("Planning settings")
        _keep("window", 30)
        _keep("service_level", "95%")
        _keep("cover_days", 14)
        _keep("max_cover", 45)

        st.slider("Demand history (days)", 14, 180, key="_window",
                  on_change=_save, args=("window",))
        st.selectbox("Service level", SERVICE_LEVELS, key="_service_level",
                     on_change=_save, args=("service_level",))
        st.slider("Order covers (days after lead time)", 7, 60, key="_cover_days",
                  on_change=_save, args=("cover_days",))
        st.slider("Overstock above (days of cover)", 20, 120, key="_max_cover",
                  on_change=_save, args=("max_cover",))

    names = ["window", "service_level", "cover_days", "max_cover"]
    return {name: st.session_state[name] for name in names}


def build_plan():
    settings = planning_settings()
    plan = load(api_client.get_reorder_plan, settings)
    labels = {"Low stock": LOW, "Overstock": OVER, "Healthy": OK, "No data": UNKNOWN}
    plan["status"] = plan["status"].map(labels)
    return plan, settings


def status_banner(plan):
    for status, show in (("▼", st.error), ("▲", st.warning)):
        hit = plan[plan["status"].str.startswith(status)]
        if not hit.empty:
            names = ", ".join(hit["product_name"])
            label = hit["status"].iloc[0]
            show(f"**{label}:** {names}")
    unknown = plan[plan["status"].str.startswith("?")]
    if not unknown.empty:
        st.info("Not enough data for: " + ", ".join(unknown["product_name"]))


def status_style(table):
    def colour(value):
        return f"color: {charts.STATUS_COLORS.get(value, 'inherit')}; font-weight: 600"

    decimals = [c for c in ("days_of_cover", "avg_daily_demand") if c in table]
    return (
        table.style.map(colour, subset=["status"])
        .format(precision=0, na_rep="-")
        .format(precision=1, subset=decimals, na_rep="-")
    )
