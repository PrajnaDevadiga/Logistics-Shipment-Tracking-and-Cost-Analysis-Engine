
from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from charts import (
    fig_avg_cost_per_city,
    fig_city_delivery_map,
    fig_city_summary_bars,
    fig_cost_by_city,
    fig_cost_trend,
    fig_delivered_vs_cancelled,
    fig_shipment_trend_count,
    fig_status_pie,
    fig_top_delivery_cities,
)
from data_loader import (
    build_city_map_dataframe,
    city_summary_dict_from_delivered,
    city_summary_to_dataframe,
    load_city_summary_json,
    load_shipment_report_csv,
    load_validated_logistics_bundle,
)
from filters import apply_shipment_filters
from metrics import (
    city_cancellation_counts,
    compute_kpis,
    delivery_success_rate,
    most_active_delivery_city,
)

# --- Page setup & theme -----------------------------------------------------
st.set_page_config(
    page_title="Logistics Analytics",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    div[data-testid="stMetricValue"] { font-size: 1.35rem; }
    .block-container { padding-top: 1.2rem; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    h1 { letter-spacing: -0.02em; }
    .kpi-delivered { color: #16a34a; font-weight: 600; }
    .kpi-cancelled { color: #dc2626; font-weight: 600; }
    .kpi-analytics { color: #2563eb; font-weight: 600; }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data
def _cached_logistics_bundle() -> tuple[pd.DataFrame, dict]:
    return load_validated_logistics_bundle()


@st.cache_data
def _cached_city_summary_json() -> dict:
    return load_city_summary_json()


@st.cache_data
def _cached_shipment_report_csv() -> pd.DataFrame:
    return load_shipment_report_csv()


def _sidebar_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Render sidebar filters; return filtered dataframe and raw filter kwargs."""
    st.sidebar.markdown("### 🧭 Navigation")
    page = st.sidebar.radio(
        "Go to",
        [
            "Overview",
            "Shipment lookup",
            "Delivery insights",
            "Cost analysis",
            "City analytics",
            "Data tables",
            "Advanced analytics",
        ],
        label_visibility="collapsed",
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("### ⚙️ Filters")
    statuses = sorted(df["shipment_status"].dropna().unique().tolist())
    sel_status = st.sidebar.multiselect(
        "Shipment status",
        options=statuses,
        default=statuses,
    )
    cities = sorted(df["destination_city"].dropna().unique().tolist())
    sel_cities = st.sidebar.multiselect("City", options=cities, default=cities)

    dmin = df["shipment_date"].min()
    dmax = df["shipment_date"].max()
    date_from, date_to = None, None
    if pd.notna(dmin) and pd.notna(dmax):
        dr = st.sidebar.date_input(
            "Shipment date range",
            value=(dmin.date(), dmax.date()),
            min_value=dmin.date(),
            max_value=dmax.date(),
        )
        if isinstance(dr, tuple) and len(dr) == 2:
            date_from, date_to = dr[0], dr[1]
        elif hasattr(dr, "year"):
            date_from = date_to = dr

    cmin = float(df["shipping_cost"].min(skipna=True)) if df["shipping_cost"].notna().any() else 0.0
    cmax = float(df["shipping_cost"].max(skipna=True)) if df["shipping_cost"].notna().any() else 0.0
    cost_col = st.sidebar.columns(2)
    with cost_col[0]:
        cost_min = st.number_input("Min cost", value=cmin, min_value=cmin, max_value=cmax)
    with cost_col[1]:
        cost_max = st.number_input("Max cost", value=cmax, min_value=cmin, max_value=cmax)

    kwargs = dict(
        statuses=sel_status,
        cities=sel_cities,
        date_from=date_from,
        date_to=date_to,
        cost_min=cost_min,
        cost_max=cost_max,
    )
    filtered = apply_shipment_filters(df, **kwargs)
    return filtered, {"page": page, **kwargs}


def _kpi_row(kpis: dict) -> None:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.metric("Total shipments", f"{kpis['total_shipments']:,}")
    with c2:
        st.metric("Delivered", f"{kpis['delivered']:,}", help="Green KPI lane")
    with c3:
        st.metric("Cancelled", f"{kpis['cancelled']:,}")
    with c4:
        st.metric("Total shipping cost", f"₹{kpis['total_shipping_cost']:,.0f}")
    with c5:
        st.metric("Avg delivery cost", f"₹{kpis['avg_delivery_cost']:,.0f}")
    with c6:
        st.metric("Cities covered", f"{kpis['cities_covered']:,}")


def _alerts_block(df: pd.DataFrame) -> None:
    """High-cost and frequent-cancellation alerts using filtered data."""
    if df.empty:
        return
    costs = df["shipping_cost"].dropna()
    if len(costs) >= 3:
        threshold = float(costs.quantile(0.9))
        high = df[df["shipping_cost"] >= threshold]
        if not high.empty:
            st.warning(
                f"⚠️ **High shipping cost:** {len(high)} shipment(s) at or above the "
                f"90th percentile cost (≥ ₹{threshold:,.0f}). Review routes and carriers."
            )
    canc = city_cancellation_counts(df)
    if not canc.empty:
        top = canc.head(5)
        hot = top[top >= 2]
        if not hot.empty:
            parts = ", ".join(f"{idx} ({int(v)})" for idx, v in hot.items())
            st.warning(
                f"⚠️ **Cancellation hotspots:** cities with multiple cancellations — {parts}."
            )


def main() -> None:
    df, load_stats = _cached_logistics_bundle()
    if df.empty:
        st.error(
            "No valid shipment rows after validation. Check that "
            "`logistics_orders.csv` and `logistics_shipments.csv` exist and that "
            "shipments reference valid orders with parsable dates and positive cost."
        )
        st.stop()

    city_json = _cached_city_summary_json()
    report_df = _cached_shipment_report_csv()

    filtered, nav = _sidebar_filters(df)
    city_df = city_summary_to_dataframe(city_summary_dict_from_delivered(filtered))
    page = nav["page"]

    st.title("📦 Logistics Shipment Tracking & Cost Analysis")
    #st.caption(
        #"**green** delivered · **red** cancelled · **blue** analytics · "
        #"shipments filtered with the same rules as `main.validate_shipment`"
    #)

    with st.sidebar.expander("Data quality (logistics CSVs)", expanded=False):
        st.metric("Raw shipment rows", int(load_stats["raw_shipment_rows"]))
        st.metric("Valid rows (used)", int(load_stats["valid_shipment_rows"]))
        st.metric("Excluded (invalid)", int(load_stats["excluded_rows"]))

    kpis = compute_kpis(filtered)
    _kpi_row(kpis)
    _alerts_block(filtered)

    if page == "Overview":
        st.subheader("📌 Snapshot")
        if filtered.empty:
            st.info("No shipments match the current sidebar filters.")
        else:
            o1, o2 = st.columns(2)
            with o1:
                st.plotly_chart(fig_delivered_vs_cancelled(filtered), use_container_width=True)
            with o2:
                st.plotly_chart(fig_status_pie(filtered), use_container_width=True)
            m1, m2 = st.columns(2)
            with m1:
                st.plotly_chart(fig_cost_by_city(filtered), use_container_width=True)
            with m2:
                st.plotly_chart(fig_cost_trend(filtered), use_container_width=True)
        if not city_df.empty:
            st.plotly_chart(fig_city_summary_bars(city_df), use_container_width=True)
        elif not filtered.empty:
            st.caption("No delivered shipments in the current filter — city summary chart skipped.")

    elif page == "Shipment lookup":
        st.subheader("🔎 Shipment search & details")
        order_ids = sorted(filtered["order_id"].astype(str).unique().tolist())
        search = st.text_input(
            "Search Order ID (partial match)",
            placeholder="e.g. ORD001",
            key="order_search_input",
        )
        sel = st.selectbox(
            "Or pick Order ID",
            options=["—"] + order_ids,
            index=0,
        )

        pick = None
        if search and search.strip():
            q = search.strip().upper()
            matches = filtered[
                filtered["order_id"].astype(str).str.upper().str.contains(q, na=False)
            ]
            if len(matches) == 1:
                pick = matches.iloc[0]
            elif len(matches) > 1:
                st.info("Multiple matches — narrow your search or use the dropdown.")
                chosen = st.selectbox("Choose row", options=matches["order_id"].tolist())
                pick = matches[matches["order_id"].astype(str) == str(chosen)].iloc[0]
            else:
                st.error("No record found for that search.")
        elif sel != "—":
            sub = filtered[filtered["order_id"].astype(str) == sel]
            if sub.empty:
                st.error("No record found for the selected Order ID.")
            else:
                pick = sub.iloc[0]

        if pick is not None:
            st.success("Shipment found")
            cols = st.columns(3)
            cols[0].markdown(f"**Shipment ID:** `{pick['shipment_id']}`")
            cols[1].markdown(f"**Order ID:** `{pick['order_id']}`")
            cols[2].markdown(f"**Destination:** {pick['destination_city']}")
            cols = st.columns(3)
            cols[0].markdown(f"**Status:** {pick['shipment_status']}")
            sd = pick["shipment_date"]
            cols[1].markdown(
                f"**Shipment date:** {sd.strftime('%Y-%m-%d') if pd.notna(sd) else 'N/A'}"
            )
            cols[2].markdown(f"**Shipping cost:** ₹{float(pick['shipping_cost']):,.2f}")

    elif page == "Delivery insights":
        st.subheader("🚚 Delivery status insights")
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(fig_delivered_vs_cancelled(filtered), use_container_width=True)
        with c2:
            st.plotly_chart(fig_status_pie(filtered), use_container_width=True)

        st.markdown("#### City highlights")
        del_counts = (
            filtered[filtered["shipment_status"].str.lower() == "delivered"]
            .groupby("destination_city")
            .size()
            .sort_values(ascending=False)
        )
        canc_counts = city_cancellation_counts(filtered)
        h1, h2 = st.columns(2)
        with h1:
            if del_counts.empty:
                st.info("No delivered shipments in the current filter.")
            else:
                st.markdown(
                    '<p class="kpi-delivered">Highest deliveries</p>',
                    unsafe_allow_html=True,
                )
                del_tbl = del_counts.head(10).reset_index()
                del_tbl = del_tbl.rename(
                    columns={
                        "destination_city": "City",
                        del_tbl.columns[1]: "Delivered count",
                    }
                )
                st.dataframe(del_tbl, use_container_width=True, hide_index=True)
        with h2:
            if canc_counts.empty:
                st.info("No cancelled shipments in the current filter.")
            else:
                st.markdown(
                    '<p class="kpi-cancelled">Most cancelled shipments (by city)</p>',
                    unsafe_allow_html=True,
                )
                canc_tbl = canc_counts.head(10).reset_index()
                canc_tbl = canc_tbl.rename(
                    columns={
                        "destination_city": "City",
                        canc_tbl.columns[1]: "Cancelled count",
                    }
                )
                st.dataframe(canc_tbl, use_container_width=True, hide_index=True)

        map_df = build_city_map_dataframe(filtered)
        st.plotly_chart(fig_city_delivery_map(map_df), use_container_width=True)

    elif page == "Cost analysis":
        st.subheader("💰 Shipping cost analysis")
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(fig_cost_by_city(filtered), use_container_width=True)
        with c2:
            st.plotly_chart(fig_cost_trend(filtered), use_container_width=True)
        c3, c4 = st.columns(2)
        with c3:
            st.plotly_chart(fig_avg_cost_per_city(filtered), use_container_width=True)
        with c4:
            by_city = (
                filtered.groupby("destination_city", as_index=False)["shipping_cost"]
                .sum()
                .sort_values("shipping_cost", ascending=False)
            )
            st.markdown(
                '<p class="kpi-analytics">Highest total shipping cost (cities)</p>',
                unsafe_allow_html=True,
            )
            st.dataframe(by_city.head(15), use_container_width=True, hide_index=True)

    elif page == "City analytics":
        st.subheader("🌍 City-wise analytics")
        st.caption(
            "Primary table is **computed from validated logistics** (delivered only). "
            "Compare with the saved `city_summary.json` export below."
        )
        active = most_active_delivery_city(filtered)
        k1, k2, k3 = st.columns(3)
        k1.metric("Cities (validated delivered)", len(city_df))
        k2.metric(
            "Total delivered (validated)",
            int(city_df["delivered_shipments"].sum()),
        )
        k3.metric("Most active city (current filter)", active or "—")

        t1, t2 = st.columns(2)
        with t1:
            st.markdown("**From validated logistics (delivered)**")
            st.dataframe(
                city_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "total_shipping_cost": st.column_config.NumberColumn(
                        "Total cost (INR)", format="%.0f"
                    ),
                    "avg_cost_per_shipment": st.column_config.NumberColumn(
                        "Avg / shipment (INR)", format="%.2f"
                    ),
                },
            )
        with t2:
            st.plotly_chart(fig_city_summary_bars(city_df), use_container_width=True)

        buf = io.StringIO()
        city_df.to_csv(buf, index=False)
        st.download_button(
            "📥 Download city-wise analytics (CSV)",
            data=buf.getvalue().encode("utf-8"),
            file_name="city_wise_analytics_validated.csv",
            mime="text/csv",
        )

        with st.expander("Saved export: `city_summary.json`"):
            if not city_json:
                st.info("No `city_summary.json` found (run `main.py` to generate).")
            else:
                snap = city_summary_to_dataframe(city_json)
                st.dataframe(snap, use_container_width=True, hide_index=True)

    elif page == "Data tables":
        st.subheader("📋 Data tables")
        #st.caption(
        #    "**Validated logistics** = rows in `logistics_shipments.csv` that pass "
        #    "`logistics_orders.csv` + date + positive cost checks."
        #)

        tbl_search = st.text_input("Table search (substring across columns)", key="tbl_q")
        show_ship = filtered.copy()
        if tbl_search.strip():
            q = tbl_search.strip().lower()
            mask = show_ship.astype(str).apply(
                lambda col: col.str.lower().str.contains(q, na=False)
            ).any(axis=1)
            show_ship = show_ship.loc[mask]

        st.markdown("#### Validated shipments")
        st.dataframe(show_ship, use_container_width=True, hide_index=True)

        st.markdown("#### City summary")
        city_full = city_summary_to_dataframe(city_summary_dict_from_delivered(df))
        cq = st.text_input("City table search", key="city_tbl_q")
        cdf = city_full.copy()
        if cq.strip():
            cdf = cdf[cdf.astype(str).apply(lambda c: c.str.contains(cq, case=False, na=False)).any(axis=1)]
        st.dataframe(cdf, use_container_width=True, hide_index=True)

        st.markdown("#### Shipment Report")
        if report_df.empty:
            st.info("No `shipment_report.csv` or file is empty — run `main.py` to generate.")
        else:
            st.dataframe(report_df, use_container_width=True, hide_index=True)

        #st.markdown("#### Saved `city_summary.json`")
        #if not city_json:
            #st.info("No `city_summary.json` — run `main.py` to generate.")
        #else:
            #st.dataframe(
                #city_summary_to_dataframe(city_json),
                #use_container_width=True,
                #hide_index=True,
            #)

        csv_ship = show_ship.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Download filtered shipment table",
            data=csv_ship,
            file_name="filtered_validated_shipments.csv",
            mime="text/csv",
        )
        buf_c = io.StringIO()
        cdf.to_csv(buf_c, index=False)
        st.download_button(
            "📥 Download city summary table ",
            data=buf_c.getvalue().encode("utf-8"),
            file_name="city_summary_validated_table.csv",
            mime="text/csv",
        )

    elif page == "Advanced analytics":
        st.subheader("📈 Advanced analytics")
        rate = delivery_success_rate(filtered)
        a1, a2, a3 = st.columns(3)
        a1.metric("Delivery success rate (del / (del+canc))", f"{rate:.1f}%")
        a2.metric("Unique orders ", filtered["order_id"].nunique())
        a3.metric("Median shipping cost", f"₹{filtered['shipping_cost'].median():,.0f}")

        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(fig_top_delivery_cities(filtered), use_container_width=True)
        with g2:
            st.plotly_chart(fig_shipment_trend_count(filtered), use_container_width=True)

        st.markdown("#### Costliest shipments (by cost)")
        top_cost = filtered.nlargest(15, "shipping_cost")[
            ["shipment_id", "order_id", "destination_city", "shipment_status", "shipping_cost", "shipment_date"]
        ]
        st.dataframe(top_cost, use_container_width=True, hide_index=True)

        st.markdown(
            '<p class="kpi-analytics">Route view: destination + cost (no origin in source data)</p>',
            unsafe_allow_html=True,
        )

    st.sidebar.markdown("---")
    st.sidebar.caption(
        "Sources: `logistics_orders.csv` · `logistics_shipments.csv` (validated) · "
        "`shipment_report.csv` · `city_summary.json` (snapshots)"
    )


if __name__ == "__main__":
    main()
