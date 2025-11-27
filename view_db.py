import sqlite3
import pandas as pd

# Connect to database
conn = sqlite3.connect('data/database/medical_bills.db')

# View all orders
print("\n" + "="*80)
print("ALL ORDERS")
print("="*80)
orders = pd.read_sql_query("SELECT * FROM orders", conn)
print(orders)

# View all order items
print("\n" + "="*80)
print("ALL ORDER ITEMS")
print("="*80)
items = pd.read_sql_query("SELECT * FROM order_items LIMIT 20", conn)
print(items)

# Total revenue
print("\n" + "="*80)
print("ANALYTICS")
print("="*80)
revenue = pd.read_sql_query("SELECT SUM(total_amount) as total_revenue FROM orders", conn)
print(f"Total Revenue: ₹{revenue['total_revenue'][0]:.2f}")

# Top medicines
print("\nTop 10 Medicines by Quantity:")
top_meds = pd.read_sql_query("""
    SELECT medicine_name, SUM(qty) as total_qty, COUNT(*) as order_count
    FROM order_items
    GROUP BY medicine_name
    ORDER BY total_qty DESC
    LIMIT 10
""", conn)
print(top_meds)

conn.close()