from pydantic import BaseModel
from typing import Dict, List


class StockData(BaseModel):
    date: str
    closing_price: float
    opening_price: float


class RegisterClientResponse(BaseModel):
    clientID: str


class GetStockDataResponse(BaseModel):
    stock_data: Dict[str, dict]
