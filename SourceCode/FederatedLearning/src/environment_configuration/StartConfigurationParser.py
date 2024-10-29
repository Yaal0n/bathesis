import configparser
import os
import logging
from abc import ABC, abstractmethod
from typing import List

import src
from src.exceptions.InvalidStartConifgurationException import InvalidStartConfigurationException

src.logging_config.setup_logging()
logger = logging.getLogger('StartConfigurationParser')


class StartConfigurationParser(ABC):
    """
    A class to parse the start configuration file and provide access to its parameters.

    Attributes:
        config_parser (ConfigParser): Configuration parser for reading the start configuration file.
        configuration_name (str): The name of the start configuration file.
    """

    def __init__(self, configuration_name: str = 'startConfig.ini'):
        """
        Initializes the StartConfigurationParser with the start configuration file.

        Args:
            configuration_name (str): The name of the start configuration file. Default is 'startConfig.ini'.
        """
        self.config_parser = configparser.ConfigParser()
        self.configuration_name = configuration_name
        self._load_configuration()

    def _load_configuration(self):
        """
        Loads the start configuration file.

        Raises:
            FileNotFoundError: If the start configuration file does not exist.
        """
        # Calculate the config path relative to the current file location
        config_path = os.path.join(os.path.dirname(__file__), '..', 'environment_configuration',
                                   self.configuration_name)

        if not os.path.exists(config_path):
            logger.error("Start configuration file not found!")
            raise FileNotFoundError(
                f"The configuration file {self.configuration_name} does not exist at {config_path}.")

        self.config_parser.read(config_path)

    def get_distribution_server_host_name(self) -> str:
        distribution_server_host_name = self.config_parser.get('DistributionServerDetails', 'host')

        if not distribution_server_host_name:
            logger.error("Server connection details not found in start configuration!")
            raise InvalidStartConfigurationException("Server connection details not found in start configuration!")

        return distribution_server_host_name

    def get_distribution_server_port(self) -> str:
        distribution_server_port = self.config_parser.get('DistributionServerDetails', 'port')

        if not distribution_server_port:
            logger.error("Server connection details not found in start configuration!")
            raise InvalidStartConfigurationException("Server connection details not found in start configuration!")

        return distribution_server_port

    def get_aggregation_server_host_name(self):
        return self.config_parser.get("AggregationServerDetails", "host")

    def get_aggregation_server_port(self):
        return self.config_parser.get("AggregationServerDetails", "port")

    def get_tickers(self) -> List[str]:
        """
        Retrieves the list of stock tickers to scrape from the start configuration.

        Returns:
            List[str]: A list of stock tickers.

        Raises:
            InvalidStartConfigurationException: If no tickers are found in the start configuration.
        """
        tickers = self.config_parser.get('Tickers', 'tickers').split(', ')

        if not any(ticker.strip() for ticker in tickers):
            logger.error("Tickers not found in start configuration!")
            raise InvalidStartConfigurationException("Tickers not found in start configuration!")

        return tickers

    def get_client_configuration(self):
        fl_clients_amount = self.config_parser.get("ClientConfiguration", "FLClientsAmount")
        centralized_ml_clients_amount = self.config_parser.get("ClientConfiguration", "CentralizedMLClientsAmount")

        return int(fl_clients_amount), int(centralized_ml_clients_amount)

    def get_ml_modeltype(self):
        return self.config_parser.get("ClientConfiguration", "ModelType")

    def get_ml_input_size(self):
        return int(self.config_parser.get("Hyperparameters", "input_size"))

    def get_ml_hidden_size(self):
        return int(self.config_parser.get("Hyperparameters", "hidden_size"))

    def get_ml_num_layers(self):
        return int(self.config_parser.get("Hyperparameters", "num_layers"))

    def get_ml_output_size(self):
        return int(self.config_parser.get("Hyperparameters", "output_size"))

    def get_ml_learning_rate(self):
        return float(self.config_parser.get("Hyperparameters", "learning_rate"))

    def get_ml_epochs(self):
        return int(self.config_parser.get("Hyperparameters", "epochs"))

    @abstractmethod
    def get_encryption_key(self):
        pass

    def get_fedavg_iterations(self):
        return int(self.config_parser.get("Hyperparameters", "fedavg_iterations"))
