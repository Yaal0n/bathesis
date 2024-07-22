import base64
from io import BytesIO
from typing import List, Dict, Any

from matplotlib import pyplot as plt

from src.exceptions.ClientRegistrationException import ClientRegistrationException
from src.ml_models.LSTMModel import LSTMModel
import src.logging_config
import logging

src.logging_config.setup_logging()
logger = logging.getLogger('ModelManager')


class ModelManager:
    def __init__(self, input_size: int, hidden_size: int, num_layers: int, output_size: int):
        self.global_model = LSTMModel(input_size, hidden_size, num_layers, output_size)
        self.clients = {}
        self.client_encryption_keys: Dict[str, str] = {}
        self.client_model_weights = {}
        self.client_performances = {}
        self.performance_plots = {}
        self.evaluation_metrics = {}

    def register_client(self, client_id: str, encryption_key: str):
        self.clients[client_id] = []
        self.client_encryption_keys[client_id] = encryption_key

        if client_id not in self.clients:
            raise ClientRegistrationException(f"Failed to register client {client_id}")

    def get_encrypted_global_model(self):
        state_dict = self.global_model.state_dict()
        encrypted_state_dict = {}
        for key, value in state_dict.items():
            encrypted_value = value.fix_prec().share(crypto_provider=self.crypto_provider)
            encrypted_state_dict[key] = encrypted_value
        return encrypted_state_dict

    def receive_model_weights(self, client_id: str, model_weights: str):
        """
        Receives and stores the encrypted model weights for a given client_id.
        Checks if all clients have sent their weights, then calls average_model_weights.

        Args:
            client_id (str): The ID of the client.
            model_weights (str): The encrypted and serialized model weights as a string.
        """
        # Store the encrypted model weights
        self.client_model_weights[client_id] = model_weights
        logger.info(f"Encrypted model weights for client {client_id} received and stored successfully.")

        # Check if all clients have sent their model weights
        if self.clients.keys() == self.client_model_weights.keys():
            logger.info("All clients have sent their model weights. Starting model averaging.")
            self.perform_aggregation()

    def store_evaluation_plot(self, client_id: str, ticker: str, image_base64: str):
        if client_id not in self.performance_plots:
            self.performance_plots[client_id] = {}
        self.performance_plots[client_id][ticker] = image_base64

    def get_evaluation_plot(self, client_id: str, ticker: str) -> str:
        if client_id in self.performance_plots and ticker in self.performance_plots[client_id]:
            return self.performance_plots[client_id][ticker]
        else:
            raise ValueError("Performance plot not found for the given client_id and ticker")


    def save_evaluation_metrics(self, client_id: str, ticker: str, metrics: Dict[str, float]):
        if client_id not in self.evaluation_metrics:
            self.evaluation_metrics[client_id] = {}
        self.evaluation_metrics[client_id][ticker] = metrics

    def get_metrics_table(self, client_id: str) -> Dict[str, Any]:
        if client_id not in self.evaluation_metrics:
            raise ValueError("No metrics found for the given client_id")

        return self.evaluation_metrics[client_id]

    def perform_aggregation(self):
        logger.debug("Performing aggregation")
    # def federated_averaging(self, model_state_dicts: List[Dict[str, torch.Tensor]]) -> Dict[str, torch.Tensor]:
    #     # Perform federated averaging on the list of model state dicts
    #     avg_state_dict = model_state_dicts[0]
    #     for key in avg_state_dict.keys():
    #         avg_state_dict[key] = torch.mean(torch.stack([m[key] for m in model_state_dicts]), dim=0)
    #     return avg_state_dict
