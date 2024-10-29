import base64
from datetime import datetime
from io import BytesIO
from typing import Dict, List

from src.clients.TrainingClient import TrainingClient
from src.clients.ml_helpers.LSTMPreProcessor import LSTMPreProcessor
from src.clients.ml_helpers.LinearRegPreProcessor import LinearRegPreProcessor
from src.clients.ml_helpers.PreProcessor import PreProcessor
from src.communication_helper.CommunicationDataModels import ModelPerformance
from src.communication_helper.EClientType import EClientType
from src.environment_configuration.ClientConfigurationParser import ClientConfigurationParser
from src.ml_models.LSTMModel import LSTMModel
from src.ml_models.LinearRegressionModel import LinearRegressionModel
from src.ml_models.MLModel import MLModel

import logging
import src.logging_config

client_config_parser = ClientConfigurationParser()

src.logging_config.setup_logging()
logger = logging.getLogger('CentralizedMLClient')


class CentralizedMLClient(TrainingClient):
    def __init__(self, model_type):
        super().__init__(EClientType.CENTRALIZED_ML)
        self.ticker_model: Dict[str, MLModel] = {}
        self.preprocessor: PreProcessor
        self.model_type = model_type


    def _initialize_local_database(self):
        pass

    def _preprocess_training_data(self):
        pass

    def _train_model(self):
        pass

    def _initialize_models(self, tickers: List[str]):
        input_size = client_config_parser.get_ml_input_size()
        hidden_size = client_config_parser.get_ml_hidden_size()
        num_layers = client_config_parser.get_ml_num_layers()
        output_size = client_config_parser.get_ml_output_size()
        learning_rate = client_config_parser.get_ml_learning_rate()
        epochs = client_config_parser.get_ml_epochs()

        for ticker in tickers:
            if self.model_type == "LSTM":
                self.ticker_model[ticker] = LSTMModel(input_size, hidden_size, num_layers, output_size, learning_rate, epochs)
                self.preprocessor = LSTMPreProcessor()
            else:
                self.ticker_model[ticker] = LinearRegressionModel(input_size, output_size, learning_rate, epochs)
                self.preprocessor = LinearRegPreProcessor()


    def process_received_data(self, training_data, testing_data, hostname, port):
        tickers = training_data.keys()

        self._initialize_models(tickers)

        preprocessed_training_data = self.preprocessor.preprocess_received_data(training_data)
        preprocessed_testing_data = self.preprocessor.preprocess_received_data(testing_data)

        logger.debug("Tickers received by centralized ml client: %s", tickers)

        for ticker in tickers:
            self.ticker_model[ticker].train_model(preprocessed_training_data)
            evaluation_metrics = self.ticker_model[ticker].evaluate_model(preprocessed_testing_data)

            # Send evaluation metrics for each ticker in the evaluation_metrics dictionary
            self._send_evaluation_metrics(hostname, port, ticker, [evaluation_metrics[ticker]])

            test_input_features, test_target_features = preprocessed_testing_data[ticker]
            dates = [datetime.strptime(stock.date, '%Y-%m-%d') for stock in
                     testing_data[ticker][-len(test_target_features):]]

            evaluation_plot = self.ticker_model[ticker].plot_evaluation(test_input_features, test_target_features,
                                                                        ticker, dates, self.preprocessor.input_scaler)

            # Send evaluation plot to server
            self._send_evaluation_plot_to_server(hostname, port, evaluation_plot, ticker)

        # for ticker in tickers:
        #     self.ticker_model[ticker].train_model(preprocessed_training_data)
        #     evaluation_metrics = self.ticker_model[ticker].evaluate_model(preprocessed_testing_data)
        #     for ticker, evaluation_metrics in evaluation_metrics.items():
        #         self._send_evaluation_metrics(hostname, port, ticker, [evaluation_metrics])
        #         test_input_features, test_target_features = preprocessed_testing_data[ticker]
        #         dates = [datetime.strptime(stock.date, '%Y-%m-%d') for stock in
        #                  testing_data[ticker][-len(test_target_features):]]
        #         evaluation_plot = self.ticker_model[ticker].plot_evaluation(test_input_features, test_target_features, ticker, dates,
        #                                                      self.preprocessor.input_scaler)
        #
        #         self._send_evaluation_plot_to_server(hostname, port, evaluation_plot, ticker)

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

def main():
    distribution_server_hostname = client_config_parser.get_distribution_server_host_name()
    distribution_server_port = client_config_parser.get_distribution_server_port()

    aggregation_server_hostname = client_config_parser.get_aggregation_server_host_name()
    aggregation_server_port = client_config_parser.get_aggregation_server_port()



    model_type = client_config_parser.get_ml_modeltype()

    centralized_ml_client = CentralizedMLClient(model_type)
    client_id = centralized_ml_client.register_at_server(distribution_server_hostname, distribution_server_port)
    centralized_ml_client.set_client_id(client_id)

    centralized_ml_client.wait_for_training_data_ready(distribution_server_hostname, distribution_server_port)

    centralized_ml_client.register_at_server(aggregation_server_hostname, aggregation_server_port)

    training_data, testing_data = centralized_ml_client.get_stock_data_from_server(distribution_server_hostname, distribution_server_port)

    centralized_ml_client.process_received_data(training_data, testing_data, aggregation_server_hostname, aggregation_server_port)


if __name__ == '__main__':
    main()