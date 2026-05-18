"""
Load logistics CSVs with the same validation rules as `main.py`, plus optional
snapshots (`shipment_report.csv`, `city_summary.json`).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pandas as pd

# Project root: parent of the `dashboard` package
PROJECT_ROOT = Path(__file__).resolve().parent.parent

LOGISTICS_ORDERS_CSV = PROJECT_ROOT / "logistics_orders.csv"
LOGISTICS_SHIPMENTS_CSV = PROJECT_ROOT / "logistics_shipments.csv"
SHIPMENT_REPORT_CSV = PROJECT_ROOT / "shipment_report.csv"
CITY_JSON = PROJECT_ROOT / "city_summary.json"

# Approximate coordinates for optional map view (major Indian logistics hubs).
INDIAN_CITY_COORDS: dict[str, tuple[float, float]] = {
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Bangalore": (12.9716, 77.5946),
    "Bengaluru": (12.9716, 77.5946),
    "Pune": (18.5204, 73.8567),
    "Kolkata": (22.5726, 88.3639),
    "Goa": (15.2993, 74.1240),
    "Vizag": (17.6868, 83.2185),
    "Visakhapatnam": (17.6868, 83.2185),
}


def _import_validate_shipment():
    """Load `validate_shipment` from repo `main.py` without package import path issues."""
    spec = importlib.util.spec_from_file_location(
        "logistics_main", PROJECT_ROOT / "main.py"
    )
    if spec is None or spec.loader is None:
        raise ImportError("Could not load main.py for validate_shipment")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_shipment


def _normalize_order_id(value: Any) -> str:
    return str(value).strip()


_validate_shipment_fn = None


def _get_validate_shipment():
    global _validate_shipment_fn
    if _validate_shipment_fn is None:
        _validate_shipment_fn = _import_validate_shipment()
    return _validate_shipment_fn


def _row_dict_is_valid(row_dict: dict[str, Any], valid_order_ids: set[str]) -> bool:
    """
    True if the row passes the same checks as `main.validate_shipment`, plus
    explicit rejection of non-finite / missing shipping cost.
    """
    validate_shipment = _get_validate_shipment()
    cost = pd.to_numeric(row_dict.get("shipping_cost"), errors="coerce")
    if pd.isna(cost) or not float(cost) > 0:
        return False
    rd = dict(row_dict)
    rd["order_id"] = _normalize_order_id(rd.get("order_id", ""))
    rd["shipping_cost"] = float(cost)
    return bool(validate_shipment(rd, valid_order_ids))


def load_validated_logistics_bundle() -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Read `logistics_orders.csv` + `logistics_shipments.csv`, keep only rows that
    pass `validate_shipment` (known order, parsable date, cost > 0) and finite cost.

    Returns (dataframe, stats) where stats includes raw/valid counts for UI.
    """
    orders_df = pd.read_csv(LOGISTICS_ORDERS_CSV)
    shipments_df = pd.read_csv(LOGISTICS_SHIPMENTS_CSV)

    valid_order_ids = {_normalize_order_id(x) for x in orders_df["order_id"].tolist()}

    valid_rows: list[dict[str, Any]] = []
    for _, row in shipments_df.iterrows():
        rd = row.to_dict()
        rd["order_id"] = _normalize_order_id(rd.get("order_id", ""))
        if _row_dict_is_valid(rd, valid_order_ids):
            valid_rows.append(rd)

    raw_n = len(shipments_df)
    valid_n = len(valid_rows)
    if not valid_rows:
        df = pd.DataFrame(
            columns=[
                "shipment_id",
                "order_id",
                "destination_city",
                "shipment_status",
                "shipping_cost",
                "shipment_date",
            ]
        )
        return df, {
            "raw_shipment_rows": raw_n,
            "valid_shipment_rows": valid_n,
            "excluded_rows": raw_n,
        }

    df = pd.DataFrame(valid_rows)
    df["shipment_date"] = pd.to_datetime(df["shipment_date"], errors="coerce")
    df["shipment_status"] = (
        df["shipment_status"].astype(str).str.strip().str.title()
    )
    df["shipping_cost"] = pd.to_numeric(df["shipping_cost"], errors="coerce")
    df["order_id"] = df["order_id"].map(_normalize_order_id)
    return df, {
        "raw_shipment_rows": raw_n,
        "valid_shipment_rows": valid_n,
        "excluded_rows": raw_n - valid_n,
    }


def load_shipment_report_csv() -> pd.DataFrame:
    """Optional pipeline export `shipment_report.csv` (may not exist)."""
    if not SHIPMENT_REPORT_CSV.exists():
        return pd.DataFrame()
    df = pd.read_csv(SHIPMENT_REPORT_CSV)
    if df.empty:
        return df
    df["shipment_date"] = pd.to_datetime(df["shipment_date"], errors="coerce")
    df["shipment_status"] = (
        df["shipment_status"].astype(str).str.strip().str.title()
    )
    df["shipping_cost"] = pd.to_numeric(df["shipping_cost"], errors="coerce")
    return df


def load_city_summary_json() -> dict[str, Any]:
    """Load `city_summary.json` if present; otherwise empty dict."""
    if not CITY_JSON.exists():
        return {}
    with open(CITY_JSON, encoding="utf-8") as f:
        return json.load(f)


def city_summary_dict_from_delivered(df: pd.DataFrame) -> dict[str, Any]:
    """Build city summary dict from delivered rows only (same shape as pipeline JSON)."""
    sub = df[df["shipment_status"].str.lower() == "delivered"]
    if sub.empty:
        return {}
    grouped = (
        sub.groupby("destination_city")["shipping_cost"]
        .agg(["count", "sum"])
        .reset_index()
    )
    out: dict[str, Any] = {}
    for _, row in grouped.iterrows():
        city = str(row["destination_city"])
        out[city] = {
            "delivered_shipments": int(row["count"]),
            "total_shipping_cost": float(row["sum"]),
        }
    return out


def city_summary_to_dataframe(summary: dict[str, Any]) -> pd.DataFrame:
    """Flatten city summary dict into a table with average cost per shipment."""
    rows: list[dict[str, Any]] = []
    for city, data in summary.items():
        delivered = int(data.get("delivered_shipments", 0))
        total_cost = float(data.get("total_shipping_cost", 0.0))
        avg = total_cost / delivered if delivered else 0.0
        rows.append(
            {
                "city": city,
                "delivered_shipments": delivered,
                "total_shipping_cost": total_cost,
                "avg_cost_per_shipment": avg,
            }
        )
    return pd.DataFrame(rows).sort_values("city").reset_index(drop=True)


def build_city_map_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate delivered counts per city and attach lat/lon when known
    for map visualization.
    """
    sub = df[df["shipment_status"].str.lower() == "delivered"]
    if sub.empty:
        return pd.DataFrame(columns=["city", "lat", "lon", "deliveries"])
    counts = sub.groupby("destination_city").size().reset_index(name="deliveries")
    rows: list[dict[str, Any]] = []
    for _, r in counts.iterrows():
        city = str(r["destination_city"])
        if city in INDIAN_CITY_COORDS:
            lat, lon = INDIAN_CITY_COORDS[city]
            rows.append(
                {
                    "city": city,
                    "lat": lat,
                    "lon": lon,
                    "deliveries": int(r["deliveries"]),
                }
            )
    return pd.DataFrame(rows)
