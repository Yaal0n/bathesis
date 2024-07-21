import logging

import src.logging_config
from src.environment_configuration.StartConfigurationParser import StartConfigurationParser
from src.exceptions.InvalidStartConifgurationException import InvalidStartConfigurationException

src.logging_config.setup_logging()
logger = logging.getLogger('ClientConfigurationParser')


class ClientConfigurationParser(StartConfigurationParser):
    def get_encryption_key(self) -> str:
        """
        Retrieves the client-specific encryption key from the start configuration.

        Returns:
            str: The encryption key.

        Raises:
            InvalidStartConfigurationException: If the encryption key is not found in the start configuration.
        """
        encryption_key = self.config_parser.get('DistributionServerDetails', 'client_distribution_key')

        if not encryption_key:
            logger.error("Encryption key for data distribution server not found in start configuration!")
            raise InvalidStartConfigurationException(
                "Encryption key for data distribution server not found in start configuration!")

        return encryption_key

    def get_client_configuration(self):
        fl_clients_amount = self.config_parser.get("ClientConfiguration", "FLClientsAmount")
        centralized_ml_clients_amount = self.config_parser.get("ClientConfiguration", "CentralizedMLClientsAmount")

        return int(fl_clients_amount), int(centralized_ml_clients_amount)

    def get_aggregation_server_host_name(self):
        return self.config_parser.get("AggregationServerDetails", "host")

    def get_aggregation_server_port(self):
        return self.config_parser.get("AggregationServerDetails", "port")

    def get_lstm_input_size(self):
        return int(self.config_parser.get("LSTM", "input_size"))

    def get_lstm_hidden_size(self):
        return int(self.config_parser.get("LSTM", "hidden_size"))

    def get_lstm_num_layers(self):
        return int(self.config_parser.get("LSTM", "num_layers"))

    def get_lstm_output_size(self):
        return int(self.config_parser.get("LSTM", "output_size"))

    def get_lstm_learning_rate(self):
        return float(self.config_parser.get("LSTM", "learning_rate"))

    def get_lstm_epochs(self):
        return int(self.config_parser.get("LSTM", "epochs"))
