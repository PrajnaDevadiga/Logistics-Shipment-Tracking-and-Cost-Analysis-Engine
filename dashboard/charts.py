"""
Plotly chart builders for logistics analytics (green / red / blue theme).
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

COLOR_DELIVERED = "#22c55e"
COLOR_CANCELLED = "#ef4444"
COLOR_ANALYTICS = "#3b82f6"


def _base_layout(title: str) -> dict:
    return dict(
        title=dict(text=title, font=dict(size=16)),
        template="plotly_white",
        font=dict(family="Segoe UI, sans-serif"),
        margin=dict(l=40, r=20, t=50, b=40),
        hovermode="closest",
    )


def fig_delivered_vs_cancelled(df: pd.DataFrame) -> go.Figure:
    """Bar chart: delivered vs cancelled counts."""
    delivered = int((df["shipment_status"].str.lower() == "delivered").sum())
    cancelled = int((df["shipment_status"].str.lower() == "cancelled").sum())
    data = pd.DataFrame(
        {
            "Status": ["Delivered", "Cancelled"],
            "Count": [delivered, cancelled],
        }
    )
    colors = [COLOR_DELIVERED, COLOR_CANCELLED]
    fig = px.bar(
        data,
        x="Status",
        y="Count",
        color="Status",
        color_discrete_map={
            "Delivered": COLOR_DELIVERED,
            "Cancelled": COLOR_CANCELLED,
        },
        text="Count",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        **_base_layout("Delivered vs Cancelled Shipments"),
        showlegend=False,
    )
    return fig


def fig_status_pie(df: pd.DataFrame) -> go.Figure:
    """Pie chart of shipment status distribution."""
    counts = df["shipment_status"].value_counts().reset_index()
    counts.columns = ["status", "count"]
    color_map: dict[str, str] = {}
    for s in counts["status"]:
        sl = str(s).lower()
        if sl == "delivered":
            color_map[str(s)] = COLOR_DELIVERED
        elif sl == "cancelled":
            color_map[str(s)] = COLOR_CANCELLED
        else:
            color_map[str(s)] = COLOR_ANALYTICS
    fig = px.pie(
        counts,
        names="status",
        values="count",
        hole=0.35,
        color="status",
        color_discrete_map=color_map,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(**_base_layout("Shipment Status Distribution"))
    return fig


def fig_cost_by_city(df: pd.DataFrame) -> go.Figure:
    """Total shipping cost by destination city."""
    by_city = (
        df.groupby("destination_city", as_index=False)["shipping_cost"]
        .sum()
        .sort_values("shipping_cost", ascending=True)
    )
    fig = px.bar(
        by_city,
        x="shipping_cost",
        y="destination_city",
        orientation="h",
        labels={
            "shipping_cost": "Total shipping cost",
            "destination_city": "City",
        },
        color_discrete_sequence=[COLOR_ANALYTICS],
    )
    fig.update_layout(**_base_layout("Shipping Cost by City"))
    return fig


def fig_cost_trend(df: pd.DataFrame) -> go.Figure:
    """Line chart: total shipping cost over time."""
    sub = df.dropna(subset=["shipment_date"]).copy()
    sub["day"] = sub["shipment_date"].dt.normalize()
    trend = sub.groupby("day", as_index=False)["shipping_cost"].sum()
    fig = px.line(
        trend,
        x="day",
        y="shipping_cost",
        markers=True,
        labels={"day": "Date", "shipping_cost": "Total cost"},
    )
    fig.update_traces(line_color=COLOR_ANALYTICS, marker=dict(color=COLOR_ANALYTICS))
    fig.update_layout(**_base_layout("Shipping Cost Trends Over Time"))
    return fig


def fig_avg_cost_per_city(df: pd.DataFrame) -> go.Figure:
    """Average shipping cost per city."""
    g = (
        df.groupby("destination_city", as_index=False)["shipping_cost"]
        .mean()
        .sort_values("shipping_cost", ascending=False)
    )
    fig = px.bar(
        g,
        x="destination_city",
        y="shipping_cost",
        labels={
            "destination_city": "City",
            "shipping_cost": "Average cost",
        },
        color_discrete_sequence=[COLOR_ANALYTICS],
    )
    fig.update_layout(**_base_layout("Average Delivery Cost per City"))
    return fig


def fig_city_summary_bars(city_df: pd.DataFrame) -> go.Figure:
    """Bar chart from city summary: deliveries per city."""
    if city_df.empty:
        fig = go.Figure()
        fig.update_layout(**_base_layout("Total Deliveries per City (summary)"))
        fig.add_annotation(
            text="No delivered rows for the current filter.",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
        )
        return fig
    fig = px.bar(
        city_df.sort_values("delivered_shipments", ascending=True),
        x="delivered_shipments",
        y="city",
        orientation="h",
        labels={
            "delivered_shipments": "Delivered shipments",
            "city": "City",
        },
        color_discrete_sequence=[COLOR_ANALYTICS],
    )
    fig.update_layout(**_base_layout("Total Deliveries per City (summary)"))
    return fig


def fig_top_delivery_cities(df: pd.DataFrame, top_n: int = 8) -> go.Figure:
    """Top cities by delivered shipment count."""
    sub = df[df["shipment_status"].str.lower() == "delivered"]
    counts = (
        sub.groupby("destination_city")
        .size()
        .sort_values(ascending=False)
        .head(top_n)
        .reset_index(name="deliveries")
    )
    fig = px.bar(
        counts,
        x="destination_city",
        y="deliveries",
        labels={"destination_city": "City", "deliveries": "Deliveries"},
        color_discrete_sequence=[COLOR_DELIVERED],
    )
    fig.update_layout(**_base_layout("Top Delivery Cities"))
    return fig


def fig_shipment_trend_count(df: pd.DataFrame) -> go.Figure:
    """Shipment volume over time."""
    sub = df.dropna(subset=["shipment_date"]).copy()
    sub["day"] = sub["shipment_date"].dt.normalize()
    trend = sub.groupby("day").size().reset_index(name="shipments")
    fig = px.line(
        trend,
        x="day",
        y="shipments",
        markers=True,
        labels={"day": "Date", "shipments": "Shipment count"},
    )
    fig.update_traces(line_color=COLOR_ANALYTICS, marker=dict(color=COLOR_ANALYTICS))
    fig.update_layout(**_base_layout("Shipment Trends Over Time"))
    return fig


def fig_city_delivery_map(coords_df: pd.DataFrame) -> go.Figure:
    """Scatter map for cities with known coordinates."""
    if coords_df.empty:
        fig = go.Figure()
        fig.update_layout(
            **_base_layout("City Deliveries (map)"),
            annotations=[
                dict(
                    text="No coordinates for cities in the current filter.",
                    xref="paper",
                    yref="paper",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                )
            ],
        )
        return fig
    fig = px.scatter_geo(
        coords_df,
        lat="lat",
        lon="lon",
        size="deliveries",
        hover_name="city",
        color_discrete_sequence=[COLOR_ANALYTICS],
        projection="natural earth",
    )
    fig.update_geos(scope="asia", fitbounds="locations")
    fig.update_layout(**_base_layout("City Deliveries (approx. map)"))
    return fig
