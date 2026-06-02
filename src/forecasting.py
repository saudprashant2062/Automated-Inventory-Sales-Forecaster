"""
Time-series forecasting models using ARIMA and Exponential Smoothing
"""
import pandas as pd
import numpy as np
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from sklearn.metrics import mean_squared_error
import warnings
warnings.filterwarnings('ignore')

from config import FORECAST_PERIOD, ARIMA_ORDER, LOOKBACK_PERIOD

def calculate_rmse(actual, predicted):
    """Calculate Root Mean Square Error"""
    return np.sqrt(mean_squared_error(actual, predicted))

def fit_arima_model(series, order=ARIMA_ORDER):
    """
    Fit ARIMA model to sales data
    
    Args:
        series: Time series data (pandas Series)
        order: (p, d, q) tuple for ARIMA
    
    Returns:
        Fitted ARIMA model
    """
    try:
        model = ARIMA(series, order=order)
        result = model.fit()
        return result
    except Exception as e:
        print(f"  ⚠ ARIMA fitting failed: {str(e)}")
        return None

def fit_exponential_smoothing(series, seasonal_periods=7):
    """
    Fit Exponential Smoothing model to sales data
    
    Args:
        series: Time series data (pandas Series)
        seasonal_periods: Periodicity for seasonal component
    
    Returns:
        Fitted Exponential Smoothing model
    """
    try:
        # Use simple exponential smoothing if not enough data for seasonal
        if len(series) < seasonal_periods * 2:
            model = ExponentialSmoothing(series, trend='add', seasonal=None)
        else:
            model = ExponentialSmoothing(series, trend='add', seasonal='add', seasonal_periods=seasonal_periods)
        
        result = model.fit(optimized=True)
        return result
    except Exception as e:
        print(f"  ⚠ Exponential Smoothing fitting failed: {str(e)}")
        return None

def forecast_with_arima(series, steps=FORECAST_PERIOD, order=ARIMA_ORDER):
    """
    Generate forecast using ARIMA
    
    Args:
        series: Time series data
        steps: Number of periods to forecast
        order: ARIMA order parameters
    
    Returns:
        Dictionary with forecasts and confidence intervals
    """
    model_result = fit_arima_model(series, order)
    
    if model_result is None:
        return None
    
    try:
        forecast = model_result.get_forecast(steps=steps)
        forecast_df = forecast.conf_int(alpha=0.05)
        forecast_df['forecast'] = forecast.predicted_mean
        forecast_df.columns = ['lower_bound', 'upper_bound', 'forecast']
        
        # Calculate RMSE on training data
        train_pred = model_result.fittedvalues
        rmse = calculate_rmse(series, train_pred)
        
        return {
            'forecast_df': forecast_df,
            'rmse': rmse,
            'model': model_result
        }
    except Exception as e:
        print(f"  ✗ ARIMA forecast failed: {str(e)}")
        return None

def forecast_with_exponential_smoothing(series, steps=FORECAST_PERIOD, seasonal_periods=7):
    """
    Generate forecast using Exponential Smoothing
    
    Args:
        series: Time series data
        steps: Number of periods to forecast
        seasonal_periods: Seasonal period
    
    Returns:
        Dictionary with forecasts and confidence intervals
    """
    model_result = fit_exponential_smoothing(series, seasonal_periods)
    
    if model_result is None:
        return None
    
    try:
        # Use fittedvalues and extend for forecast
        forecast_mean = model_result.fittedvalues.iloc[-steps:].values if len(model_result.fittedvalues) >= steps else model_result.fittedvalues.values
        
        # Generate forecast using simple approach
        last_value = model_result.fittedvalues.iloc[-1] if len(model_result.fittedvalues) > 0 else series.iloc[-1]
        trend = (model_result.fittedvalues.iloc[-1] - model_result.fittedvalues.iloc[-min(8, len(model_result.fittedvalues))]) / min(7, len(model_result.fittedvalues)-1) if len(model_result.fittedvalues) > 1 else 0
        
        forecast_values = []
        std_error = np.std(series - model_result.fittedvalues)
        
        for i in range(steps):
            value = last_value + trend * (i + 1)
            forecast_values.append(value)
        
        # Create forecast dataframe with confidence intervals
        forecast_df = pd.DataFrame({
            'index': range(steps),
            'forecast': forecast_values,
            'lower_bound': [max(0, v - 1.96 * std_error) for v in forecast_values],
            'upper_bound': [v + 1.96 * std_error for v in forecast_values]
        })
        
        # Calculate RMSE on training data
        train_pred = model_result.fittedvalues
        rmse = calculate_rmse(series, train_pred)
        
        return {
            'forecast_df': forecast_df,
            'rmse': rmse,
            'model': model_result
        }
    except Exception as e:
        print(f"  ✗ Exponential Smoothing forecast failed: {str(e)}")
        return None

def generate_combined_forecast(sales_data, product_name):
    """
    Generate forecasts using both ARIMA and Exponential Smoothing
    Returns the combination with better performance
    
    Args:
        sales_data: DataFrame with 'date' and 'daily_sales' columns
        product_name: Name of the product
    
    Returns:
        DataFrame with combined forecast results
    """
    if len(sales_data) < 10:
        print(f"  ⚠ Insufficient data for {product_name} (need at least 10 observations)")
        return None
    
    # Prepare series
    series = pd.Series(sales_data['daily_sales'].values)
    
    # Try both models
    arima_result = forecast_with_arima(series)
    es_result = forecast_with_exponential_smoothing(series)
    
    # Select best model based on RMSE
    best_result = None
    best_model = None
    
    if arima_result and es_result:
        best_result = arima_result if arima_result['rmse'] < es_result['rmse'] else es_result
        best_model = 'ARIMA' if arima_result['rmse'] < es_result['rmse'] else 'Exponential Smoothing'
    elif arima_result:
        best_result = arima_result
        best_model = 'ARIMA'
    elif es_result:
        best_result = es_result
        best_model = 'Exponential Smoothing'
    else:
        print(f"  ✗ Could not fit any model for {product_name}")
        return None
    
    # Create result dataframe
    forecast_df = best_result['forecast_df'].reset_index()
    forecast_df['product'] = product_name
    forecast_df['forecast_date'] = pd.date_range(
        start=sales_data['date'].max() + pd.Timedelta(days=1),
        periods=len(forecast_df),
        freq='D'
    )
    forecast_df['model_type'] = best_model
    forecast_df['rmse'] = best_result['rmse']
    
    # Ensure non-negative forecasts
    forecast_df['forecast'] = forecast_df['forecast'].clip(lower=0)
    forecast_df['lower_bound'] = forecast_df['lower_bound'].clip(lower=0)
    
    return forecast_df

if __name__ == "__main__":
    # Example usage
    sample_data = pd.read_csv("../data/raw/synthetic_sales_inventory.csv")
    product = sample_data['product'].iloc[0]
    product_data = sample_data[sample_data['product'] == product].copy()
    product_data['date'] = pd.to_datetime(product_data['date'])
    
    forecast = generate_combined_forecast(product_data, product)
    if forecast is not None:
        print(f"\nForecast for {product}:")
        print(forecast[['forecast_date', 'forecast', 'lower_bound', 'upper_bound', 'rmse']].head())
