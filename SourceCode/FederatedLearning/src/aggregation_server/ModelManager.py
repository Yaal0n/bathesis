import base64
from datetime import datetime
from io import BytesIO
from typing import List, Dict, Any

import numpy as np
import matplotlib.pyplot as plt

from src.clients.ml_helpers.LSTMPreProcessor import LSTMPreProcessor
from src.clients.ml_helpers.LinearRegPreProcessor import LinearRegPreProcessor
from src.communication_helper.CommunicationDataModels import StockData
from src.communication_helper.DataEncryptor import Encryptor
from src.exceptions.ClientEncryptionKeyNotFoundException import ClientEncryptionKeyNotFoundException
from src.exceptions.ClientRegistrationException import ClientRegistrationException
from src.ml_models.LSTMModel import LSTMModel
import src.logging_config
import logging

from src.ml_models.LinearRegressionModel import LinearRegressionModel

src.logging_config.setup_logging()
logger = logging.getLogger('ModelManager')


class ModelManager:
    def __init__(self, input_size: int, hidden_size: int, num_layers: int, output_size: int, learning_rate, epochs,
                 fl_client_amount, centralized_ml_client_amount, model_type):
        self.client_encryption_keys: Dict[str, str] = {}
        self.client_model_weights = {}
        self.client_samples_count = {}

        self.performance_plots = {}
        self.client_evaluation_metrics = {}
        self.convergence_metrics = {}

        self.fl_client_amount = fl_client_amount
        self.centralized_ml_client_amount = centralized_ml_client_amount

        self.global_model_ready = False
        self.global_evaluation_dataset: Dict[str, List[StockData]] = {}
        self.global_model = None
        self.preprocessor = None
        self.clients_fetched_weights = set()

        self.aggregation_round_counter = 0

        if model_type == "LSTM":
            self.global_model = LSTMModel(input_size, hidden_size, num_layers, output_size, learning_rate, epochs)
            self.preprocessor = LSTMPreProcessor()
        else:
            self.global_model = LinearRegressionModel(input_size, output_size, learning_rate, epochs)
            self.preprocessor = LinearRegPreProcessor()

    def register_client(self, client_id: str, encryption_key: str):
        self.client_encryption_keys[client_id] = encryption_key

        if client_id not in self.client_encryption_keys:
            raise ClientRegistrationException(f"Failed to register client {client_id}")

    # def get_initial_global_model_weights(self, client_id):
    #     self.clients_fetched_weights.add(client_id)
    #     return self.global_model.get_weights()

    def get_initial_global_model_weights(self, client_id):
        self.clients_fetched_weights.add(client_id)
        return {
            "weights": self.global_model.get_weights(),
            "round": self.aggregation_round_counter
        }


    # def receive_model_weights(self, client_id: str, encrypted_weights: str, sample_count: int):
    #     try:
    #         encryption_key = self.client_encryption_keys[client_id]
    #
    #         if not encryption_key:
    #             raise ClientEncryptionKeyNotFoundException(
    #                 f"Unable to decrypt model weights update from client [{client_id}], because no encryption key was found for it!")
    #
    #         decryptor = Encryptor(self.client_encryption_keys[client_id])
    #         decrypted_weights = decryptor.decrypt_weights(encrypted_weights)
    #         deserialized_weights = decryptor.deserialize_model_weights(decrypted_weights)
    #
    #         self.client_model_weights[client_id] = deserialized_weights
    #         self.client_samples_count[client_id] = sample_count
    #     except Exception as e:
    #         logger.error(f"Error receiving model weights for client {client_id}: {e}")
    #         raise ValueError(f"Error receiving model weights for client {client_id}: {e}")
    #
    #     logger.info(f"Model weights for client {client_id} received and stored successfully.")
    #
    #     if self.ready_for_aggregation():
    #         self.perform_aggregation()

    # def receive_model_weights(self, client_id: str, encrypted_weights: str, sample_count: int):
    #     encryption_key = self.client_encryption_keys.get(client_id)
    #
    #     if not encryption_key:
    #         logger.error("Unable to decrypt model weights update from client [%s], because no encryption key was found for it!", client_id)
    #         raise ClientEncryptionKeyNotFoundException(
    #             f"Unable to decrypt model weights update from client [{client_id}], because no encryption key was found for it!"
    #         )
    #
    #     decryptor = Encryptor(encryption_key)
    #     decrypted_weights = decryptor.decrypt_weights(encrypted_weights)
    #     deserialized_weights = decryptor.deserialize_model_weights(decrypted_weights)
    #
    #     self.client_model_weights[client_id] = deserialized_weights
    #     self.client_samples_count[client_id] = sample_count
    #
    #     logger.info(f"Model weights for client {client_id} received and stored successfully.")
    #
    #     if self.ready_for_aggregation():
    #         self.perform_aggregation()

    def receive_model_weights(self, client_id: str, encrypted_weights: str, sample_count: int, round: int):
        if round != self.aggregation_round_counter:
            logger.warning(
                f"Client {client_id} sent weights for round {round} which is not the current round {self.aggregation_round_counter}")
            return

        encryption_key = self.client_encryption_keys.get(client_id)
        if not encryption_key:
            logger.error(
                "Unable to decrypt model weights update from client [%s], because no encryption key was found for it!",
                client_id)
            raise ClientEncryptionKeyNotFoundException(
                f"Unable to decrypt model weights update from client [{client_id}], because no encryption key was found for it!"
            )

        decryptor = Encryptor(encryption_key)
        decrypted_weights = decryptor.decrypt_weights(encrypted_weights)
        deserialized_weights = decryptor.deserialize_model_weights(decrypted_weights)

        self.client_model_weights[client_id] = deserialized_weights
        self.client_samples_count[client_id] = sample_count

        logger.info(f"Model weights for client {client_id} received and stored successfully.")

        if self.ready_for_aggregation():
            self.perform_aggregation()

    def ready_for_aggregation(self):
        return len(self.client_model_weights) == self.fl_client_amount - self.centralized_ml_client_amount

    def store_evaluation_plot(self, client_id: str, ticker: str, image_base64: str):
        if client_id not in self.performance_plots:
            self.performance_plots[client_id] = {}
        self.performance_plots[client_id][ticker] = image_base64

    def get_evaluation_plot(self, client_id, ticker):
        return self.performance_plots[client_id][ticker]

    def get_global_metrics(self):
        pre_processed_evaluation_data = self.preprocessor.preprocess_received_data(self.global_evaluation_dataset)
        return self.global_model.evaluate_model(pre_processed_evaluation_data)

    def get_global_evaluation_plot(self, ticker: str) -> str:
        pre_processed_evaluation_data = self.preprocessor.preprocess_received_data(self.global_evaluation_dataset)
        evaluation_input_features, evaluation_target_features = pre_processed_evaluation_data[ticker]
        dates = [datetime.strptime(stock.date, '%Y-%m-%d') for stock in
                 self.global_evaluation_dataset[ticker][-len(evaluation_target_features):]]

        logger.debug(f"Evaluation input features shape: {evaluation_input_features.shape}")
        logger.debug(f"Evaluation target features shape: {evaluation_target_features.shape}")
        logger.debug(f"Begin date evaluation: {dates[0]}, End date evaluation: {dates[len(dates) - 1]}")

        evaluation_plot = self.global_model.plot_evaluation(evaluation_input_features, evaluation_target_features,
                                                            ticker,
                                                            dates, self.preprocessor.input_scaler)

        buf = BytesIO()
        evaluation_plot.savefig(buf, format='png')
        buf.seek(0)
        image_base64 = base64.b64encode(buf.read()).decode('utf-8')
        buf.close()

        return image_base64

    def save_client_evaluation_metrics(self, client_id: str, ticker: str, metrics: Dict[str, float]):
        if client_id not in self.client_evaluation_metrics:
            self.client_evaluation_metrics[client_id] = {}
        self.client_evaluation_metrics[client_id][ticker] = metrics

    def get_metrics_table(self, client_id: str) -> Dict[str, Any]:
        if client_id not in self.client_evaluation_metrics:
            raise ValueError("No metrics found for the given client_id")

        return self.client_evaluation_metrics[client_id]

    # def perform_aggregation(self):
    #     total_samples = sum(self.client_samples_count.values())
    #     aggregated_weights = None
    #
    #     for client_id, client_weights in self.client_model_weights.items():
    #         client_sample_count = self.client_samples_count[client_id]
    #         weight_factor = client_sample_count / total_samples
    #
    #         if aggregated_weights is None:
    #             aggregated_weights = [np.zeros_like(w) for w in client_weights]
    #
    #         for i, weight in enumerate(client_weights):
    #             aggregated_weights[i] += weight * weight_factor
    #
    #     logger.info("Global model weights aggregated successfully.")
    #
    #     try:
    #         for i, weight in enumerate(aggregated_weights):
    #             logger.debug(f"Shape of aggregated weight {i}: {weight.shape}")
    #
    #         self.global_model.set_weights(aggregated_weights)
    #     except Exception as e:
    #         logger.error(f"SETTING GLOBAL MODEL WEIGHT ERROR: {str(e)}")
    #
    #     self.global_model_ready = True
    #     self.client_model_weights.clear()
    #     self.clients_fetched_weights.clear()
    #
    #     # Evaluate the global model and store metrics for convergence plot
    #     pre_processed_data = self.preprocessor.preprocess_received_data(self.global_evaluation_dataset)
    #     metrics = self.global_model.evaluate_model(pre_processed_data)
    #
    #     # Initialize convergence metrics for each ticker if not already initialized
    #     for ticker in metrics:
    #         if ticker not in self.convergence_metrics:
    #             self.convergence_metrics[ticker] = []
    #         self.convergence_metrics[ticker].append(metrics[ticker])
    #
    #     # Log the number of iterations collected
    #     for ticker in self.convergence_metrics:
    #         logger.info(f"Iteration {len(self.convergence_metrics[ticker])} collected for ticker {ticker}")

    def perform_aggregation(self):
        total_samples = sum(self.client_samples_count.values())
        aggregated_weights = None

        for client_id, client_weights in self.client_model_weights.items():
            client_sample_count = self.client_samples_count[client_id]
            weight_factor = client_sample_count / total_samples

            if aggregated_weights is None:
                aggregated_weights = [np.zeros_like(w) for w in client_weights]

            for i, weight in enumerate(client_weights):
                aggregated_weights[i] += weight * weight_factor

        logger.info("Global model weights aggregated successfully.")

        try:
            for i, weight in enumerate(aggregated_weights):
                logger.debug(f"Shape of aggregated weight {i}: {weight.shape}")

            self.global_model.set_weights(aggregated_weights)
        except Exception as e:
            logger.error(f"SETTING GLOBAL MODEL WEIGHT ERROR: {str(e)}")

        self.global_model_ready = True
        self.client_model_weights.clear()
        self.clients_fetched_weights.clear()

        # Evaluate the global model and store metrics for convergence plot
        pre_processed_data = self.preprocessor.preprocess_received_data(self.global_evaluation_dataset)
        metrics = self.global_model.evaluate_model(pre_processed_data)

        # Initialize convergence metrics for each ticker if not already initialized
        for ticker in metrics:
            if ticker not in self.convergence_metrics:
                self.convergence_metrics[ticker] = []
            self.convergence_metrics[ticker].append(metrics[ticker])

        # Log the number of iterations collected
        for ticker in self.convergence_metrics:
            logger.info(f"Iteration {len(self.convergence_metrics[ticker])} collected for ticker {ticker}")

        # Increment the round counter after successful aggregation
        self.aggregation_round_counter += 1

    def plot_convergence(self, ticker: str):
        """
        Plot the convergence of evaluation metrics over iterations for a specific ticker.
        """
        if ticker not in self.convergence_metrics:
            raise ValueError(f"No convergence metrics found for ticker {ticker}")

        # Log the total number of iterations
        total_iterations = len(self.convergence_metrics[ticker])
        logger.info(f"Total iterations for {ticker}: {total_iterations}")

        iterations = list(range(1, total_iterations + 1))
        metric_names = self.convergence_metrics[ticker][0].keys()

        plt.figure(figsize=(12, 6))

        for metric_name in metric_names:
            metric_values = [metrics[metric_name] for metrics in self.convergence_metrics[ticker]]
            plt.plot(iterations, metric_values, label=metric_name)

        plt.xlabel('Iteration')
        plt.ylabel('Metric Value')
        plt.title(f'Convergence Plot for {ticker}')
        plt.legend()
        plt.grid(True)

        buf = BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        image_base64 = base64.b64encode(buf.read()).decode('utf-8')
        buf.close()

        return image_base64

    # TESTS IF SINGLE FLCLIENT WEIGHTS ARE GOOD
    # def perform_aggregation(self):
    #     total_samples = sum(self.client_samples_count.values())
    #     aggregated_weights = None
    #
    #     for client_id, client_weights in self.client_model_weights.items():
    #         client_sample_count = self.client_samples_count[client_id]
    #         weight_factor = client_sample_count / total_samples
    #
    #         if aggregated_weights is None:
    #             aggregated_weights = [np.zeros_like(w) for w in client_weights]
    #
    #         for i, weight in enumerate(client_weights):
    #             aggregated_weights[i] += weight * weight_factor
    #
    #     # Comment out the aggregation logic
    #     # self.global_model_weights = aggregated_weights
    #     # logger.info("Global model weights aggregated successfully.")
    #
    #     try:
    #         # Set the global model weights to the weights of one client (e.g., the first client in the dictionary)
    #         first_client_id = next(iter(self.client_model_weights))
    #         first_client_weights = self.client_model_weights[first_client_id]
    #         self.global_model.set_weights(first_client_weights)
    #         logger.debug(f"Set global model weights to the weights of client {first_client_id}")
    #     except Exception as e:
    #         logger.error(f"SETTING GLOBAL MODEL WEIGHT ERROR: {str(e)}")
    #     self.global_model_ready = True

    def is_aggregated_model_ready(self, client_id: str) -> bool:
        return self.global_model_ready and client_id not in self.clients_fetched_weights

