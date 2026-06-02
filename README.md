# Automated Inventory & Sales Forecaster

**Bridging Technical Predictive Analytics with Practical Operations Management**

## 📊 Project Overview

This system combines time-series forecasting with inventory management to predict product demand and automatically flag potential stockouts. Using ARIMA and Exponential Smoothing models, it provides actionable insights for operations teams to optimize stock levels and prevent supply chain disruptions.

### Key Features

- **Time-Series Forecasting**: Dual-model approach using ARIMA and Exponential Smoothing
- **Intelligent Model Selection**: Automatically chooses the best model based on RMSE validation
- **Stockout Risk Assessment**: Probabilistic analysis of inventory depletion
- **Automated Alerts**: Flags high-risk products with reorder recommendations
- **Excel Reporting**: Professional reports with forecasts, confidence intervals, and alerts
- **Relational Database**: SQLite (local) or MySQL (production) for historical tracking
- **SQL Analytics**: 7 pre-built queries for business intelligence

## 🏗️ Project Structure

```
inventory-sales-forecaster/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration & constants
│   ├── sample_data.py          # Synthetic data generation
│   ├── database.py             # Database operations (SQLite/MySQL)
│   ├── forecasting.py          # ARIMA & Exponential Smoothing models
│   ├── reporting.py            # Excel reports & alerts
│   └── main.py                 # Main pipeline orchestration
├── data/
│   ├── raw/                    # Raw sales & inventory data
│   └── processed/              # Processed data & database
├── outputs/
│   ├── forecasts/              # CSV forecast exports
│   └── reports/                # Excel reports & dashboards
├── sql/
│   └── forecast_queries.sql    # SQL analytics queries
├── requirements.txt
├── .gitignore
└── README.md
```

## 🚀 Quick Start

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd inventory-sales-forecaster
   ```

2. **Create virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Pipeline

```bash
python -m src.main
```

This will:
- Load or generate synthetic sales data
- Create time-series forecasts for each product
- Identify stockout risks
- Generate Excel reports and CSV exports
- Store results in the local SQLite database

## 📈 How It Works

### 1. Data Pipeline
- **Data Sources**: Historical sales records, inventory levels, restocking events
- **Preprocessing**: Handles seasonality, trends, and anomalies
- **Time Windows**: 90-day lookback for training, 30-day forecast horizon

### 2. Forecasting Models

**ARIMA (Auto-Regressive Integrated Moving Average)**
- Best for: Stationary data with clear trends
- Parameters: p=1, d=1, q=1 (configurable in `config.py`)
- Use case: Stable, predictable demand patterns

**Exponential Smoothing**
- Best for: Data with trend and seasonality
- Parameters: Additive trend and seasonal components (7-day seasonality)
- Use case: Products with weekly patterns

**Model Selection**: Automatically chooses the model with lower RMSE

### 3. Stockout Risk Analysis

Risk assessment based on:
- **Current Inventory**: Actual stock level
- **Forecasted Demand**: Predicted future sales
- **Probability Calculation**: Logistic function incorporating forecast variability
- **Alert Thresholds**: 
  - HIGH: >30% stockout probability OR stock < 20 units
  - MEDIUM: 10-30% probability with flags
  - INFO: Days of stock < 10 days

### 4. Automated Alerts

- **Severity Levels**: HIGH, MEDIUM, INFO
- **Recommended Actions**: Reorder quantities with justification
- **Storage**: Persisted in database for trend analysis

## 📊 Database Schema

### Tables

**sales_inventory**
```sql
- id (PRIMARY KEY)
- date: Transaction date
- product: Product identifier
- daily_sales: Units sold
- incoming_stock: Units received
- current_stock: Current inventory level
- price: Unit price
```

**forecasts**
```sql
- id (PRIMARY KEY)
- date: Forecast generation date
- product: Product identifier
- forecast_date: Date of forecast
- forecasted_sales: Predicted units
- upper_bound: 95% confidence upper bound
- lower_bound: 95% confidence lower bound
- model_type: 'ARIMA' or 'Exponential Smoothing'
- rmse: Model performance metric
```

**daily_alerts**
```sql
- id (PRIMARY KEY)
- date: Alert generation time
- product: Product identifier
- alert_type: 'STOCKOUT_RISK' | 'LOW_INVENTORY' | 'LOW_DAYS_OF_STOCK'
- alert_message: Description
- forecasted_stock: Projected inventory
- current_stock: Current inventory
- recommended_reorder: Reorder quantity
```

## 🔍 Analytics Queries

The `sql/forecast_queries.sql` file contains 7 pre-built queries:

1. **Current Inventory Status**: Real-time stock levels and sales rates
2. **Forecast Accuracy Comparison**: Model performance metrics
3. **High-Risk Products**: Stockout alerts by product
4. **30-Day Demand Forecast**: Total and average expected sales
5. **Alert Severity Distribution**: Alert types and impact
6. **Historical Sales Trend**: 30-day sales patterns
7. **Reorder Recommendations**: Action items for procurement

Run queries in Excel/BI tools by connecting to the SQLite database or MySQL instance.

## 📋 Configuration

Edit `src/config.py` to customize:

```python
# Forecasting
FORECAST_PERIOD = 30              # Days ahead to predict
LOOKBACK_PERIOD = 90              # Historical data window
ARIMA_ORDER = (1, 1, 1)           # ARIMA (p, d, q)

# Alerts
MIN_STOCK_ALERT = 20              # Low inventory threshold
STOCKOUT_RISK_THRESHOLD = 0.3     # Risk probability threshold (0-1)

# Products
PRODUCTS = ["Product_A", "Product_B", "Product_C", "Product_D", "Product_E"]
INITIAL_STOCK = {...}             # Starting inventory per product

# Database
MYSQL_CONFIG = {                  # For MySQL integration
    "host": "localhost",
    "user": "root",
    "password": "password",
    "database": "inventory_forecasting"
}
```

## 📁 Input/Output

### Inputs
- **Synthetic Data** (default): Automatically generated if no raw data exists
- **Custom Data**: Place CSV file in `data/raw/` with columns: `date`, `product`, `daily_sales`, `incoming_stock`, `current_stock`, `price`

### Outputs

**Excel Reports** (`outputs/reports/`)
- Executive Summary (alerts and forecast overview)
- Detailed Forecasts (30-day predictions with confidence intervals)
- Alerts (all flagged items with recommendations)
- Historical Data (last 30 days trends)

**CSV Exports** (`outputs/forecasts/`)
- Timestamped forecast files for integration with external systems

**Database** (`data/processed/forecast.db`)
- SQLite database with all historical forecasts and alerts for trend analysis

## 🔌 Database Integration

### SQLite (Default - Local Development)
- Automatically created at `data/processed/forecast.db`
- No setup required
- Perfect for testing and small-scale deployments

### MySQL (Production)
1. Create database:
   ```sql
   CREATE DATABASE inventory_forecasting;
   ```

2. Update connection in `src/config.py`

3. Run pipeline - tables created automatically

## 📈 Performance Metrics

The system tracks:
- **RMSE** (Root Mean Square Error): Forecast accuracy
- **Days of Stock**: Inventory runway
- **Stockout Probability**: Risk quantification
- **Forecast Confidence Intervals**: 95% bounds for risk assessment

## 🛠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| "Insufficient data" warning | Use more than 90 days of historical data |
| ARIMA fitting failure | Check for extreme outliers; reduce ARIMA_ORDER |
| MySQL connection error | Verify credentials and database exists |
| Empty alert list | Adjust MIN_STOCK_ALERT or STOCKOUT_RISK_THRESHOLD |

## 📚 Technologies Used

- **Forecasting**: Statsmodels (ARIMA, Exponential Smoothing)
- **Data Processing**: Pandas, NumPy
- **Database**: SQLAlchemy ORM, SQLite/MySQL
- **Reporting**: OpenPyXL (Excel), Pandas
- **Validation**: Scikit-Learn (RMSE metrics)

## 📝 Sample Output

```
================================================================================
AUTOMATED INVENTORY & SALES FORECASTING SYSTEM
================================================================================

[1/5] Loading sales and inventory data...
✓ Loaded 750 records, 5 products

[2/5] Setting up database and loading data...
✓ Database initialized and data loaded

[3/5] Generating forecasts...
  ✓ Product_A: Forecast generated (ARIMA, RMSE=2.45)
  ✓ Product_B: Forecast generated (Exponential Smoothing, RMSE=1.87)
  ✓ Product_C: Forecast generated (ARIMA, RMSE=3.12)
  ✓ Product_D: Forecast generated (Exponential Smoothing, RMSE=2.01)
  ✓ Product_E: Forecast generated (ARIMA, RMSE=2.88)

[4/5] Analyzing stockout risks...
✓ Generated 3 alerts
  - HIGH: 1 alerts
  - MEDIUM: 2 alerts

================================================================================
FORECASTING SUMMARY
================================================================================
Total Forecasted Demand (30 days): 1,245 units
Average Daily Demand: 41.5 units
High Confidence Range (95%): 892 - 1,598 units

Products Analyzed: Product_A, Product_B, Product_C, Product_D, Product_E
================================================================================
Pipeline completed successfully!
================================================================================
```

## 📞 Support & Future Enhancements

Potential extensions:
- Machine Learning models (RNN, Prophet)
- Multi-location inventory optimization
- Integration with ERP systems
- Real-time dashboard with Streamlit
- API for external system integration
- Automated reorder placement

## 📄 License

This project is provided as-is for educational and operational purposes.

---

**Created**: January 2026  
**Version**: 1.0.0  
**Status**: Production Ready
