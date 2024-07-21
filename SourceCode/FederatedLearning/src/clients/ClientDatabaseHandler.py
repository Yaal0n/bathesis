import datetime
import logging
import os
import sqlite3
import src.logging_config

from src.communication_helper.CommunicationDataModels import StockData

src.logging_config.setup_logging()
logger = logging.getLogger('ClientDatabaseHandler')


class ClientDatabaseHandler:
    def __init__(self, training_data, client_id):
        self.training_data = training_data
        self.database_directory = 'client_databases'
        self.client_id = client_id
        self.database_path = os.path.join(self.database_directory, f'{self.client_id}.db')
        self.initialize_database()

    def initialize_database(self):
        logger.debug("Database for Client [%s] saved to %s", self.client_id, self.database_path)

        if not os.path.exists(self.database_directory):
            os.makedirs(self.database_directory)

        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()

        create_table_query = """
               CREATE TABLE IF NOT EXISTS training_data (
                   ticker VARCHAR2(10),
                   price_date DATE,
                   opening_price FLOAT,
                   closing_price FLOAT,
                   highest_price FLOAT,
                   lowest_price FLOAT,
                   volume FLOAT,
                   PRIMARY KEY(ticker, price_date)
               );
               """

        cursor.execute(create_table_query)

        insert_training_data_query = """
               INSERT INTO training_data (ticker, price_date, opening_price, closing_price, highest_price, lowest_price, volume) 
               VALUES (?, ?, ?, ?, ?, ?, ?)
               """

        formatted_training_data = []
        for ticker, stock_data_list in self.training_data.items():
            for stock_data in stock_data_list:
                formatted_training_data.append((
                    ticker,
                    datetime.datetime.strptime(stock_data.date, '%Y-%m-%d').date(),
                    stock_data.opening_price,
                    stock_data.closing_price,
                    stock_data.highest_price,
                    stock_data.lowest_price,
                    stock_data.volume,
                ))

        cursor.executemany(insert_training_data_query, formatted_training_data)

        conn.commit()
        conn.close()

    def fetch_training_data_from_database(self):
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()

        fetch_training_data_query = "SELECT ticker, price_date, opening_price, closing_price, highest_price, lowest_price, volume FROM training_data"
        cursor.execute(fetch_training_data_query)
        rows = cursor.fetchall()

        conn.close()

        training_data = {}
        for row in rows:
            ticker, price_date, opening_price, closing_price, highest_price, lowest_price, volume = row
            price_date = datetime.datetime.strptime(price_date, '%Y-%m-%d').date()  # Convert string to date
            if ticker not in training_data:
                training_data[ticker] = []
            training_data[ticker].append(StockData(date=price_date.strftime('%Y-%m-%d'), opening_price=opening_price,
                                                   closing_price=closing_price, highest_price=highest_price,
                                                   lowest_price=lowest_price, volume=volume))

        return training_data
