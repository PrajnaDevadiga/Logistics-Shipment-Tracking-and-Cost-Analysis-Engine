"""
KPI and aggregate metrics derived from shipment dataframes.
"""
from __future__ import annotations

from typing import Any

import pandas as pd


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute headline KPIs for the top section."""
    total = len(df)
    delivered = int((df["shipment_status"].str.lower() == "delivered").sum())
    cancelled = int((df["shipment_status"].str.lower() == "cancelled").sum())
    total_cost = float(df["shipping_cost"].sum(skipna=True))
    avg_delivery_cost = (
        float(df.loc[df["shipment_status"].str.lower() == "delivered", "shipping_cost"].mean())
        if delivered
        else 0.0
    )
    cities_covered = int(df["destination_city"].nunique())
    return {
        "total_shipments": total,
        "delivered": delivered,
        "cancelled": cancelled,
        "total_shipping_cost": total_cost,
        "avg_delivery_cost": avg_delivery_cost,
        "cities_covered": cities_covered,
    }


def delivery_success_rate(df: pd.DataFrame) -> float:
    """Delivered / (delivered + cancelled) * 100; 0 if denominator is 0."""
    d = (df["shipment_status"].str.lower() == "delivered").sum()
    c = (df["shipment_status"].str.lower() == "cancelled").sum()
    denom = d + c
    return float(100.0 * d / denom) if denom else 0.0


def most_active_delivery_city(df: pd.DataFrame) -> str | None:
    """City with the most delivered shipments in the report."""
    sub = df[df["shipment_status"].str.lower() == "delivered"]
    if sub.empty:
        return None
    counts = sub.groupby("destination_city").size()
    return str(counts.idxmax()) if len(counts) else None


def city_cancellation_counts(df: pd.DataFrame) -> pd.Series:
    """Cancelled counts per city."""
    sub = df[df["shipment_status"].str.lower() == "cancelled"]
    return sub.groupby("destination_city").size().sort_values(ascending=False)
