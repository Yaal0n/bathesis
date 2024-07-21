import logging

import requests

import tensorflow as tf
from matplotlib import pyplot as plt

import src.logging_config
from src.clients.ClientDatabaseHandler import ClientDatabaseHandler
from src.clients.TrainingClient import TrainingClient
from src.clients.ml_helpers.LSTMPreProcessor import LSTMPreProcessor
from src.communication_helper.CommunicationDataModels import ModelWeightsUpdate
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

    def _train_model(self, train_data):
        self.model.compile(optimizer=self.optimizer, loss=self.criterion)

        for ticker, (X_train, y_train) in train_data.items():
            train_dataset = tf.data.Dataset.from_tensor_slices((X_train, y_train)).batch(64)

            for epoch in range(self.epochs):
                for step, (x_batch_train, y_batch_train) in enumerate(train_dataset):
                    with tf.GradientTape() as tape:
                        logits = self.model(x_batch_train, training=True)
                        loss_value = self.criterion(y_batch_train, logits)

                    grads = tape.gradient(loss_value, self.model.trainable_weights)
                    self.optimizer.apply_gradients(zip(grads, self.model.trainable_weights))

                    if step % 100 == 0:
                        logger.info(f"Training loss (for one batch) at step {step}: {loss_value:.4f}")
                        logger.info(f"Seen so far: {(step + 1) * 16} samples")
        model_weights = self.model.get_weights()
        return model_weights

    def _evaluate_model(self, test_data):
        for ticker, (X_test, y_test) in test_data.items():
            test_dataset = tf.data.Dataset.from_tensor_slices((X_test, y_test)).batch(16)
            results = self.model.evaluate(test_dataset)
            logger.info(f"Test loss for {ticker}: {results}")
    #         self.plot_predictions(X_test, y_test, ticker)
    #
    # def predict(self, X):
    #     predictions = self.model.predict(X)
    #     return predictions
    #
    # def plot_predictions(self, X_test, y_test, ticker):
    #     predictions = self.predict(X_test)
    #
    #     # Plotting
    #     plt.figure(figsize=(14, 7))
    #     plt.plot(y_test[:, 0], color='blue', label='Actual Closing Price')
    #     plt.plot(predictions[:, 0], color='red', linestyle='--', label='Predicted Closing Price')
    #     plt.plot(y_test[:, 1], color='green', label='Actual Opening Price')
    #     plt.plot(predictions[:, 1], color='orange', linestyle='--', label='Predicted Opening Price')
    #     plt.title(f'Stock Price Prediction for {ticker}')
    #     plt.xlabel('Time')
    #     plt.ylabel('Price')
    #     plt.legend()
    #     plt.show()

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

        response = requests.post(server_url, json=payload)
        if response.status_code == 200:
            logger.info("Model weights sent successfully.")
        else:
            logger.error(f"Failed to send model weights. Status code: {response.status_code}")

    def process_training_data(self, training_data, hostname, port):
        client_database = ClientDatabaseHandler(training_data, self.client_id)
        training_data = client_database.fetch_training_data_from_database()
        lstm_training_set, lstm_testing_set = self.preprocessor.preprocess_training_data(training_data)
        model_weights = self._train_model(lstm_training_set)
        self._evaluate_model(lstm_testing_set)
        self._send_model_weights_to_server(hostname, port, model_weights)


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
    # initial_model = fl_client.fetch_global_model(aggregation_server_hostname, aggregation_server_port)
    # fl_client.update_local_model(initial_model)

    fl_client.process_training_data(training_data, aggregation_server_hostname, aggregation_server_port)

    # Example prediction usage
    # start_date = '2024-07-01'
    # end_date = '2024-07-05'
    # predictions = fl_client.predict(start_date, end_date)
    # for ticker, data in predictions.items():
    #     print(f"Predictions for {ticker}:")
    #     for date, prices in zip(data["dates"], data["predictions"]):
    #         print(f"Date: {date}, Opening Price: {prices[0]}, Closing Price: {prices[1]}")


if __name__ == '__main__':
    main()
