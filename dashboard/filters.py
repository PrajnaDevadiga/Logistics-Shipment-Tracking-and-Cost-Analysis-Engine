"""
Reusable filtering logic for shipment dataframes.
"""
from __future__ import annotations

from datetime import date

import pandas as pd


def apply_shipment_filters(
    df: pd.DataFrame,
    *,
    statuses: list[str] | None = None,
    cities: list[str] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    cost_min: float | None = None,
    cost_max: float | None = None,
    order_search: str | None = None,
) -> pd.DataFrame:
    """Return a filtered copy of the shipment dataframe."""
    out = df.copy()
    if order_search:
        q = str(order_search).strip().upper()
        if q:
            mask = out["order_id"].astype(str).str.upper().str.contains(
                q, na=False
            )
            out = out.loc[mask]
    if statuses is not None:
        if len(statuses) == 0:
            return out.iloc[0:0].reset_index(drop=True)
        out = out[out["shipment_status"].isin(statuses)]
    if cities is not None:
        if len(cities) == 0:
            return out.iloc[0:0].reset_index(drop=True)
        out = out[out["destination_city"].isin(cities)]
    if date_from is not None:
        ts = pd.Timestamp(date_from)
        out = out[out["shipment_date"].notna() & (out["shipment_date"] >= ts)]
    if date_to is not None:
        ts = pd.Timestamp(date_to) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        out = out[out["shipment_date"].notna() & (out["shipment_date"] <= ts)]
    if cost_min is not None:
        out = out[out["shipping_cost"].notna() & (out["shipping_cost"] >= cost_min)]
    if cost_max is not None:
        out = out[out["shipping_cost"].notna() & (out["shipping_cost"] <= cost_max)]
    return out.reset_index(drop=True)
