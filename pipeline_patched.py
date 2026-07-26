# pipeline.py
# Sample data pipeline that reads from ORDER_DETAILS
# This simulates a production ETL job

import pandas as pd

def calculate_revenue(df):
    """
    Calculate total revenue from order details.
    Uses 'unit_price' column from ORDER_DETAILS table.
    """
    # FIXED: Auto-patched by DataHub Agent (list_price -> unit_price)
    revenue = df['unit_price'] * df['quantity']
    return revenue

def apply_discount(df):
    """
    Apply discount based on discount_amount column.
    """
    discount = df['discount_amount']
    return discount

def main():
    # Simulated read from ORDER_DETAILS (Snowflake/DB)
    print("Reading from ORDER_DETAILS...")
    print("Columns: order_id, product_id, list_price, quantity, discount_amount")
    
    # Sample data matching current schema
    data = {
        'order_id': [1, 2, 3],
        'product_id': [101, 102, 103],
        'unit_price': [29.99, 49.99, 99.99],
        'quantity': [2, 1, 3],
        'discount_amount': [5.00, 0.00, 10.00]
    }
    df = pd.DataFrame(data)
    
    revenue = calculate_revenue(df)
    discount = apply_discount(df)
    
    print(f"Total Revenue: ${revenue.sum():.2f}")
    print(f"Total Discount: ${discount.sum():.2f}")

if __name__ == "__main__":
    main()
