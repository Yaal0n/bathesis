from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse

from src.aggregation_server.ModelManager import ModelManager
from src.communication_helper.CommunicationDataModels import StockData, \
    RegisterClientRequest, TickerData, EncryptedStockData, ModelWeightsUpdate
import logging
import src.logging_config
from src.environment_configuration.AggregationServerConfigurationParser import AggregationServerConfigurationParser
from src.exceptions.ClientRegistrationException import ClientRegistrationException

app = FastAPI()

config_parser = AggregationServerConfigurationParser()

src.logging_config.setup_logging()
logger = logging.getLogger('AggregationServer')

# Initialize ModelManager
input_size = 5  # amount of features per time step
hidden_size = 50  # determines dimension of hidden state and cell state, controls how much info LSTM can caputre
num_layers = 2  # number of stacked LSTM layers, stacking multiple layers can help learn more complex sequences/patterns
output_size = 2  # number of features of output (prediction) => 2 = closing_price + opening_price
model_manager = ModelManager(input_size, hidden_size, num_layers, output_size)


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
async def receive_model_update(update: ModelWeightsUpdate):
    client_id = update.client_id
    encrypted_weights = update.weights

    try:
        model_manager.receive_model_weights(client_id, encrypted_weights)
        if model_manager.perform_aggregation():
            logger.info("Global model updated successfully")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"status": "Model weights update received"}


@app.post("/clients", status_code=200)
async def register_client(client_request: RegisterClientRequest):
    try:
        client_id = client_request.client_id
        client_encryption_key = client_request.client_encryption_key
        model_manager.register_client(client_id, client_encryption_key)
        logger.info("Client with client_id %s and EClientType %s successfully registered!", client_id,
                    client_request.client_type)
        return {"clientID": client_id}
    except ClientRegistrationException as e:
        logger.error("Client registration failed: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/aggregated-model", status_code=200)
async def get_aggregated_model():
    return {"model_weights": model_manager.get_encrypted_global_model()}


@app.post("/clients/{client_id}/performance", response_model=TickerData)
async def receive_training_metadata(client_id: str):
    # Implement logic to receive and store training metadata if needed
    return {"ticker": "AAPL", "data": []}


@app.get("/clients/{client_id}/performance", response_model=TickerData)
async def receive_training_metadata(client_id: str):
    # Implement logic to receive and store training metadata if needed
    return {"ticker": "AAPL", "data": []}


@app.post("/training-metadata", response_model=TickerData)
async def receive_training_metadata(client_id: str):
    # Implement logic to receive and store training metadata if needed
    return {"ticker": "AAPL", "data": []}
