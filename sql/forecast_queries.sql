-- Inventory & Sales Forecasting Queries
-- Execute these queries against the forecast database for business intelligence

-- Query 1: Current Inventory Status
SELECT 
    product,
    MAX(current_stock) as current_inventory,
    AVG(daily_sales) as avg_daily_sales,
    MAX(date) as last_update
FROM sales_inventory
GROUP BY product
ORDER BY current_inventory;

-- Query 2: Forecast Accuracy Comparison
SELECT 
    product,
    model_type,
    COUNT(*) as forecast_count,
    ROUND(AVG(rmse), 4) as avg_rmse,
    ROUND(MIN(rmse), 4) as best_rmse,
    ROUND(MAX(rmse), 4) as worst_rmse
FROM forecasts
GROUP BY product, model_type
ORDER BY product, avg_rmse;

-- Query 3: High-Risk Products (Stockout Alert)
SELECT 
    product,
    alert_type,
    COUNT(*) as alert_count,
    MAX(alert_message) as latest_message,
    AVG(current_stock) as avg_current_stock,
    AVG(recommended_reorder) as avg_reorder_qty
FROM daily_alerts
WHERE alert_type IN ('STOCKOUT_RISK', 'LOW_INVENTORY')
GROUP BY product, alert_type
ORDER BY alert_count DESC;

-- Query 4: 30-Day Demand Forecast by Product
SELECT 
    product,
    SUM(forecasted_sales) as total_forecasted_demand,
    ROUND(AVG(forecasted_sales), 2) as avg_daily_forecast,
    MIN(forecasted_sales) as min_daily_forecast,
    MAX(forecasted_sales) as max_daily_forecast,
    ROUND(AVG(upper_bound), 2) as upper_confidence_avg,
    ROUND(AVG(lower_bound), 2) as lower_confidence_avg
FROM forecasts
WHERE forecast_date >= CURDATE()
GROUP BY product
ORDER BY total_forecasted_demand DESC;

-- Query 5: Alert Severity Distribution
SELECT 
    alert_type,
    COUNT(*) as total_alerts,
    AVG(current_stock) as avg_stock_at_alert,
    AVG(recommended_reorder) as avg_reorder_amount
FROM daily_alerts
GROUP BY alert_type
ORDER BY total_alerts DESC;

-- Query 6: Historical Sales Trend (Last 30 days)
SELECT 
    DATE(date) as sales_date,
    SUM(daily_sales) as total_daily_sales,
    AVG(current_stock) as avg_inventory,
    SUM(incoming_stock) as total_restocks
FROM sales_inventory
WHERE date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
GROUP BY DATE(date)
ORDER BY sales_date DESC;

-- Query 7: Reorder Recommendations
SELECT 
    product,
    MAX(current_stock) as current_level,
    ROUND(AVG(recommended_reorder), 0) as recommended_qty,
    COUNT(*) as alert_frequency,
    MAX(date) as last_alert
FROM daily_alerts
WHERE alert_type IN ('STOCKOUT_RISK', 'LOW_INVENTORY')
GROUP BY product
ORDER BY alert_frequency DESC;
