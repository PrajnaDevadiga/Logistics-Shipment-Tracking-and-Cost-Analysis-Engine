# Logistics Shipment Tracking & Cost Analysis

A Python project for validating logistics shipment data, generating delivery reports, and exploring metrics through an interactive Streamlit dashboard.

## Features

- **Data validation** — Filters shipments against order records, valid dates, and positive shipping costs
- **Delivered-only reporting** — Builds `shipment_report.csv` from delivered, non-cancelled shipments
- **City summaries** — Aggregates delivered shipments and total shipping cost per destination city (`city_summary.json`)
- **Interactive dashboard** — KPIs, filters, Plotly charts, shipment lookup, cost analysis, and CSV exports
- **Unit tests** — Coverage for validation rules and report generation

## Project structure

```
User Story19/
├── main.py                 # Batch processing: validate → report + city summary
├── test.py                 # unittest suite
├── requirements.txt
├── logistics_orders.csv    # Source: order master data
├── logistics_shipments.csv # Source: shipment records
├── shipment_report.csv     # Generated: valid delivered shipments
├── city_summary.json       # Generated: per-city delivery stats
└── dashboard/
    ├── app.py              # Streamlit entry point
    ├── charts.py           # Plotly chart builders
    ├── data_loader.py      # CSV/JSON loading + validation (mirrors main.py)
    ├── filters.py          # Sidebar filter logic
    └── metrics.py          # KPI and aggregation helpers
```

## Requirements

- Python 3.9+
- Dependencies (see `requirements.txt`):
  - `pandas`
  - `streamlit`
  - `plotly`

## Setup

1. Clone or open this folder.
2. Create and activate a virtual environment (recommended):

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Usage

### 1. Generate reports (batch)

From the project root:

```bash
python main.py
```

This reads `logistics_orders.csv` and `logistics_shipments.csv`, applies validation rules, and writes:

- `shipment_report.csv` — delivered shipments that pass validation
- `city_summary.json` — per-city `delivered_shipments` and `total_shipping_cost`

### 2. Run the dashboard

From the project root:

```bash
streamlit run dashboard/app.py
```

The app opens in your browser with pages for Overview, Shipment lookup, Delivery insights, Cost analysis, City analytics, Data tables, and Advanced analytics. Use the sidebar to filter by status, city, date range, and shipping cost.

### 3. Run tests

```bash
python -m unittest test.py
```

Or:

```bash
python test.py
```

## Data format

### `logistics_orders.csv`

| Column       | Description        |
|-------------|--------------------|
| `order_id`  | Unique order ID    |
| `customer_id` | Customer reference |
| `order_amount` | Order value     |

### `logistics_shipments.csv`

| Column             | Description                          |
|--------------------|--------------------------------------|
| `shipment_id`      | Unique shipment ID                   |
| `order_id`         | Must exist in orders file            |
| `destination_city` | Delivery city                      |
| `shipment_status`  | e.g. Delivered, Cancelled, In Transit |
| `shipping_cost`    | Must be &gt; 0 for valid rows        |
| `shipment_date`    | Parseable date                       |

## Validation rules

A shipment row is included in reports only when:

1. `order_id` exists in `logistics_orders.csv`
2. `shipment_date` parses as a valid datetime
3. `shipping_cost` is greater than zero
4. `shipment_status` is **DELIVERED** (case-insensitive; cancelled and other statuses are excluded)

The dashboard uses the same validation logic via `main.validate_shipment` for consistency with batch output.

## Dashboard highlights

| Section              | What you get                                              |
|----------------------|-----------------------------------------------------------|
| Overview             | Status charts, cost by city, trends, city summary bars    |
| Shipment lookup      | Search or select by Order ID                              |
| Delivery insights    | Delivered vs cancelled, city tables, map view               |
| Cost analysis        | Cost by city, trends, averages, top spenders              |
| City analytics       | Delivered counts and costs; compare with `city_summary.json` |
| Data tables          | Filterable tables and CSV downloads                       |
| Advanced analytics   | Success rate, trends, costliest shipments                 |

## Notes

- Run `main.py` before relying on `shipment_report.csv` or `city_summary.json` in the dashboard’s snapshot sections.
- Currency in the UI is shown as INR (₹).
- Map coordinates are provided for major Indian cities in `dashboard/data_loader.py`.


