from typing import List, Dict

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


    def perform_aggregation(self):
        logger.debug("Performing aggregation")
    # def federated_averaging(self, model_state_dicts: List[Dict[str, torch.Tensor]]) -> Dict[str, torch.Tensor]:
    #     # Perform federated averaging on the list of model state dicts
    #     avg_state_dict = model_state_dicts[0]
    #     for key in avg_state_dict.keys():
    #         avg_state_dict[key] = torch.mean(torch.stack([m[key] for m in model_state_dicts]), dim=0)
    #     return avg_state_dict
