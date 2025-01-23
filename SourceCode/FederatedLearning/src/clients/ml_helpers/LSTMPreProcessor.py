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

    def preprocess_received_data(self, total_data: Dict[str, List[StockData]], fit_scaler) -> Dict[
        str, Tuple[np.ndarray, np.ndarray]]:
        normalized_training_set = self._normalize_data(total_data, fit_scaler)

        preprocessed_dataset = self._create_lstm_dataset(normalized_training_set)

        return preprocessed_dataset

    def _create_lstm_dataset(self, stock_data: Dict[str, List[StockData]]) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
        time_steps = 5
        lstm_dataset = {}

        for ticker, stock_list in stock_data.items():
            input_features = []
            target_features = []

            stock_data_array = []
            for stock_attributes in stock_list:
                stock_data_array.append(
                    [stock_attributes.closing_price, stock_attributes.opening_price, stock_attributes.highest_price,
                     stock_attributes.lowest_price, stock_attributes.volume])
            stock_data_array = np.array(stock_data_array)

            for i in range(time_steps, len(stock_data_array)):
                input_features.append(stock_data_array[i - time_steps:i, :])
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

            input_values = values[:, 2:]
            target_values = values[:, :2]

            if fit_scaler:
                self.input_scaler.fit(input_values)
                self.target_scaler.fit(target_values)

            input_values = self.input_scaler.transform(input_values)
            target_values = self.target_scaler.transform(target_values)

            normalized_values = np.hstack((target_values, input_values))

            normalized_stock_list = [
                StockData(
                    date=stock_list[i].date,
                    closing_price=normalized_values[i, 0],
                    opening_price=normalized_values[i, 1],
                    highest_price=normalized_values[i, 2],
                    lowest_price=normalized_values[i, 3],
                    volume=normalized_values[i, 4]
                )
                for i in range(len(stock_list))
            ]

            normalized_data[ticker] = normalized_stock_list

        return normalized_data
