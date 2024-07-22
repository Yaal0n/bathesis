import base64
import logging
from datetime import datetime
from io import BytesIO

import requests

import tensorflow as tf


import src.logging_config
from src.clients.ClientDatabaseHandler import ClientDatabaseHandler
from src.clients.TrainingClient import TrainingClient
from src.clients.ml_helpers.LSTMPreProcessor import LSTMPreProcessor
from src.communication_helper.CommunicationDataModels import ModelWeightsUpdate, ModelPerformance
from src.communication_helper.DataEncryptor import Encryptor

from src.communication_helper.EClientType import EClientType
from src.environment_configuration.ClientConfigurationParser import ClientConfigurationParser
from src.ml_models.LSTMModel import LSTMModel

src.logging_config.setup_logging()
logger = logging.getLogger('FLClient')


class FLClient(TrainingClient):
    def __init__(self, input_size, hidden_size, num_layers, output_size, learning_rate, epochs):
        super().__init__(EClientType.FEDERATED_LEARNING)
        self.preprocessor = LSTMPreProcessor()
        self.model = LSTMModel(input_size, hidden_size, num_layers, output_size)
        self.criterion = tf.keras.losses.MeanSquaredError()
        self.optimizer = tf.keras.optimizers.Adam(learning_rate=learning_rate)
        self.epochs = epochs

    def decrypt_model_weights(self, encrypted_weights):
        decrypted_state_dict = {}
        for key, value in encrypted_weights.items():
            decrypted_state_dict[key] = value.get().float_prec()
        return decrypted_state_dict

    def update_local_model(self, model_weights):
        self.model.load_state_dict(model_weights)

    def _send_model_weights_to_server(self, hostname, port, model_weights):
        server_url = f"{hostname}{port}/model-update"

        encryptor = Encryptor(self.encryption_key)

        serialized_model_weights = encryptor.serialize_model_weights(model_weights)
        encrypted_model_weights = encryptor.encrypt(serialized_model_weights.decode('latin1'))

        payload = ModelWeightsUpdate(client_id=self.client_id, weights=encrypted_model_weights).dict()

        self._send_to_server(server_url, payload)

    def _send_evaluation_metrics(self, hostname: str, port: str, ticker: str, metrics: list):
        server_url = f"{hostname}{port}/clients/{self.client_id}/evaluation/metrics"

        payload = ModelPerformance(ticker=ticker, metrics=metrics).dict()
        self._send_to_server(server_url, payload)

    def _send_evaluation_plot_to_server(self, hostname, port, plot, ticker):
        server_url = f"{hostname}{port}/clients/{self.client_id}/evaluation/plot"

        # Save plot to a BytesIO object
        buf = BytesIO()
        plot.savefig(buf, format='png')
        buf.seek(0)
        image_base64 = base64.b64encode(buf.read()).decode('utf-8')
        buf.close()

        # Send the image to the server
        payload = {"client_id": self.client_id, "ticker": ticker, "image": image_base64}
        self._send_to_server(server_url, payload)

    def _send_to_server(self, endpoint: str, payload: dict):
        response = requests.post(endpoint, json=payload)
        if response.status_code == 201:
            logger.info("Data sent successfully.")
        else:
            logger.error(f"Failed to send data. Status code: {response.status_code}")

    def process_training_data(self, training_data, hostname, port):
        client_database = ClientDatabaseHandler(training_data, self.client_id)

        training_data = client_database.fetch_training_data_from_database()

        lstm_training_set, lstm_testing_set = self.preprocessor.preprocess_training_data(training_data)

        model_weights = self.model.train_model(lstm_training_set, self.optimizer, self.criterion, self.epochs)

        self._send_model_weights_to_server(hostname, port, model_weights)

        evaluation_metrics = self.model.evaluate_model(lstm_testing_set)
        for ticker, evaluation_metrics in evaluation_metrics.items():
            self._send_evaluation_metrics(hostname, port, ticker, [evaluation_metrics])
            # Ensure that each ticker's test set is plotted
            X_test, y_test = lstm_testing_set[ticker]
            dates = [datetime.strptime(stock.date, '%Y-%m-%d') for stock in training_data[ticker][-len(y_test):]]
            evaluation_plot = self.model.plot_evaluation(X_test, y_test, ticker, dates, self.preprocessor.scaler)


            self._send_evaluation_plot_to_server(hostname, port, evaluation_plot, ticker)


def main():
    client_config_parser = ClientConfigurationParser()

    distribution_server_hostname = client_config_parser.get_distribution_server_host_name()
    distribution_server_port = client_config_parser.get_distribution_server_port()

    aggregation_server_hostname = client_config_parser.get_aggregation_server_host_name()
    aggregation_server_port = client_config_parser.get_aggregation_server_port()

    input_size = client_config_parser.get_lstm_input_size()
    hidden_size = client_config_parser.get_lstm_hidden_size()
    num_layers = client_config_parser.get_lstm_num_layers()
    output_size = client_config_parser.get_lstm_output_size()
    learning_rate = client_config_parser.get_lstm_learning_rate()
    epochs = client_config_parser.get_lstm_epochs()

    fl_client = FLClient(input_size, hidden_size, num_layers, output_size, learning_rate, epochs)
    client_id = fl_client.register_at_server(distribution_server_hostname, distribution_server_port)
    fl_client.set_client_id(client_id)

    fl_client.wait_for_training_data_ready(distribution_server_hostname, distribution_server_port)

    fl_client.register_at_server(aggregation_server_hostname, aggregation_server_port)

    training_data = fl_client.get_training_data_from_server(distribution_server_hostname, distribution_server_port)

    fl_client.process_training_data(training_data, aggregation_server_hostname, aggregation_server_port)


if __name__ == '__main__':
    main()
