from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

import logging
import src.logging_config

from src.communication_helper.CommunicationDataModels import StockData

src.logging_config.setup_logging()
logger = logging.getLogger('PreProcessor')


class PreProcessor(ABC):
    def __init__(self):
        self.input_scaler = MinMaxScaler(feature_range=(0, 1))

    @abstractmethod
    def preprocess_received_data(self, total_data):
        pass

    @abstractmethod
    def _normalize_data(self):
        pass

    def _split_training_data(self, total_data: Dict[str, List[StockData]]) -> Tuple[
        Dict[str, List[StockData]], Dict[str, List[StockData]]]:
        training_data = {}
        testing_data = {}

        for ticker, stock_list in total_data.items():
            sorted_stock_list = sorted(stock_list, key=lambda x: datetime.strptime(x.date, '%Y-%m-%d'))
            split_index = int(len(sorted_stock_list) * 0.65)
            training_data[ticker] = sorted_stock_list[:split_index]
            testing_data[ticker] = sorted_stock_list[split_index:]

        return training_data, testing_data

    def _log_features_array(self, ticker, input_features, target_features):
        logger.debug(f"Ticker: {ticker}")
        logger.debug(f"Shape of input_features: {input_features.shape}")
        logger.debug(f"Shape of target_features: {target_features.shape}")
        logger.debug("First 5 rows of input_features:")
        logger.debug(pd.DataFrame(input_features).head(5).to_string())
        logger.debug("First 5 rows of target_features:")
        logger.debug(pd.DataFrame(target_features, columns=['closing_price', 'opening_price']).head(5).to_string())
