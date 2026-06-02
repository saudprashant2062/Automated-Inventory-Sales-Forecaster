"""
Configuration file for Inventory & Sales Forecasting System
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Data directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Output directories
OUTPUT_DIR = BASE_DIR / "outputs"
FORECAST_DIR = OUTPUT_DIR / "forecasts"
REPORT_DIR = OUTPUT_DIR / "reports"

# Create directories if they don't exist
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, FORECAST_DIR, REPORT_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# MySQL Configuration
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "password",  # Change this to your MySQL password
    "database": "inventory_forecasting",
    "port": 3306
}

# Forecasting Configuration
FORECAST_PERIOD = 30  # Days to forecast ahead
LOOKBACK_PERIOD = 90  # Historical data to use for training (days)
ARIMA_ORDER = (1, 1, 1)  # (p, d, q) for ARIMA
MIN_STOCK_ALERT = 20  # Minimum stock alert threshold
STOCKOUT_RISK_THRESHOLD = 0.3  # Probability threshold for stockout alerts (0-1)

# Data generation (Synthetic data)
PRODUCTS = ["Product_A", "Product_B", "Product_C", "Product_D", "Product_E"]
INITIAL_STOCK = {
    "Product_A": 500,
    "Product_B": 300,
    "Product_C": 400,
    "Product_D": 250,
    "Product_E": 600
}

# Random seed for reproducibility
RANDOM_SEED = 42
