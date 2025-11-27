# Medical Bills Data Pipeline

A Python pipeline to extract data from medical bill PDFs and create a relational database.

## Features

- 📄 Batch process multiple PDF files
- 🗄️ Generate SQLite relational database (orders + order_items)
- 📊 Export to CSV format
- 🔍 Built-in analytics queries
- ✅ Error handling and logging

## Installation
```bash
pip install -r requirements.txt
```

## Quick Start
```python
from src.pipeline import MedicalBillPipeline

# Process PDFs
pipeline = MedicalBillPipeline('data/raw', db_path='data/database/bills.db')
pipeline.run(export_csv=True)
```

## Database Schema

### Orders Table
- order_no (PRIMARY KEY)
- order_date
- customer_name
- customer_phone
- total_amount
- total_items
- pdf_filename
- processed_at

### Order Items Table
- id (PRIMARY KEY, AUTO INCREMENT)
- order_no (FOREIGN KEY)
- medicine_name
- qty
- pack
- hsn_code
- batch
- mrp
- expiry_date
- rate
- discount_percent
- gst_percent
- net_rate
- net_amount

## Usage

See [docs/usage.md](docs/usage.md) for detailed documentation.

## License

MIT License# medical-bills-pipeline
