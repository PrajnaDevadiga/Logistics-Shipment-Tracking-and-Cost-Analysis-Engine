import pandas as pd
import json


ORDERS_FILE = "logistics_orders.csv"
SHIPMENTS_FILE = "logistics_shipments.csv"


def load_data():

    orders_df = pd.read_csv(ORDERS_FILE)
    shipments_df = pd.read_csv(SHIPMENTS_FILE)

    return orders_df, shipments_df


def validate_shipment(row, valid_order_ids):

    # order_id must exist
    if row["order_id"] not in valid_order_ids:
        return False

    # shipment_date must be valid
    try:
        pd.to_datetime(row["shipment_date"])
    except:
        return False

    # shipping_cost must be greater than 0
    if row["shipping_cost"] <= 0:
        return False

    return True


def process_shipments():

    orders_df, shipments_df = load_data()

    valid_order_ids = set(orders_df["order_id"])

    valid_shipments = []

    for _, row in shipments_df.iterrows():

        # Convert shipment status safely
        shipment_status = str(row["shipment_status"]).strip().upper()

        # Ignore cancelled shipments
        if shipment_status == "CANCELLED":
            continue

        # Only delivered shipments count
        if shipment_status != "DELIVERED":
            continue

        # Validate shipment
        if validate_shipment(row, valid_order_ids):

            valid_shipments.append(row.to_dict())

    # Create dataframe
    valid_df = pd.DataFrame(valid_shipments)

    # Save shipment report
    valid_df.to_csv("shipment_report.csv", index=False)

    # Generate city summary
    city_summary_dict = {}

    # Handle empty dataframe safely
    if not valid_df.empty:

        city_summary = (
            valid_df.groupby("destination_city")["shipping_cost"]
            .agg(["count", "sum"])
            .reset_index()
        )

        for _, row in city_summary.iterrows():

            city_summary_dict[row["destination_city"]] = {
                "delivered_shipments": int(row["count"]),
                "total_shipping_cost": float(row["sum"])
            }

    # Save city summary JSON
    with open("city_summary.json", "w") as json_file:

        json.dump(city_summary_dict, json_file, indent=4)

    return valid_df, city_summary_dict


if __name__ == "__main__":

    shipment_df, city_summary = process_shipments()

    print("Shipment report generated successfully.")
    print("City summary generated successfully.")