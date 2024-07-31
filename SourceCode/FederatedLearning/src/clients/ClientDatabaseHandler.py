import datetime
import logging
import os
import sqlite3
import src.logging_config

from src.communication_helper.CommunicationDataModels import StockData

src.logging_config.setup_logging()
logger = logging.getLogger('ClientDatabaseHandler')


class ClientDatabaseHandler:
    def __init__(self, received_data, client_id):
        self.received_data = received_data
        self.database_directory = 'client_databases'
        self.client_id = client_id
        self.database_path = os.path.join(self.database_directory, f'{self.client_id}.db')
        self.initialize_database()

    def initialize_database(self):
        logger.info("Database for Client [%s] saved to %s", self.client_id, self.database_path)

        if not os.path.exists(self.database_directory):
            os.makedirs(self.database_directory)

        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()

        create_table_query = """
               CREATE TABLE IF NOT EXISTS raw_stock_data (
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

        insert_received_data_query = """
               INSERT INTO raw_stock_data (ticker, price_date, opening_price, closing_price, highest_price, lowest_price, volume) 
               VALUES (?, ?, ?, ?, ?, ?, ?)
               """

        formatted_stock_data = []
        for ticker, stock_data_list in self.received_data.items():
            for stock_data in stock_data_list:
                formatted_stock_data.append((
                    ticker,
                    datetime.datetime.strptime(stock_data.date, '%Y-%m-%d').date(),
                    stock_data.opening_price,
                    stock_data.closing_price,
                    stock_data.highest_price,
                    stock_data.lowest_price,
                    stock_data.volume,
                ))

        cursor.executemany(insert_received_data_query, formatted_stock_data)

        conn.commit()
        conn.close()

    def fetch_raw_data_from_database(self):
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()

        fetch_raw_data_query = "SELECT ticker, price_date, opening_price, closing_price, highest_price, lowest_price, volume FROM raw_stock_data"
        cursor.execute(fetch_raw_data_query)
        rows = cursor.fetchall()

        conn.close()

        raw_data = {}
        for row in rows:
            ticker, price_date, opening_price, closing_price, highest_price, lowest_price, volume = row
            price_date = datetime.datetime.strptime(price_date, '%Y-%m-%d').date()
            if ticker not in raw_data:
                raw_data[ticker] = []
            raw_data[ticker].append(StockData(date=price_date.strftime('%Y-%m-%d'), opening_price=opening_price,
                                                   closing_price=closing_price, highest_price=highest_price,
                                                   lowest_price=lowest_price, volume=volume))

        return raw_data
