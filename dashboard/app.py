import streamlit as st

# main app setup
st.set_page_config(page_title="Sales & Inventory", page_icon="📊", layout="wide")

# pages list
overview_page = st.Page(
    "views/overview.py", title="Executive Overview", default=True
)
sales_page = st.Page("views/sales.py", title="Sales Analytics")
forecasting_page = st.Page("views/forecasting.py", title="Demand Forecasting")
inventory_page = st.Page("views/inventory.py", title="Inventory Management")
reorder_page = st.Page("views/reorder.py", title="Reorder Recommendations")
reports_page = st.Page("views/reports.py", title="Reports")

# add all pages to navigation
nav = st.navigation([
    overview_page,
    sales_page,
    forecasting_page,
    inventory_page,
    reorder_page,
    reports_page,
])

# sidebar refresh button
with st.sidebar:
  if st.button("Refresh data", width="stretch"):
    st.cache_data.clear()

# run the selected page
nav.run()