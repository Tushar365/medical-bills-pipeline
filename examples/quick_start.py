"""
Quick start example for Medical Bills Pipeline
"""
from src.pipeline import MedicalBillPipeline

def main():
    # Configure paths
    pdf_folder = "data/raw"
    db_path = "data/database/medical_bills.db"
    
    # Initialize and run pipeline
    print("Starting Medical Bills Pipeline...")
    pipeline = MedicalBillPipeline(pdf_folder, db_path)
    
    # Run with CSV export
    success = pipeline.run(export_csv=True)
    
    if success:
        print(f"\n✅ Pipeline completed!")
        print(f"   - Database: {db_path}")
        print(f"   - Orders processed: {len(pipeline.orders_data)}")
        print(f"   - Items extracted: {len(pipeline.items_data)}")
    else:
        print("\n❌ Pipeline failed!")

if __name__ == "__main__":
    main()