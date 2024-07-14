import os
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from typing import List
from dotenv import load_dotenv
from src.communication_helper.DataEncryptor import Encryptor
from .DistributionServerDataManager import DistributionServerDataManager
from src.communication_helper.CommunicationDataModels import StockData, \
    RegisterClientRequest, TickerData, EncryptedStockData
import logging
import src.logging_config
from src.communication_helper.EClientType import EClientType
from src.environment_configuration.DistributionServerConfigurationParser import DistributionServerConfigurationParser
from src.exceptions import StockDataInsertionException, ClientRegistrationException

app = FastAPI()


load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../encryptionKey.env'))

# # Initialize Encryptor with a generated key
# key = os.getenv('FERNET_KEY')
# if not key:
#     raise ValueError("FERNET_KEY environment variable is not set")
# encryptor = Encryptor(key)

config_parser = DistributionServerConfigurationParser()
scraper_encryption_key, client_encryption_key = config_parser.get_encryption_key()

scraper_encryptor = Encryptor(scraper_encryption_key)
# client_encryptor = Encryptor(client_encryption_key)
# Initialize DataManager
data_manager = DistributionServerDataManager()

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
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)


# @app.post("/{stock_ticker}/insertData", status_code=201)
# async def insert_data(stock_ticker: str, encrypted_total_stock_data: List[str]):
#     try:
#         decrypted_data_list = []
#
#         logger.debug("Received encrypted data: %s", str(encrypted_total_stock_data))
#
#         for price_data in encrypted_total_stock_data:
#             logger.debug("Received encrypted price_data: %s", price_data)
#             decrypted_data = scraper_encryptor.decrypt(price_data.encode())
#             logger.debug("Decrypted price_data: %s", str(decrypted_data))
#             decrypted_data_list.append(decrypted_data)
#
#         stock_data_list = [StockData.parse_raw(decrypted_data) for decrypted_data in decrypted_data_list]
#
#         data_manager.insert_stock_data_for_ticker(stock_ticker, stock_data_list)
#
#         logger.info("Stock data inserted successfully for ticker %s", stock_ticker)
#
#         return {"message": "Stock data inserted successfully."}
#     except StockDataInsertionException as e:
#         logger.error("Inserting stock data failed: %s", str(e))
#         raise HTTPException(status_code=500, detail=str(e))
#     except Exception as e:
#         logger.error("Unexpected error while inserting stock data: %s", str(e))
#         raise HTTPException(status_code=500, detail=str(e))

@app.post("/insertData", status_code=201)
async def insert_data(ticker_data: TickerData):
    try:
        for ticker, encrypted_stock_data in ticker_data.stock_data.items():
            decrypted_data_list = []

            logger.debug("Received encrypted data for ticker %s: %s", ticker, encrypted_stock_data)

            for price_data in encrypted_stock_data:
                logger.debug("Received encrypted price_data: %s", price_data)
                decrypted_date = scraper_encryptor.decrypt(price_data.encrypted_date)
                decrypted_closing_price = scraper_encryptor.decrypt(price_data.encrypted_closing_price)
                decrypted_opening_price = scraper_encryptor.decrypt(price_data.encrypted_opening_price)

                try:
                    decrypted_closing_price = float(decrypted_closing_price)
                    decrypted_opening_price = float(decrypted_opening_price)
                except ValueError as e:
                    logger.error("Failed to convert decrypted string to float: %s", str(e))
                    raise HTTPException(status_code=400, detail="Invalid data format")

                decrypted_stock_data = StockData(
                    date=decrypted_date,
                    closing_price=decrypted_closing_price,
                    opening_price=decrypted_opening_price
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


@app.post("/registerClient", status_code=200)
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
    tickers_needed = set(config_parser.get_tickers())
    tickers_received = set(data_manager.all_stocks)

    return {"status": tickers_received == tickers_needed}

@app.get("/{client_id}/getTrainingData", response_model=TickerData)
async def get_stock_data(client_id: str):
    try:
        ticker_data_for_client = data_manager.get_ticker_data_for_client(client_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))  #TODO eigene exception

    encrypted_data = {}
    client_encryptor = Encryptor(data_manager.client_encryption_keys[client_id])

    for ticker, stock_data_list in ticker_data_for_client.items():
        logger.debug("Stockdata for ticker %s: %s", ticker, stock_data_list)
        encrypted_stock_data = []

        for price_data in stock_data_list:
            encrypted_date = client_encryptor.encrypt(price_data.date)
            encrypted_closing_price = client_encryptor.encrypt(str(price_data.closing_price))
            encrypted_opening_price = client_encryptor.encrypt(str(price_data.opening_price))

            encrypted_stock_data.append(
                EncryptedStockData(
                    encrypted_date=encrypted_date,
                    encrypted_closing_price=encrypted_closing_price,
                    encrypted_opening_price=encrypted_opening_price
                )
            )
        logger.debug("Encrypted stock data for ticker %s: %s", ticker, encrypted_stock_data)
        encrypted_data[ticker] = encrypted_stock_data

    ticker_data = TickerData(stock_data=encrypted_data)

    return ticker_data
