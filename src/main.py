"""
Main pipeline: Orchestrates data loading, forecasting, alerting, and reporting
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys

from config import PRODUCTS, LOOKBACK_PERIOD, FORECAST_PERIOD, PROCESSED_DATA_DIR, RAW_DATA_DIR, MYSQL_CONFIG
from sample_data import generate_synthetic_data
from database import create_sqlite_connection, insert_sales_data, insert_forecast, insert_alert, get_sales_by_product
from forecasting import generate_combined_forecast
from reporting import generate_alerts, create_excel_report, export_forecasts_to_csv, print_alert_summary

def main():
    """Main pipeline execution"""
    print("\n" + "="*80)
    print("AUTOMATED INVENTORY & SALES FORECASTING SYSTEM")
    print("="*80)
    
    # Step 1: Generate or load data
    print("\n[1/5] Loading sales and inventory data...")
    raw_data_path = RAW_DATA_DIR / "synthetic_sales_inventory.csv"
    
    if raw_data_path.exists():
        print(f"  Loading existing data from {raw_data_path.name}")
        df = pd.read_csv(raw_data_path)
    else:
        print("  Generating synthetic sales data...")
        df = generate_synthetic_data(days=150)
    
    df['date'] = pd.to_datetime(df['date'])
    print(f"✓ Loaded {len(df)} records, {df['product'].nunique()} products")
    
    # Step 2: Database setup and data insertion
    print("\n[2/5] Setting up database and loading data...")
    try:
        engine, session = create_sqlite_connection()
        insert_sales_data(df, session)
        print("✓ Database initialized and data loaded")
    except Exception as e:
        print(f"✗ Database error: {str(e)}")
        return
    
    # Step 3: Generate forecasts
    print("\n[3/5] Generating forecasts...")
    all_forecasts = []
    current_inventory = {}
    
    for product in PRODUCTS:
        product_data = df[df['product'] == product].sort_values('date').copy()
        
        # Get current inventory
        latest_record = product_data.iloc[-1] if len(product_data) > 0 else None
        if latest_record is not None:
            current_inventory[product] = int(latest_record['current_stock'])
        
        # Get data within lookback period
        lookback_date = df['date'].max() - timedelta(days=LOOKBACK_PERIOD)
        lookback_data = product_data[product_data['date'] >= lookback_date].copy()
        
        if len(lookback_data) < 10:
            print(f"  ⚠ {product}: Insufficient data ({len(lookback_data)} records)")
            continue
        
        # Generate forecast
        forecast = generate_combined_forecast(lookback_data, product)
        if forecast is not None:
            all_forecasts.append(forecast)
            print(f"  ✓ {product}: Forecast generated ({forecast['model_type'].iloc[0]}, RMSE={forecast['rmse'].iloc[0]:.2f})")
        else:
            print(f"  ✗ {product}: Failed to generate forecast")
    
    if len(all_forecasts) == 0:
        print("✗ No forecasts generated")
        return
    
    forecasts_df = pd.concat(all_forecasts, ignore_index=True)
    print(f"✓ Generated {len(forecasts_df)} forecast points across {forecasts_df['product'].nunique()} products")
    
    # Insert forecasts into database
    try:
        for model_type in forecasts_df['model_type'].unique():
            model_data = forecasts_df[forecasts_df['model_type'] == model_type]
            rmse_val = model_data['rmse'].iloc[0]
            insert_forecast(model_data, model_type, rmse_val, session)
    except Exception as e:
        print(f"  ⚠ Error inserting forecasts: {str(e)}")
    
    # Step 4: Identify stockout risks and generate alerts
    print("\n[4/5] Analyzing stockout risks...")
    alerts_df = generate_alerts(df, forecasts_df, current_inventory)
    
    if len(alerts_df) > 0:
        print(f"✓ Generated {len(alerts_df)} alerts")
        alert_counts = alerts_df['severity'].value_counts()
        for severity in ['HIGH', 'MEDIUM', 'INFO']:
            count = alert_counts.get(severity, 0)
            if count > 0:
                print(f"  - {severity}: {count} alerts")
        
        # Insert alerts into database
        try:
            insert_alert(alerts_df, session)
        except Exception as e:
            print(f"  ⚠ Error inserting alerts: {str(e)}")
    else:
        print("✓ No critical alerts")
    
    # Step 5: Generate reports
    print("\n[5/5] Generating reports...")
    
    # Excel report
    try:
        excel_path = create_excel_report(df, forecasts_df, alerts_df)
        print(f"✓ Excel report created")
    except Exception as e:
        print(f"✗ Excel report generation failed: {str(e)}")
    
    # CSV export
    try:
        csv_path = export_forecasts_to_csv(forecasts_df)
        print(f"✓ CSV exports created")
    except Exception as e:
        print(f"✗ CSV export failed: {str(e)}")
    
    # Console summary
    print_alert_summary(alerts_df)
    
    # Print statistics
    print("\n" + "="*80)
    print("FORECASTING SUMMARY")
    print("="*80)
    print(f"Total Forecasted Demand (30 days): {int(forecasts_df['forecast'].sum())} units")
    print(f"Average Daily Demand: {forecasts_df['forecast'].mean():.1f} units")
    print(f"High Confidence Range (95%): {int(forecasts_df['lower_bound'].sum())} - {int(forecasts_df['upper_bound'].sum())} units")
    print(f"\nProducts Analyzed: {', '.join(PRODUCTS)}")
    print(f"Database Location: {PROCESSED_DATA_DIR / 'forecast.db'}")
    
    session.close()
    
    print("\n" + "="*80)
    print("Pipeline completed successfully!")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()
