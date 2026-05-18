# Importing unittest module for writing test cases
import unittest

# Importing required functions from main.py
from main import validate_shipment, process_shipments


# Creating a test class
# All test cases will be written inside this class
class TestLogistics(unittest.TestCase):

    # setUp() runs before every test case
    # Used to create common test data
    def setUp(self):

        # Sample valid order IDs
        self.valid_order_ids = {101, 102, 103}

    # ---------------------------------------------------------
    # Test Case 1
    # Checks whether invalid order_id is rejected
    # ---------------------------------------------------------
    def test_invalid_order_rejected(self):

        # Creating sample shipment data
        row = {
            "order_id": 999,  # Invalid order ID
            "shipment_date": "2026-05-01",
            "shipping_cost": 500,
        }

        # Calling validation function
        result = validate_shipment(row, self.valid_order_ids)

        # Expecting False because order_id is invalid
        self.assertFalse(result)

    # ---------------------------------------------------------
    # Test Case 2
    # Checks whether invalid shipment date is rejected
    # ---------------------------------------------------------
    def test_invalid_date_rejected(self):

        row = {
            "order_id": 101,
            "shipment_date": "invalid-date",  # Invalid date
            "shipping_cost": 500,
        }

        result = validate_shipment(row, self.valid_order_ids)

        # Expecting False because date is invalid
        self.assertFalse(result)

    # ---------------------------------------------------------
    # Test Case 3
    # Checks whether negative shipping cost is rejected
    # ---------------------------------------------------------
    def test_negative_shipping_cost_rejected(self):

        row = {
            "order_id": 101,
            "shipment_date": "2026-05-01",
            "shipping_cost": -100,  # Negative cost
        }

        result = validate_shipment(row, self.valid_order_ids)

        # Expecting False because shipping cost is negative
        self.assertFalse(result)

    # ---------------------------------------------------------
    # Test Case 4
    # Checks whether delivered shipments are counted
    # ---------------------------------------------------------
    def test_delivered_shipments_count(self):

        # Running shipment processing
        shipment_df, _ = process_shipments()

        # Checking whether dataframe has records
        self.assertGreater(len(shipment_df), 0)

    # ---------------------------------------------------------
    # Test Case 5
    # Checks total delivery cost calculation
    # ---------------------------------------------------------
    def test_delivery_cost_calculation(self):

        shipment_df, _ = process_shipments()

        # Calculating total shipping cost
        total_cost = shipment_df["shipping_cost"].sum()

        # Checking whether total cost is greater than 0
        self.assertGreater(total_cost, 0)

    # ---------------------------------------------------------
    # Test Case 6
    # Checks whether city summary JSON data is generated
    # ---------------------------------------------------------
    def test_city_summary_generation(self):

        _, city_summary = process_shipments()

        # Checking whether output is dictionary type
        self.assertIsInstance(city_summary, dict)


# This block runs the test cases
if __name__ == "__main__":

    unittest.main()