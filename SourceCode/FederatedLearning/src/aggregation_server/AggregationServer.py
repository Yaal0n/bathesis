import os
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse

from dotenv import load_dotenv
from src.communication_helper.DataEncryptor import Encryptor
from src.communication_helper.CommunicationDataModels import StockData, \
    RegisterClientRequest, TickerData, EncryptedStockData
import logging
import src.logging_config
from src.environment_configuration.AggregationServerConfigurationParser import AggregationServerConfigurationParser


from src.exceptions import StockDataInsertionException, ClientRegistrationException

app = FastAPI()

config_parser = AggregationServerConfigurationParser()


src.logging_config.setup_logging()
logger = logging.getLogger('AggregationServer')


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
            <h1>Welcome to the Aggregation Server</h1>
            <p>This is the homepage of the Aggregation Server. Use the API endpoints to interact with the server.</p>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/model-update", status_code=201)
async def insert_data():
    return 0



@app.post("/clients", status_code=200)
async def register_client(client_request: RegisterClientRequest):
    return 0


@app.get("/aggregated-model")
async def check_ready():
    return 0

@app.post("/training-metadata", response_model=TickerData)
async def get_stock_data(client_id: str):
    return 0