from typing import Dict, List, Tuple

import pandas as pd

from src.clients.ml_helpers.PreProcessor import PreProcessor
from src.communication_helper.CommunicationDataModels import StockData
import numpy as np

import logging
import src.logging_config

src.logging_config.setup_logging()
logger = logging.getLogger('LSTMPreProcessor')

class LSTMPreProcessor(PreProcessor):
    def __init__(self):
        super().__init__()


    def preprocess_received_data(self, total_data: Dict[str, List[StockData]]) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
        normalized_training_set = self._normalize_data(total_data, True)

        training_set = self._create_lstm_dataset(normalized_training_set)

        # reshaped_training_data = self._reshape_input(training_set)

        return training_set


    def _create_lstm_dataset(self, stock_data: Dict[str, List[StockData]], time_steps: int = 5) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
        lstm_dataset = {}

        for ticker, stock_list in stock_data.items():
            input_features = []
            target_features = []

            # Convert stock_list to a NumPy array for easier slicing
            stock_data_array = np.array([[s.closing_price, s.opening_price, s.highest_price, s.lowest_price, s.volume] for s in stock_list])

            for i in range(time_steps, len(stock_data_array)):
                input_features.append(stock_data_array[i-time_steps:i, :])
                target_features.append(stock_data_array[i, :2])  # Assuming closing and opening prices are the targets

            input_features = np.array(input_features)
            target_features = np.array(target_features)

            lstm_dataset[ticker] = (input_features, target_features)

            logger.debug("Shape for ticker %s input_features: %s", ticker, input_features.shape)

        return lstm_dataset

    def _normalize_data(self, data_to_normalize: Dict[str, List[StockData]], fit_scaler: bool) -> Dict[
        str, List[StockData]]:
        normalized_data = {}

        for ticker, stock_list in data_to_normalize.items():
            df = pd.DataFrame([{
                'date': stock.date,
                'closing_price': stock.closing_price,
                'opening_price': stock.opening_price,
                'highest_price': stock.highest_price,
                'lowest_price': stock.lowest_price,
                'volume': stock.volume
            } for stock in stock_list])

            values = df.drop(columns=['date']).values

            if fit_scaler:
                values = self.input_scaler.fit_transform(values)
            else:
                values = self.input_scaler.transform(values)

            normalized_stock_list = []
            for i in range(len(stock_list)):
                normalized_stock = StockData(
                    date=stock_list[i].date,
                    closing_price=values[i, 0],
                    opening_price=values[i, 1],
                    highest_price=values[i, 2],
                    lowest_price=values[i, 3],
                    volume=values[i, 4]
                )
                normalized_stock_list.append(normalized_stock)

            normalized_data[ticker] = normalized_stock_list

        return normalized_data
