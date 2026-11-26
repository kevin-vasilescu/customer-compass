"""customer-compass: RFM segments, lifetime value and churn signals from an orders export."""

from customer_compass.analysis import AnalysisResult, analyze
from customer_compass.config import Config
from customer_compass.io import DataError, load_orders

__version__ = "0.1.0"
__all__ = ["AnalysisResult", "Config", "DataError", "__version__", "analyze", "load_orders"]
