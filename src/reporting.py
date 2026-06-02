"""
Reporting system with stockout alerts and Excel exports
"""
import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime, timedelta
from pathlib import Path
from config import MIN_STOCK_ALERT, STOCKOUT_RISK_THRESHOLD, REPORT_DIR, FORECAST_DIR, FORECAST_PERIOD

def identify_stockout_risks(current_inventory, forecast_sales):
    """
    Identify products at risk of stockout
    
    Args:
        current_inventory: Current stock level
        forecast_sales: Forecasted daily sales (Series or list)
    
    Returns:
        Dictionary with risk assessment
    """
    # Calculate days of stock remaining
    daily_avg_sales = np.mean(forecast_sales)
    
    if daily_avg_sales > 0:
        days_of_stock = current_inventory / daily_avg_sales
    else:
        days_of_stock = float('inf')
    
    # Calculate stockout probability based on forecast variability
    if len(forecast_sales) > 1:
        forecast_std = np.std(forecast_sales)
        stockout_probability = 1 / (1 + np.exp(-((MIN_STOCK_ALERT - daily_avg_sales) / (forecast_std + 0.1))))
    else:
        stockout_probability = 0 if daily_avg_sales < MIN_STOCK_ALERT else 0.5
    
    # Clip probability to [0, 1]
    stockout_probability = np.clip(stockout_probability, 0, 1)
    
    return {
        'days_of_stock': days_of_stock,
        'daily_avg_sales': daily_avg_sales,
        'stockout_probability': stockout_probability,
        'at_risk': (stockout_probability > STOCKOUT_RISK_THRESHOLD) or (current_inventory < MIN_STOCK_ALERT)
    }

def generate_alerts(sales_data, forecasts, current_inventory):
    """
    Generate stockout and low inventory alerts
    
    Args:
        sales_data: Historical sales data (DataFrame)
        forecasts: Forecast results (DataFrame)
        current_inventory: Dictionary of current stock levels by product
    
    Returns:
        DataFrame with alert records
    """
    alerts = []
    
    products = forecasts['product'].unique()
    
    for product in products:
        forecast_data = forecasts[forecasts['product'] == product].copy()
        sales_history = sales_data[sales_data['product'] == product].copy()
        
        if len(forecast_data) == 0 or len(sales_history) == 0:
            continue
        
        current_stock = current_inventory.get(product, 0)
        forecast_sales = forecast_data['forecast'].values
        
        # Risk assessment
        risk = identify_stockout_risks(current_stock, forecast_sales)
        
        # Generate alerts
        if risk['at_risk']:
            # Estimate required reorder quantity
            projected_stock = current_stock - np.sum(forecast_sales[:7])  # 7-day projection
            reorder_quantity = max(0, 50 - projected_stock)  # Target to maintain 50 units
            
            if risk['stockout_probability'] > STOCKOUT_RISK_THRESHOLD:
                alerts.append({
                    'product': product,
                    'alert_type': 'STOCKOUT_RISK',
                    'alert_message': f"HIGH RISK: {product} has {risk['stockout_probability']:.1%} probability of stockout in next 30 days",
                    'current_stock': current_stock,
                    'forecasted_stock': int(projected_stock),
                    'recommended_reorder': int(reorder_quantity),
                    'severity': 'HIGH'
                })
            elif current_stock < MIN_STOCK_ALERT:
                alerts.append({
                    'product': product,
                    'alert_type': 'LOW_INVENTORY',
                    'alert_message': f"WARNING: {product} stock ({current_stock}) below minimum threshold ({MIN_STOCK_ALERT})",
                    'current_stock': current_stock,
                    'forecasted_stock': int(projected_stock),
                    'recommended_reorder': int(reorder_quantity),
                    'severity': 'MEDIUM'
                })
        
        # Days of stock warning
        if risk['days_of_stock'] < 10 and risk['days_of_stock'] > 0:
            alerts.append({
                'product': product,
                'alert_type': 'LOW_DAYS_OF_STOCK',
                'alert_message': f"INFO: {product} has only {risk['days_of_stock']:.1f} days of stock at current sales rate",
                'current_stock': current_stock,
                'forecasted_stock': int(projected_stock),
                'recommended_reorder': int(np.ceil(risk['daily_avg_sales'] * 14)),  # Reorder for 14 days
                'severity': 'INFO'
            })
    
    if alerts:
        return pd.DataFrame(alerts)
    else:
        return pd.DataFrame(columns=['product', 'alert_type', 'alert_message', 'current_stock', 
                                     'forecasted_stock', 'recommended_reorder', 'severity'])

def create_excel_report(sales_data, forecasts, alerts, output_filename=None):
    """
    Create comprehensive Excel report with forecasts and alerts
    
    Args:
        sales_data: Historical sales (DataFrame)
        forecasts: Forecast results (DataFrame)
        alerts: Alert records (DataFrame)
        output_filename: Optional custom filename
    
    Returns:
        Path to created Excel file
    """
    if output_filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"Inventory_Forecast_Report_{timestamp}.xlsx"
    
    output_path = REPORT_DIR / output_filename
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Sheet 1: Executive Summary
        summary_data = []
        for product in forecasts['product'].unique():
            product_forecasts = forecasts[forecasts['product'] == product]
            product_alerts = alerts[alerts['product'] == product]
            
            summary_data.append({
                'Product': product,
                'Total Forecasted Demand (30d)': int(product_forecasts['forecast'].sum()),
                'Avg Daily Sales': f"{product_forecasts['forecast'].mean():.1f}",
                'Alert Count': len(product_alerts),
                'Alert Severity': product_alerts['severity'].max() if len(product_alerts) > 0 else 'NONE'
            })
        
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='Executive Summary', index=False)
        
        # Sheet 2: Detailed Forecasts
        forecast_export = forecasts[['product', 'forecast_date', 'forecast', 'lower_bound', 
                                     'upper_bound', 'model_type', 'rmse']].copy()
        forecast_export['forecast'] = forecast_export['forecast'].astype(int)
        forecast_export['lower_bound'] = forecast_export['lower_bound'].astype(int)
        forecast_export['upper_bound'] = forecast_export['upper_bound'].astype(int)
        forecast_export = forecast_export.sort_values(['product', 'forecast_date'])
        forecast_export.to_excel(writer, sheet_name='Forecasts', index=False)
        
        # Sheet 3: Alerts
        if len(alerts) > 0:
            alerts_export = alerts[['product', 'alert_type', 'alert_message', 'current_stock', 
                                    'forecasted_stock', 'recommended_reorder', 'severity']].copy()
            alerts_export = alerts_export.sort_values(['severity', 'product'], 
                                                      ascending=[True, True])
            alerts_export.to_excel(writer, sheet_name='Alerts', index=False)
        else:
            no_alerts_df = pd.DataFrame({'Message': ['No alerts generated']})
            no_alerts_df.to_excel(writer, sheet_name='Alerts', index=False)
        
        # Sheet 4: Historical Data (last 30 days)
        last_30_days = sales_data[sales_data['date'] >= (datetime.now() - timedelta(days=30))]
        daily_summary = last_30_days.groupby('date').agg({
            'daily_sales': 'sum',
            'incoming_stock': 'sum',
            'current_stock': 'mean'
        }).reset_index()
        daily_summary.to_excel(writer, sheet_name='Historical Data', index=False)
    
    print(f"✓ Excel report generated: {output_path}")
    return output_path

def export_forecasts_to_csv(forecasts, filename=None):
    """Export forecasts to CSV for easy sharing"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"forecasts_{timestamp}.csv"
    
    output_path = FORECAST_DIR / filename
    export_df = forecasts[['product', 'forecast_date', 'forecast', 'lower_bound', 'upper_bound']].copy()
    export_df.to_csv(output_path, index=False)
    print(f"✓ Forecasts exported to CSV: {output_path}")
    
    return output_path

def print_alert_summary(alerts):
    """Print alerts to console for immediate visibility"""
    if len(alerts) == 0:
        print("\n✓ No critical alerts")
        return
    
    print("\n" + "="*80)
    print("INVENTORY ALERTS")
    print("="*80)
    
    for severity in ['HIGH', 'MEDIUM', 'INFO']:
        severity_alerts = alerts[alerts['severity'] == severity]
        if len(severity_alerts) > 0:
            print(f"\n{severity} SEVERITY ({len(severity_alerts)} alerts):")
            print("-" * 80)
            for _, alert in severity_alerts.iterrows():
                print(f"  • {alert['product']}: {alert['alert_message']}")
                print(f"    Current: {alert['current_stock']} units | " \
                      f"Projected: {alert['forecasted_stock']} units | " \
                      f"Reorder: {alert['recommended_reorder']} units")

if __name__ == "__main__":
    print("Reporting module ready for import")
