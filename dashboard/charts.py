import plotly.graph_objects as go

from kpis import LOW, OK, OVER, UNKNOWN

# chart colors
BLUE = "#2463b0"
TEAL = "#12998a"
PURPLE = "#7a5cc7"
SLATE = "#94a3b8"
SERIES = [BLUE, TEAL, PURPLE]

STATUS_COLORS = {
    LOW: "#dc3c3d",
    OVER: "#d98e04",
    OK: "#2e8b57",
    UNKNOWN: SLATE,
}


# common styling for all charts
def _style(fig, title, height=340):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15), x=0, xanchor="left"),
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
        font=dict(color="#1f2933"),
    )
    fig.update_xaxes(showgrid=False, automargin=True)
    fig.update_yaxes(gridcolor="#e7e7e7", automargin=True)
    return fig


def daily_trend(daily, value, title, average=7):
    fig = go.Figure()

    # plot daily values
    fig.add_scatter(
        x=daily["date"],
        y=daily[value],
        name="Daily",
        mode="lines",
        line=dict(color=SLATE, width=1),
    )

    # calculate moving average
    daily_indexed = daily.set_index("date")
    rolling_avg = daily_indexed[value].rolling(f"{average}D").mean()

    fig.add_scatter(
        x=rolling_avg.index,
        y=rolling_avg.values,
        name=f"{average}-day average",
        mode="lines",
        line=dict(color=BLUE, width=2),
    )

    fig.update_layout(hovermode="x unified")
    fig.update_traces(hovertemplate="%{y:,.0f}")
    return _style(fig, title)


def monthly_bars(monthly, value, title):
    fig = go.Figure()
    bar = go.Bar(
        x=monthly["month"],
        y=monthly[value],
        marker_color=BLUE,
        hovertemplate="%{x|%b %Y}<br>%{y:,.0f}<extra></extra>",
    )
    fig.add_trace(bar)
    fig.update_xaxes(tickformat="%b %y", dtick="M1")
    return _style(fig, title)


def ranked_bars(df, label, value, title):
    sorted_df = df.sort_values(value)
    fig = go.Figure()

    bar = go.Bar(
        x=sorted_df[value],
        y=sorted_df[label],
        orientation="h",
        marker_color=BLUE,
        text=sorted_df[value],
        texttemplate="%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{y}<br>%{x:,.0f}<extra></extra>",
    )
    fig.add_trace(bar)

    # give extra space on the right side for text labels
    max_val = sorted_df[value].max()
    fig.update_xaxes(showticklabels=False, range=[0, max_val * 1.3])

    chart_height = 120 + 60 * len(sorted_df)
    return _style(fig, title, height=chart_height)


def product_lines(daily, names, title):
    fig = go.Figure()

    # add a line for each product
    for i, name in enumerate(names):
        part = daily[daily["product_name"] == name]
        if part.empty:
            continue

        part_indexed = part.set_index("date")
        rolling_avg = part_indexed["quantity_sold"].rolling("7D").mean()
        color = SERIES[i % len(SERIES)]

        fig.add_scatter(
            x=rolling_avg.index,
            y=rolling_avg.values,
            name=name,
            mode="lines",
            line=dict(color=color, width=2),
            hovertemplate="%{y:,.1f}",
        )

    fig.update_layout(hovermode="x unified")
    return _style(fig, title)


def history_and_forecast(history, forecast, title):
    fig = go.Figure()

    # actual data line
    fig.add_scatter(
        x=history["date"],
        y=history["quantity_sold"],
        name="Actual",
        mode="lines",
        line=dict(color=BLUE, width=1.5),
    )

    # predicted data line if available
    if forecast is not None:
        fig.add_scatter(
            x=forecast["date"],
            y=forecast["predicted"],
            name="Predicted",
            mode="lines",
            line=dict(color=TEAL, width=2, dash="dash"),
        )

    fig.update_layout(hovermode="x unified")
    return _style(fig, title)


def stock_vs_reorder(plan):
    fig = go.Figure()

    # show status below the product name
    labels = plan["product_name"] + "<br>" + plan["status"]

    bar_colors = []
    for s in plan["status"]:
        bar_colors.append(STATUS_COLORS[s])

    fig.add_bar(
        x=labels,
        y=plan["current_stock"],
        name="Current stock",
        marker_color=bar_colors,
        showlegend=False,
        hovertemplate="%{x}<br>In stock: %{y:,.0f}<extra></extra>",
    )

    fig.add_scatter(
        x=labels,
        y=plan["reorder_point"],
        name="Reorder point",
        mode="markers",
        marker=dict(symbol="line-ew", size=60, line=dict(width=3, color="#1f2933")),
        hovertemplate="%{x}<br>Reorder point: %{y:,.0f}<extra></extra>",
    )

    fig.update_layout(showlegend=True)
    return _style(fig, "Current stock against reorder point (marker)", height=380)