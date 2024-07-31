import os

import requests
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse

from dotenv import load_dotenv
from src.communication_helper.DataEncryptor import Encryptor
from .DistributionServerDataManager import DistributionServerDataManager
from src.communication_helper.CommunicationDataModels import StockData, \
    RegisterClientRequest, TickerData, EncryptedStockData, CentralizedMLData, ResponseModel
import logging
import src.logging_config

from src.environment_configuration.DistributionServerConfigurationParser import DistributionServerConfigurationParser
from src.exceptions import StockDataInsertionException, ClientRegistrationException

app = FastAPI()
data_first_time_ready = True

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../encryptionKey.env'))

config_parser = DistributionServerConfigurationParser()
scraper_encryption_key, client_encryption_key, aggregation_encryption_key = config_parser.get_encryption_key()

scraper_encryptor = Encryptor(scraper_encryption_key)

data_manager = DistributionServerDataManager()

aggregation_server_encryptor = Encryptor(aggregation_encryption_key)

src.logging_config.setup_logging()
logger = logging.getLogger('DataDistributionServer')


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exception: RequestValidationError):
    logger.error("Validation error for request: %s; exception message: %s", str(request), exception)
    raise HTTPException(status_code=400, detail=str(exception))


@app.get("/", response_class=HTMLResponse)
async def read_root():
    html_content = """
    <html>
        <head>
            <title>Welcome</title>
        </head>
        <body>
            <h1>Welcome to the Data Distribution Server</h1>
            <p>This is the homepage of the Data Distribution Server. Use the API endpoints to interact with the server.</p>
            <h2>Available Endpoints:</h2>
            <ul>
                <li><strong>GET /</strong>: Welcome page with information about available endpoints.</li>
                <li><strong>POST /tickerdata</strong>: Insert ticker data. Expects payload in the format of TickerData.</li>
                <li><strong>POST /clients</strong>: Register a new client. Expects payload in the format of RegisterClientRequest.</li>
                <li><strong>GET /training-data/status</strong>: Check if the training data is ready for all registered clients.</li>
                <li><strong>GET /training-data/{client_id}</strong>: Get stock data for a specific client. Requires client ID as a path parameter.</li>
            </ul>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/tickerdata", status_code=201)
async def insert_data(ticker_data: TickerData):
    try:
        for ticker, encrypted_stock_data in ticker_data.stock_data.items():
            decrypted_data_list = []

            # logger.debug("Received encrypted data for ticker %s: %s", ticker, encrypted_stock_data)

            for price_data in encrypted_stock_data:
                # logger.debug("Received encrypted price_data: %s", price_data)
                decrypted_date = scraper_encryptor.decrypt(price_data.encrypted_date)
                decrypted_closing_price = scraper_encryptor.decrypt(price_data.encrypted_closing_price)
                decrypted_opening_price = scraper_encryptor.decrypt(price_data.encrypted_opening_price)
                decrypted_highest_price = scraper_encryptor.decrypt(price_data.encrypted_highest_price)
                decrypted_lowest_price = scraper_encryptor.decrypt(price_data.encrypted_lowest_price)
                decrypted_volume = scraper_encryptor.decrypt(price_data.encrypted_volume)

                try:
                    decrypted_closing_price = float(decrypted_closing_price)
                    decrypted_opening_price = float(decrypted_opening_price)
                    decrypted_highest_price = float(decrypted_highest_price)
                    decrypted_lowest_price = float(decrypted_lowest_price)
                    decrypted_volume = float(decrypted_volume)
                except ValueError as e:
                    logger.error("Failed to convert decrypted string to float: %s", str(e))
                    raise HTTPException(status_code=400, detail="Invalid data format")

                decrypted_stock_data = StockData(
                    date=decrypted_date,
                    closing_price=decrypted_closing_price,
                    opening_price=decrypted_opening_price,
                    highest_price=decrypted_highest_price,
                    lowest_price=decrypted_lowest_price,
                    volume=decrypted_volume
                )

                decrypted_data_list.append(decrypted_stock_data)

            data_manager.insert_stock_data_for_ticker(ticker, decrypted_data_list)

            logger.info("Stock data inserted successfully for ticker %s", ticker)

        return {"message": "Ticker data inserted successfully."}
    except StockDataInsertionException as e:
        logger.error("Inserting stock data failed: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error("Unexpected error while inserting stock data: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clients", status_code=200)
async def register_client(client_request: RegisterClientRequest):
    try:
        client_id = data_manager.register_client(client_request.client_type, client_request.client_encryption_key)
        logger.info("Client with client_id %s and EClientType %s successfully registered!", client_id,
                    client_request.client_type)
        return {"clientID": client_id}
    except ClientRegistrationException as e:
        logger.error("Client registration failed: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/training-data/status")
async def check_ready():
    global data_first_time_ready

    tickers_needed = set(config_parser.get_tickers())
    tickers_received = set(data_manager.all_stocks)

    fl_clients_amount, centralized_ml_clients_amount = config_parser.get_client_configuration()

    if tickers_received == tickers_needed and data_first_time_ready and len(
            data_manager.clients) == fl_clients_amount + centralized_ml_clients_amount:
        data_manager.initialize_client_to_data_mapping()
        data_first_time_ready = False
        send_evaluation_data_to_aggregation_server()

    return {"status": tickers_received == tickers_needed and len(
        data_manager.clients) == fl_clients_amount + centralized_ml_clients_amount}


def send_evaluation_data_to_aggregation_server():
    hostname = config_parser.get_aggregation_server_host_name()
    port = config_parser.get_aggregation_server_port()

    url = f"{hostname}{port}/global-evaluation-data"

    evaluation_dataset = data_manager.global_evaluation_dataset
    encrypted_data = {}
    for ticker, stock_data_list in evaluation_dataset.items():
        logger.info("Iterating through Global evalatuion dataset for ticker %s", ticker)
        encrypted_stock_data = []

        for price_data in stock_data_list:
            encrypted_date = aggregation_server_encryptor.encrypt(price_data.date)
            encrypted_closing_price = aggregation_server_encryptor.encrypt(str(price_data.closing_price))
            encrypted_opening_price = aggregation_server_encryptor.encrypt(str(price_data.opening_price))
            encrypted_highest_price = aggregation_server_encryptor.encrypt(str(price_data.highest_price))
            encrypted_lowest_price = aggregation_server_encryptor.encrypt(str(price_data.lowest_price))
            encrypted_volume = aggregation_server_encryptor.encrypt(str(price_data.volume))

            encrypted_stock_data.append(
                EncryptedStockData(
                    encrypted_date=encrypted_date,
                    encrypted_closing_price=encrypted_closing_price,
                    encrypted_opening_price=encrypted_opening_price,
                    encrypted_highest_price=encrypted_highest_price,
                    encrypted_lowest_price=encrypted_lowest_price,
                    encrypted_volume=encrypted_volume
                )
            )
        # logger.debug("Encrypted stock data for ticker %s: %s", ticker, encrypted_stock_data)
        encrypted_data[ticker] = encrypted_stock_data

    encrypted_global_evaluation_data = TickerData(stock_data=encrypted_data)

    response = requests.post(url, json=encrypted_global_evaluation_data.dict())

    if response.status_code == 200:
        logger.info("Successfully sent evaluation data to aggregation server.")
        return True
    else:
        logger.error("Failed to send evaluation data to aggregation server. Status code: %s", response.status_code)
        return False

    response = requests.post(webhook_url, json=evaluation_data)
    if response.status_code == 200:
        return True
    else:
        logger.error("Failed to send evaluation data to aggregation server. Status code: %s", response.status_code)
        return False


# @app.get("/training-data/{client_id}", response_model=TickerData)
# async def get_stock_data(client_id: str):
#     try:
#         ticker_data_for_client = data_manager.get_ticker_data_for_client(client_id)
#     except ValueError as e:
#         raise HTTPException(status_code=404, detail=str(e))  #TODO eigene exception
#
#     encrypted_data = {}
#     client_encryptor = Encryptor(data_manager.client_encryption_keys[client_id])
#
#     for ticker, stock_data_list in ticker_data_for_client.items():
#         # logger.debug("Stockdata for ticker %s: %s", ticker, stock_data_list)
#         encrypted_stock_data = []
#
#         for price_data in stock_data_list:
#             encrypted_date = client_encryptor.encrypt(price_data.date)
#             encrypted_closing_price = client_encryptor.encrypt(str(price_data.closing_price))
#             encrypted_opening_price = client_encryptor.encrypt(str(price_data.opening_price))
#             encrypted_highest_price = client_encryptor.encrypt(str(price_data.highest_price))
#             encrypted_lowest_price = client_encryptor.encrypt(str(price_data.lowest_price))
#             encrypted_volume = client_encryptor.encrypt(str(price_data.volume))
#
#             encrypted_stock_data.append(
#                 EncryptedStockData(
#                     encrypted_date=encrypted_date,
#                     encrypted_closing_price=encrypted_closing_price,
#                     encrypted_opening_price=encrypted_opening_price,
#                     encrypted_highest_price=encrypted_highest_price,
#                     encrypted_lowest_price=encrypted_lowest_price,
#                     encrypted_volume=encrypted_volume
#                 )
#             )
#         # logger.debug("Encrypted stock data for ticker %s: %s", ticker, encrypted_stock_data)
#         encrypted_data[ticker] = encrypted_stock_data
#
#     ticker_data = TickerData(stock_data=encrypted_data)
#
#     return ticker_data

@app.get("/training-data/{client_id}", response_model=ResponseModel)
async def get_stock_data(client_id: str):
    try:
        ticker_data_for_client = data_manager.get_ticker_data_for_client(client_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))  # Custom exception

    client_encryptor = Encryptor(data_manager.client_encryption_keys[client_id])

    def encrypt_stock_data(stock_data_list):
        encrypted_stock_data = []
        for price_data in stock_data_list:
            encrypted_stock_data.append(
                EncryptedStockData(
                    encrypted_date=client_encryptor.encrypt(price_data.date),
                    encrypted_closing_price=client_encryptor.encrypt(str(price_data.closing_price)),
                    encrypted_opening_price=client_encryptor.encrypt(str(price_data.opening_price)),
                    encrypted_highest_price=client_encryptor.encrypt(str(price_data.highest_price)),
                    encrypted_lowest_price=client_encryptor.encrypt(str(price_data.lowest_price)),
                    encrypted_volume=client_encryptor.encrypt(str(price_data.volume))
                )
            )
        return encrypted_stock_data

    if isinstance(ticker_data_for_client, tuple):
        all_stocks, global_evaluation_dataset = ticker_data_for_client
        encrypted_all_stocks = {ticker: encrypt_stock_data(stock_data_list) for ticker, stock_data_list in
                                all_stocks.items()}
        encrypted_global_evaluation_dataset = {ticker: encrypt_stock_data(stock_data_list) for ticker, stock_data_list
                                               in global_evaluation_dataset.items()}

        centralized_ml_data = CentralizedMLData(
            all_stocks=encrypted_all_stocks,
            global_evaluation_dataset=encrypted_global_evaluation_dataset
        )

        return centralized_ml_data

    encrypted_data = {ticker: encrypt_stock_data(stock_data_list) for ticker, stock_data_list in
                      ticker_data_for_client.items()}

    ticker_data = TickerData(stock_data=encrypted_data)

    return ticker_data
