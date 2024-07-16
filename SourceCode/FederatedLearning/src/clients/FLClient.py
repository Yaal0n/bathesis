import logging
import os
import sqlite3
from datetime import date

import src.logging_config
from src.clients.TrainingClient import TrainingClient
from src.communication_helper.EClientType import EClientType
from src.environment_configuration.ClientConfigurationParser import ClientConfigurationParser

src.logging_config.setup_logging()
logger = logging.getLogger('FLClient')


class FLClient(TrainingClient):
    def __init__(self):
        super().__init__(EClientType.FEDERATED_LEARNING)

    def _initialize_local_database(self):
        # Define the database directory and path
        database_dir = 'client_databases'
        database_path = os.path.join(database_dir, f'{self.client_id}.db')

        # Create the directory if it doesn't exist
        if not os.path.exists(database_dir):
            os.makedirs(database_dir)

        # Establish a connection to the SQLite database
        conn = sqlite3.connect(database_path)
        cursor = conn.cursor()

        # Define the SQL query to create a table for training data
        create_table_query = """
        CREATE TABLE IF NOT EXISTS training_data (
            ticker VARCHAR2(10),
            price_date DATE,
            opening_price FLOAT,
            closing_price FLOAT,
            PRIMARY KEY(ticker)
        );
        """

        # Execute the query to create the table
        cursor.execute(create_table_query)

        # Insert example data
        insert_example_data_query = """
        INSERT OR IGNORE INTO training_data (ticker, price_date, opening_price, closing_price) 
        VALUES (?, ?, ?, ?)
        """
        example_data = [
            ('AAPL', date(2023, 7, 15), 150.00, 155.00),
            ('GOOG', date(2023, 7, 15), 2750.00, 2800.00),
            ('MSFT', date(2023, 7, 15), 300.00, 310.00)
        ]

        cursor.executemany(insert_example_data_query, example_data)
        # Commit the changes and close the connection
        conn.commit()
        conn.close()

    def _preprocess_training_data(self):
        print("")

    def _train_model(self):
        print("")

    def _send_training_data(self):
        print("")

    def process_training_data(self, training_data):
        self._initialize_local_database()

        # self._preprocess_training_data()
        # self._train_model()
        # self._send_training_data()


def main():
    logger.debug("FL CLIENT START?")
    client_config_parser = ClientConfigurationParser()

    distribution_server_hostname = client_config_parser.get_distribution_server_host_name()
    distribution_server_port = client_config_parser.get_distribution_server_port()

    aggregation_server_hostname = ""
    aggregation_server_port = 0

    fl_client = FLClient()
    client_id = fl_client.register_at_server(distribution_server_hostname, distribution_server_port)
    fl_client.set_client_id(client_id)

    fl_client.wait_for_training_data_ready(distribution_server_hostname, distribution_server_port)
    training_data = fl_client.get_training_data_from_server(distribution_server_hostname, distribution_server_port)
    fl_client.process_training_data(training_data)

if __name__ == '__main__':
    main()