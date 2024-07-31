import base64
import logging
from datetime import datetime, timedelta
from io import BytesIO

import requests

import src.logging_config
from src.clients.ClientDatabaseHandler import ClientDatabaseHandler
from src.clients.TrainingClient import TrainingClient
from src.clients.ml_helpers.LSTMPreProcessor import LSTMPreProcessor
from src.clients.ml_helpers.LinearRegPreProcessor import LinearRegPreProcessor
from src.communication_helper.CommunicationDataModels import ModelWeightsUpdate, ModelPerformance, StockData
from src.communication_helper.DataEncryptor import Encryptor

from src.communication_helper.EClientType import EClientType
from src.environment_configuration.ClientConfigurationParser import ClientConfigurationParser
from src.ml_models.LSTMModel import LSTMModel
from src.ml_models.LinearRegressionModel import LinearRegressionModel

src.logging_config.setup_logging()
logger = logging.getLogger('FLClient')


class FLClient(TrainingClient):
    def __init__(self, model, preprocessor):
        super().__init__(EClientType.FEDERATED_LEARNING)
        self.preprocessor = preprocessor
        self.model = model

    def fetch_and_set_initial_weights(self, hostname, port):
        server_url = f"{hostname}{port}/global-model/initial-weights/{self.client_id}"
        response = requests.get(server_url)
        if response.status_code != 200:
            raise ValueError(f"Error fetching initial weights: {response.json().get('detail')}")

        encrypted_weights = response.json()['initial_weights']
        decryptor = Encryptor(self.encryption_key)
        decrypted_weights = decryptor.decrypt_weights(encrypted_weights)
        initial_weights = decryptor.deserialize_model_weights(decrypted_weights)
        logger.debug("Setting initial weights: %s", initial_weights)

        self.model.set_weights(initial_weights)

    def update_local_model(self, model_weights):
        self.model.load_state_dict(model_weights)

    def _send_model_weights_to_server(self, hostname, port, model_weights, sample_count):
        server_url = f"{hostname}{port}/model-update"

        encryptor = Encryptor(self.encryption_key)

        serialized_model_weights = encryptor.serialize_model_weights(model_weights)
        encrypted_model_weights = encryptor.encrypt_weights(serialized_model_weights)

        payload = ModelWeightsUpdate(client_id=self.client_id, weights=encrypted_model_weights, sample_amount=sample_count).dict()
        self._send_to_server(server_url, payload)


    def process_received_data(self, received_data, hostname, port):
        client_database = ClientDatabaseHandler(received_data, self.client_id)

        total_data = client_database.fetch_raw_data_from_database()

        training_set = self.preprocessor.preprocess_received_data(total_data)

        self.fetch_and_set_initial_weights(hostname, port)

        model_weights = self.model.train_model(training_set)

        sample_count = len(training_set)

        self._send_model_weights_to_server(hostname, port, model_weights, sample_count)

        # evaluation_metrics = self.model.evaluate_model(testing_set)
        # for ticker, evaluation_metrics in evaluation_metrics.items():
        #     self._send_evaluation_metrics(hostname, port, ticker, [evaluation_metrics])
        #     # Ensure that each ticker's test set is plotted
        #     test_input_features, test_target_features = testing_set[ticker]
        #     dates = [datetime.strptime(stock.date, '%Y-%m-%d') for stock in total_data[ticker][-len(test_target_features):]]
        #     evaluation_plot = self.model.plot_evaluation(test_input_features, test_target_features, ticker, dates, self.preprocessor.input_scaler)
        #
        #     self._send_evaluation_plot_to_server(hostname, port, evaluation_plot, ticker)


def main():
    client_config_parser = ClientConfigurationParser()

    distribution_server_hostname = client_config_parser.get_distribution_server_host_name()
    distribution_server_port = client_config_parser.get_distribution_server_port()

    aggregation_server_hostname = client_config_parser.get_aggregation_server_host_name()
    aggregation_server_port = client_config_parser.get_aggregation_server_port()

    input_size = client_config_parser.get_ml_input_size()
    hidden_size = client_config_parser.get_ml_hidden_size()
    num_layers = client_config_parser.get_ml_num_layers()
    output_size = client_config_parser.get_ml_output_size()
    learning_rate = client_config_parser.get_ml_learning_rate()
    epochs = client_config_parser.get_ml_epochs()

    model_type = client_config_parser.get_ml_modeltype()
    model = None
    preprocessor = None

    if model_type == "LSTM":
        model = LSTMModel(input_size, hidden_size, num_layers, output_size, learning_rate, epochs)
        preprocessor = LSTMPreProcessor()
    else:
        model = LinearRegressionModel(input_size, output_size, learning_rate, epochs)
        preprocessor = LinearRegPreProcessor()


    fl_client = FLClient(model, preprocessor)
    client_id = fl_client.register_at_server(distribution_server_hostname, distribution_server_port)
    fl_client.set_client_id(client_id)

    fl_client.wait_for_training_data_ready(distribution_server_hostname, distribution_server_port)

    fl_client.register_at_server(aggregation_server_hostname, aggregation_server_port)

    received_data = fl_client.get_stock_data_from_server(distribution_server_hostname, distribution_server_port)

    fl_client.process_received_data(received_data, aggregation_server_hostname, aggregation_server_port)


if __name__ == '__main__':
    main()
