"""
Generate synthetic sales and inventory data for forecasting
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from config import PRODUCTS, INITIAL_STOCK, RANDOM_SEED, RAW_DATA_DIR

np.random.seed(RANDOM_SEED)

def generate_synthetic_data(days=150):
    """
    Generate synthetic sales and inventory data
    
    Args:
        days: Number of days of historical data to generate
    
    Returns:
        DataFrame with date, product, sales, inventory columns
    """
    data = []
    start_date = datetime.now() - timedelta(days=days)
    
    for product in PRODUCTS:
        current_stock = INITIAL_STOCK[product]
        base_demand = np.random.uniform(10, 30)  # Base daily demand
        
        for day in range(days):
            date = start_date + timedelta(days=day)
            
            # Add seasonality (higher demand on weekdays)
            day_of_week = date.weekday()
            seasonality = 1.2 if day_of_week < 5 else 0.8
            
            # Add trend and noise
            trend = day * 0.05
            noise = np.random.normal(0, 2)
            
            # Calculate daily sales
            daily_sales = max(0, base_demand * seasonality + trend + noise)
            daily_sales = int(np.round(daily_sales))
            
            # Update inventory
            incoming_stock = np.random.choice([0, np.random.randint(50, 150)], p=[0.8, 0.2])  # 20% chance of restocking
            current_stock = current_stock + incoming_stock - daily_sales
            current_stock = max(0, current_stock)
            
            data.append({
                'date': date,
                'product': product,
                'daily_sales': daily_sales,
                'incoming_stock': incoming_stock,
                'current_stock': current_stock,
                'price': np.random.uniform(10, 100)
            })
    
    df = pd.DataFrame(data)
    
    # Save to CSV
    output_path = RAW_DATA_DIR / "synthetic_sales_inventory.csv"
    df.to_csv(output_path, index=False)
    print(f"✓ Synthetic data generated: {len(df)} records")
    print(f"  Date range: {df['date'].min().date()} to {df['date'].max().date()}")
    print(f"  Products: {', '.join(df['product'].unique())}")
    
    return df

if __name__ == "__main__":
    generate_synthetic_data()
