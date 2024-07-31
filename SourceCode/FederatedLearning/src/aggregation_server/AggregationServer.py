from fastapi import FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse

from src.aggregation_server.ModelManager import ModelManager
from src.communication_helper.CommunicationDataModels import StockData, \
    RegisterClientRequest, TickerData, EncryptedStockData, ModelWeightsUpdate, ModelPerformance, PlotData
import logging
import src.logging_config
from src.communication_helper.DataEncryptor import Encryptor
from src.environment_configuration.AggregationServerConfigurationParser import AggregationServerConfigurationParser
from src.exceptions.ClientRegistrationException import ClientRegistrationException

import base64

app = FastAPI()

config_parser = AggregationServerConfigurationParser()

src.logging_config.setup_logging()
logger = logging.getLogger('AggregationServer')

# Initialize ModelManager
input_size = config_parser.get_ml_input_size()
hidden_size = config_parser.get_ml_hidden_size()
num_layers = config_parser.get_ml_num_layers()
output_size = config_parser.get_ml_output_size()
learning_rate = config_parser.get_ml_learning_rate()
epochs = config_parser.get_ml_epochs()
fl_clients_amount, centralized_ml_clients_amount = config_parser.get_client_configuration()
model_type = config_parser.get_ml_modeltype()

model_manager = ModelManager(input_size, hidden_size, num_layers, output_size, learning_rate, epochs, fl_clients_amount,
                             model_type)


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
            <h2>Available Endpoints:</h2>
            <ul>
                <li><strong>GET /</strong>: Welcome page with information about available endpoints.</li>
                <li><strong>POST /clients</strong>: Register a new client. Expects payload in the format of RegisterClientRequest.</li>
                <li><strong>POST /model-update</strong>: Receive model update. Expects payload in the format of ModelWeightsUpdate.</li>
                <li><strong>GET /aggregated-model</strong>: Get the aggregated model weights.</li>
                <li><strong>POST /clients/{client_id}/evaluation/metrics</strong>: Receive evaluation metrics for a client. Expects payload in the format of ModelPerformance.</li>
                <li><strong>GET /clients/{client_id}/evaluation/metrics/{ticker}</strong>: Get evaluation metrics for a client and ticker.</li>
                <li><strong>POST /clients/{client_id}/evaluation/plot</strong>: Receive evaluation plot for a client. Expects payload in the format of PlotData.</li>
                <li><strong>GET /clients/{client_id}/evaluation/plot/{ticker}</strong>: Get evaluation plot for a client and ticker.</li>
            </ul>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)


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
        raise ClientRegistrationException(f"Client registration failed: {str(e)}")


@app.get("/global-model/initial-weights/{client_id}", status_code=200)
async def get_initial_weights(client_id: str):
    try:
        initial_weights = model_manager.get_initial_global_model_weights()
        client_encryption_key = model_manager.client_encryption_keys.get(client_id)
        if not client_encryption_key:
            raise HTTPException(status_code=400, detail=f"No encryption key found for client {client_id}")

        encryptor = Encryptor(client_encryption_key)
        serialized_weights = encryptor.serialize_model_weights(initial_weights)
        encrypted_weights = encryptor.encrypt_weights(serialized_weights)

        return {"initial_weights": encrypted_weights}
    except Exception as e:
        logger.error(f"Error fetching initial weights for client {client_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="An error occurred while fetching initial weights")


@app.post("/global-evaluation-data")
async def receive_global_evaluation_data(global_evaluation_data: TickerData):
    data_encryptor = Encryptor(config_parser.get_encryption_key())

    decrypted_global_evaluation_data = {}

    for ticker, stock_data_list in global_evaluation_data.stock_data.items():
        decrypted_stock_data = []

        for price_data in stock_data_list:
            decrypted_date = data_encryptor.decrypt(price_data.encrypted_date)
            decrypted_opening_price = data_encryptor.decrypt(price_data.encrypted_opening_price)
            decrypted_closing_price = data_encryptor.decrypt(price_data.encrypted_closing_price)
            decrypted_lowest_price = data_encryptor.decrypt(price_data.encrypted_lowest_price)
            decrypted_highest_price = data_encryptor.decrypt(price_data.encrypted_highest_price)
            decrypted_volume = data_encryptor.decrypt(price_data.encrypted_volume)

            decrypted_stock_data.append(
                StockData(
                    date=decrypted_date,
                    closing_price=float(decrypted_closing_price),
                    opening_price=float(decrypted_opening_price),
                    highest_price=float(decrypted_highest_price),
                    lowest_price=float(decrypted_lowest_price),
                    volume=float(decrypted_volume)
                )
            )
        decrypted_global_evaluation_data[ticker] = decrypted_stock_data
    model_manager.global_evaluation_dataset = decrypted_global_evaluation_data


@app.post("/model-update", status_code=200)
async def receive_model_update(update: ModelWeightsUpdate):
    client_id = update.client_id
    encrypted_weights = update.weights
    samples_amount = update.sample_amount

    try:
        model_manager.receive_model_weights(client_id, encrypted_weights, samples_amount)
        logger.info("Model weights update received successfully")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"status": "Model weights update received"}


@app.get("/aggregated-model/status", status_code=200)
async def check_aggregated_model_status():
    if model_manager.is_aggregated_model_ready():
        return {"status": "Aggregated model ready", "model_weights": model_manager.get_encrypted_global_model()}
    else:
        return {"status": "Aggregated model not ready"}


@app.post("/clients/{client_id}/evaluation/metrics")
async def receive_evaluation_metrics(client_id: str, metrics: ModelPerformance):
    try:
        model_manager.save_evaluation_metrics(client_id, metrics.ticker, metrics.metrics)
        return {"status": "Metrics received"}
    except ValueError as e:
        logger.error(f"ValueError while receiving metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error while receiving metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.get("/clients/{client_id}/evaluation/metrics/{ticker}")
async def get_evaluation_metrics(client_id: str, ticker: str):
    try:
        metrics_table = model_manager.get_metrics_table(client_id)
        return metrics_table
    except ValueError as e:
        logger.error(f"ValueError while fetching metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error while fetching metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.post("/clients/{client_id}/evaluation/plot")
async def receive_evaluation_plot(client_id: str, plot_data: PlotData):
    try:
        model_manager.store_evaluation_plot(client_id, plot_data.ticker, plot_data.image)
        logger.info("Plot received successfully")
        return {"status": "Plot received"}
    except ValueError as e:  # TODO Custom exceptions
        logger.error(f"ValueError while receiving plot for client {client_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error while receiving plot for client {client_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.get("/clients/{client_id}/evaluation/plot/{ticker}")
async def get_evaluation_plot(client_id: str, ticker: str):
    try:
        image_base64 = model_manager.get_evaluation_plot(client_id, ticker)
        return Response(content=base64.b64decode(image_base64), media_type="image/png")
    except ValueError as e:  # TODO Custom exceptions
        logger.error(f"ValueError while plotting performance data for client {client_id}, ticker {ticker}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(
            f"Unexpected error while plotting performance data for client {client_id}, ticker {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.get("/global-model/evaluation/plot/{ticker}")
async def get_evaluation_plot(ticker: str):
    try:
        image_base64 = model_manager.get_global_evaluation_plot(ticker)
        return Response(content=base64.b64decode(image_base64), media_type="image/png")
    except ValueError as e:  # TODO Custom exceptions
        logger.error(f"ValueError while plotting performance data for global model, ticker {ticker}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(
            f"Unexpected error while plotting performance data for global model, ticker {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")
