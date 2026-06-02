"""
Database operations for sales and inventory data
Supports both MySQL and SQLite (SQLite for local testing)
"""
import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Numeric
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os
from config import PROCESSED_DATA_DIR

Base = declarative_base()

class SalesInventory(Base):
    """ORM model for sales and inventory"""
    __tablename__ = 'sales_inventory'
    
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)
    product = Column(String(50), nullable=False)
    daily_sales = Column(Integer, nullable=False)
    incoming_stock = Column(Integer, nullable=False)
    current_stock = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)

class Forecasts(Base):
    """ORM model for forecast results"""
    __tablename__ = 'forecasts'
    
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)
    product = Column(String(50), nullable=False)
    forecast_date = Column(DateTime, nullable=False)
    forecasted_sales = Column(Numeric(10, 2), nullable=False)
    upper_bound = Column(Numeric(10, 2), nullable=False)
    lower_bound = Column(Numeric(10, 2), nullable=False)
    model_type = Column(String(20), nullable=False)  # ARIMA or ExponentialSmoothing
    rmse = Column(Numeric(10, 4), nullable=False)

class DailyAlerts(Base):
    """ORM model for stockout alerts"""
    __tablename__ = 'daily_alerts'
    
    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)
    product = Column(String(50), nullable=False)
    alert_type = Column(String(50), nullable=False)  # STOCKOUT_RISK, LOW_INVENTORY
    alert_message = Column(String(255), nullable=False)
    forecasted_stock = Column(Integer)
    current_stock = Column(Integer)
    recommended_reorder = Column(Integer)

def create_sqlite_connection(db_path=None):
    """Create SQLite connection (local testing)"""
    if db_path is None:
        db_path = PROCESSED_DATA_DIR / "forecast.db"
    
    connection_string = f"sqlite:///{db_path}"
    engine = create_engine(connection_string, echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    
    return engine, Session()

def create_mysql_connection(config):
    """
    Create MySQL connection
    
    Args:
        config: Dictionary with host, user, password, database, port
    """
    try:
        connection_string = f"mysql+pymysql://{config['user']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}"
        engine = create_engine(connection_string, echo=False)
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        
        print(f"✓ Connected to MySQL database: {config['database']}")
        return engine, Session()
    except Exception as e:
        print(f"✗ MySQL connection failed: {str(e)}")
        print("  Falling back to SQLite...")
        return create_sqlite_connection()

def insert_sales_data(df, session):
    """Insert sales and inventory data into database"""
    try:
        for _, row in df.iterrows():
            record = SalesInventory(
                date=pd.to_datetime(row['date']),
                product=row['product'],
                daily_sales=int(row['daily_sales']),
                incoming_stock=int(row['incoming_stock']),
                current_stock=int(row['current_stock']),
                price=float(row['price'])
            )
            session.add(record)
        
        session.commit()
        print(f"✓ Inserted {len(df)} sales records into database")
    except Exception as e:
        session.rollback()
        print(f"✗ Error inserting data: {str(e)}")

def insert_forecast(forecast_df, model_type, rmse, session):
    """Insert forecast results into database"""
    try:
        for _, row in forecast_df.iterrows():
            record = Forecasts(
                date=datetime.now(),
                product=row['product'],
                forecast_date=pd.to_datetime(row['forecast_date']),
                forecasted_sales=float(row['forecast']),
                upper_bound=float(row.get('upper_bound', 0)),
                lower_bound=float(row.get('lower_bound', 0)),
                model_type=model_type,
                rmse=float(rmse)
            )
            session.add(record)
        
        session.commit()
        print(f"✓ Inserted {len(forecast_df)} forecast records ({model_type})")
    except Exception as e:
        session.rollback()
        print(f"✗ Error inserting forecast: {str(e)}")

def insert_alert(alert_df, session):
    """Insert stockout alerts into database"""
    try:
        for _, row in alert_df.iterrows():
            record = DailyAlerts(
                date=datetime.now(),
                product=row['product'],
                alert_type=row['alert_type'],
                alert_message=row['alert_message'],
                forecasted_stock=int(row.get('forecasted_stock', 0)),
                current_stock=int(row.get('current_stock', 0)),
                recommended_reorder=int(row.get('recommended_reorder', 0))
            )
            session.add(record)
        
        session.commit()
        print(f"✓ Inserted {len(alert_df)} alert records")
    except Exception as e:
        session.rollback()
        print(f"✗ Error inserting alerts: {str(e)}")

def get_sales_by_product(session, product, days=90):
    """Retrieve historical sales for a product"""
    from sqlalchemy import func, desc
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.now() - timedelta(days=days)
    
    results = session.query(SalesInventory).filter(
        SalesInventory.product == product,
        SalesInventory.date >= cutoff_date
    ).order_by(SalesInventory.date).all()
    
    df = pd.DataFrame([
        {
            'date': r.date,
            'daily_sales': r.daily_sales,
            'current_stock': r.current_stock
        }
        for r in results
    ])
    
    return df

if __name__ == "__main__":
    engine, session = create_sqlite_connection()
    print("✓ Database initialized with tables: sales_inventory, forecasts, daily_alerts")
