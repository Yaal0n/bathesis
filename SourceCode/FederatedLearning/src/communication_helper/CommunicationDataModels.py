from pydantic import BaseModel, ConfigDict, SkipValidation
from typing import Dict, List, Optional, Union

from src.communication_helper import EClientType


class StockData(BaseModel):
    """
    Model representing stock data, ensures validation of incoming request containing StockData.

    Attributes:
        date (str): The date of the stock data.
        closing_price (float): The closing price of the stock on the given date.
        opening_price (float): The opening price of the stock on the given date.
    """
    date: str
    closing_price: float
    opening_price: float
    highest_price: float
    lowest_price: float
    volume: float


class EncryptedStockData(BaseModel):
    """
    Model representing encrypted stock data, ensures validation of incoming request containing encrypted StockData.

    Attributes:
        encrypted_date (str): The encrypted date of the stock data.
        encrypted_closing_price (str): The encrypted closing price of the stock on the given date.
        encrypted_opening_price (str): The encrypted opening price of the stock on the given date.
    """
    encrypted_date: str
    encrypted_closing_price: str
    encrypted_opening_price: str
    encrypted_highest_price: str
    encrypted_lowest_price: str
    encrypted_volume: str


class RegisterClientRequest(BaseModel):
    client_type: str
    client_encryption_key: str
    client_id: Optional[str] = None


class TickerData(BaseModel):
    stock_data: Dict[str, List[EncryptedStockData]]


class ModelWeightsUpdate(BaseModel):
    client_id: str
    weights: str
    sample_amount: int
    round: int


class ModelPerformance(BaseModel):
    ticker: str
    metrics: list


class PlotData(BaseModel):
    client_id: str
    ticker: str
    image: str


class CentralizedMLData(BaseModel):
    all_stocks: Dict[str, List[EncryptedStockData]]
    global_evaluation_dataset: Dict[str, List[EncryptedStockData]]


class Scaler(BaseModel):
    client_id: str
    input_scaler: str
    target_scaler: str


TrainingData = Union[TickerData, CentralizedMLData]
