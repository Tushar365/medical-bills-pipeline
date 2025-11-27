import pdfplumber
import re
import pandas as pd
import sqlite3
from pathlib import Path
from datetime import datetime
import json
import os

class MedicalBillPipeline:
    """
    Pipeline to extract medical bills from PDFs and create a relational database
    with orders and order_items tables.
    """
    
    def __init__(self, pdf_folder_path, db_path='medical_bills.db'):
        """
        Initialize the pipeline.
        
        Args:
            pdf_folder_path: Path to folder containing PDF files
            db_path: Path where SQLite database will be created
        """
        self.pdf_folder = Path(pdf_folder_path)
        self.db_path = db_path
        self.orders_data = []
        self.items_data = []
        
    def extract_text_from_pdf(self, pdf_path):
        """Extract all text from PDF file."""
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"
        return full_text
    
    def extract_customer_info(self, text):
        """Extract customer information from bill text."""
        customer_match = re.search(r'([A-Z\s]+(?:MEDICAL|PHARMACY|APOLLO|MEDICINE|STORE))', text, re.MULTILINE)
        if not customer_match:
            customer_match = re.search(r'^([A-Z\s]{5,})\s+Order No', text, re.MULTILINE)
        customer_name = customer_match.group(1).strip() if customer_match else "Not Found"
        
        phone_match = re.search(r'PHONE\s*:\s*([\d,\s]+)', text)
        phone = phone_match.group(1).strip() if phone_match else ""
        
        return customer_name, phone
    
    def extract_order_details(self, text):
        """Extract order details from bill text."""
        order_no_match = re.search(r'Order No[\s:]*(\d+)', text)
        order_no = order_no_match.group(1) if order_no_match else ""
        
        order_date_match = re.search(r'Ord Date:\s*([0-9/]+)', text)
        order_date = order_date_match.group(1) if order_date_match else ""
        
        total_match = re.search(r'ORD AMT\s*:\s*([\d.]+)', text)
        total_amount = total_match.group(1) if total_match else ""
        
        return order_no, order_date, total_amount
    
    def extract_medicines(self, text):
        """Extract medicine line items from bill text - EXACT WORKING LOGIC."""
        medicines = []
        lines = text.split('\n')
        
        for line in lines:
            if re.search(r'3004\d{4,5}', line):
                parts = line.strip().split()
                
                medicine_name_parts = []
                qty_idx = None
                
                for i, part in enumerate(parts):
                    if re.match(r'^\d+(\+\d+)?$', part) and i > 0:
                        qty_idx = i
                        break
                    medicine_name_parts.append(part)
                
                if qty_idx is None:
                    continue
                    
                medicine_name = ' '.join(medicine_name_parts).replace('$', '').strip()
                
                try:
                    qty = parts[qty_idx]
                    pack = parts[qty_idx + 1] if len(parts) > qty_idx + 1 else ""
                    
                    # Find HSN code
                    hsn = ""
                    hsn_idx = None
                    for i, part in enumerate(parts):
                        if re.match(r'3004\d{4,5}', part):
                            hsn = part
                            hsn_idx = i
                            break
                    
                    # Extract fields after HSN
                    # Typical order: HSN BATCH MRP EXPIRY RATE DISC% GST% NET_RATE NET_AMT
                    batch = parts[hsn_idx + 1] if hsn_idx and len(parts) > hsn_idx + 1 else ""
                    mrp = parts[hsn_idx + 2] if hsn_idx and len(parts) > hsn_idx + 2 else ""
                    expiry = parts[hsn_idx + 3] if hsn_idx and len(parts) > hsn_idx + 3 else ""
                    rate = parts[hsn_idx + 4] if hsn_idx and len(parts) > hsn_idx + 4 else ""
                    disc = parts[hsn_idx + 5] if hsn_idx and len(parts) > hsn_idx + 5 else ""
                    gst = parts[hsn_idx + 6] if hsn_idx and len(parts) > hsn_idx + 6 else ""
                    net_rate = parts[hsn_idx + 7] if hsn_idx and len(parts) > hsn_idx + 7 else ""
                    net_amt = parts[-1] if parts[-1].replace('.', '').isdigit() else ""
                    
                    medicines.append({
                        'medicine_name': medicine_name,
                        'qty': qty,  # Keep as string, don't convert yet
                        'pack': pack,
                        'hsn': hsn,
                        'batch': batch,
                        'mrp': mrp,
                        'expiry': expiry,
                        'rate': rate,
                        'disc_percent': disc,
                        'gst_percent': gst,
                        'net_rate': net_rate,
                        'net_amount': net_amt
                    })
                except Exception as e:
                    pass
        
        return medicines
    
    def process_single_pdf(self, pdf_path):
        """Process a single PDF file and extract order data."""
        print(f"Processing: {pdf_path.name}")
        
        try:
            # Extract text
            text = self.extract_text_from_pdf(pdf_path)
            
            # Extract information
            customer_name, phone = self.extract_customer_info(text)
            order_no, order_date, total_amount = self.extract_order_details(text)
            medicines = self.extract_medicines(text)
            
            if not order_no:
                print(f"  ⚠️ Warning: No order number found in {pdf_path.name}")
                return False
            
            # Store order data
            order_data = {
                'order_no': order_no,
                'order_date': order_date,
                'customer_name': customer_name,
                'customer_phone': phone,
                'total_amount': float(total_amount) if total_amount else 0.0,
                'total_items': len(medicines),
                'pdf_filename': pdf_path.name,
                'processed_at': datetime.now().isoformat()
            }
            self.orders_data.append(order_data)
            
            # Store items data - keeping qty as string initially
            for med in medicines:
                item_data = {
                    'order_no': order_no,
                    'medicine_name': med['medicine_name'],
                    'qty': med['qty'],  # Keep as string like in your original
                    'pack': med['pack'],
                    'hsn_code': med['hsn'],
                    'batch': med['batch'],
                    'mrp': med['mrp'],
                    'expiry_date': med['expiry'],
                    'rate': med['rate'],
                    'discount_percent': med['disc_percent'],
                    'gst_percent': med['gst_percent'],
                    'net_rate': med['net_rate'],
                    'net_amount': med['net_amount']
                }
                self.items_data.append(item_data)
            
            print(f"  ✅ Extracted: {len(medicines)} items from Order #{order_no}")
            return True
            
        except Exception as e:
            print(f"  ❌ Error processing {pdf_path.name}: {str(e)}")
            return False
    
    def process_all_pdfs(self):
        """Process all PDF files in the folder."""
        pdf_files = list(self.pdf_folder.glob('*.pdf'))
        
        if not pdf_files:
            print(f"❌ No PDF files found in {self.pdf_folder}")
            return False
        
        print(f"\n{'='*80}")
        print(f"Found {len(pdf_files)} PDF files to process")
        print(f"{'='*80}\n")
        
        successful = 0
        for pdf_file in pdf_files:
            if self.process_single_pdf(pdf_file):
                successful += 1
        
        print(f"\n{'='*80}")
        print(f"Processing Complete: {successful}/{len(pdf_files)} files successful")
        print(f"{'='*80}\n")
        
        return successful > 0
    
    def create_database(self):
        """Create SQLite database with orders and order_items tables."""
        if not self.orders_data:
            print("❌ No data to save to database")
            return False
        
        # Create connection
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create orders table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                order_no TEXT PRIMARY KEY,
                order_date TEXT,
                customer_name TEXT,
                customer_phone TEXT,
                total_amount REAL,
                total_items INTEGER,
                pdf_filename TEXT,
                processed_at TEXT
            )
        ''')
        
        # Create order_items table - qty as TEXT to preserve original format
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_no TEXT,
                medicine_name TEXT,
                qty TEXT,
                pack TEXT,
                hsn_code TEXT,
                batch TEXT,
                mrp TEXT,
                expiry_date TEXT,
                rate TEXT,
                discount_percent TEXT,
                gst_percent TEXT,
                net_rate TEXT,
                net_amount TEXT,
                FOREIGN KEY (order_no) REFERENCES orders (order_no)
            )
        ''')
        
        # Insert data
        orders_df = pd.DataFrame(self.orders_data)
        items_df = pd.DataFrame(self.items_data)
        
        orders_df.to_sql('orders', conn, if_exists='replace', index=False)
        items_df.to_sql('order_items', conn, if_exists='append', index=False)
        
        conn.commit()
        
        # Print summary
        print(f"\n{'='*80}")
        print("DATABASE CREATED SUCCESSFULLY")
        print(f"{'='*80}")
        print(f"Database: {self.db_path}")
        print(f"Orders table: {len(orders_df)} records")
        print(f"Order items table: {len(items_df)} records")
        print(f"{'='*80}\n")
        
        # Display sample queries
        print("Sample Data:\n")
        
        print("1. Orders Summary:")
        result = pd.read_sql_query("SELECT * FROM orders LIMIT 5", conn)
        print(result.to_string(index=False))
        
        print("\n2. Total Revenue:")
        result = pd.read_sql_query("SELECT SUM(total_amount) as total_revenue FROM orders", conn)
        print(f"   Total Revenue: ₹{result['total_revenue'][0]:.2f}")
        
        print("\n3. Sample Order Items:")
        result = pd.read_sql_query("""
            SELECT medicine_name, qty, pack, mrp, discount_percent, gst_percent, net_amount
            FROM order_items
            LIMIT 10
        """, conn)
        print(result.to_string(index=False))
        
        conn.close()
        return True
    
    def export_to_csv(self, output_folder='data/processed'):
        """Export orders and items to CSV files."""
        os.makedirs(output_folder, exist_ok=True)
        
        orders_df = pd.DataFrame(self.orders_data)
        items_df = pd.DataFrame(self.items_data)
        
        orders_csv = f"{output_folder}/orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        items_csv = f"{output_folder}/order_items_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        orders_df.to_csv(orders_csv, index=False)
        items_df.to_csv(items_csv, index=False)
        
        print(f"\n{'='*80}")
        print("CSV FILES EXPORTED")
        print(f"{'='*80}")
        print(f"✅ Orders: {orders_csv}")
        print(f"✅ Items:  {items_csv}")
        print(f"{'='*80}\n")
        
        return orders_csv, items_csv
    
    def run(self, export_csv=True):
        """Run the complete pipeline."""
        print(f"\n{'#'*80}")
        print("MEDICAL BILLS DATA PIPELINE")
        print(f"{'#'*80}\n")
        
        # Process all PDFs
        if not self.process_all_pdfs():
            return False
        
        # Create database
        if not self.create_database():
            return False
        
        # Export to CSV (optional)
        if export_csv:
            self.export_to_csv()
        
        print(f"\n{'#'*80}")
        print("PIPELINE COMPLETED SUCCESSFULLY! 🎉")
        print(f"{'#'*80}\n")
        
        return True


# USAGE
if __name__ == "__main__":
    # Initialize pipeline with your PDF folder path
    pdf_folder = "data/raw"
    
    # Create and run pipeline
    pipeline = MedicalBillPipeline(pdf_folder, db_path='data/database/medical_bills.db')
    pipeline.run(export_csv=True)