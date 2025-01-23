import numpy as np
from fastapi import FastAPI, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from sklearn.preprocessing import MinMaxScaler

from src.aggregation_server.ModelManager import ModelManager
from src.communication_helper import DataEncryptor
from src.communication_helper.CommunicationDataModels import StockData, \
    RegisterClientRequest, TickerData, EncryptedStockData, ModelWeightsUpdate, ModelPerformance, PlotData, Scaler
import logging
import src.logging_config
from src.communication_helper.DataEncryptor import Encryptor
from src.environment_configuration.AggregationServerConfigurationParser import AggregationServerConfigurationParser
from src.exceptions.ClientEncryptionKeyNotFoundException import ClientEncryptionKeyNotFoundException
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
                             centralized_ml_clients_amount,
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
            <title>Welcome to the Aggregation Server</title>
        </head>
        <body>
            <h1>Welcome to the Aggregation Server</h1>
            <p>This is the homepage of the Aggregation Server, designed to manage Federated Learning (FL) and Centralized Machine Learning (CML) processes. Below is an overview of the available API endpoints:</p>
            <h2>Endpoints</h2>

            <h3>Client Management</h3>
            <ul>
                <li><strong>POST /clients</strong>: Register a new client. Expects a <code>RegisterClientRequest</code> payload.</li>
                <li><strong>GET /clients</strong>: Retrieve a list of all registered clients.</li>
            </ul>

            <h3>Global Model Management</h3>
            <ul>
                <li><strong>GET /global-model/weights/{client_id}</strong>: Fetch the current global model weights for the specified client. Returns encrypted weights and round information.</li>
                <li><strong>POST /global-model/updates</strong>: Submit model updates (weights) from FL clients. Expects a <code>ModelWeightsUpdate</code> payload.</li>
                <li><strong>GET /global-model/ready/{client_id}</strong>: Check if the global model is ready for a specific client.</li>
            </ul>

            <h3>Evaluation Data</h3>
            <ul>
                <li><strong>POST /evaluation/data</strong>: Submit evaluation data (e.g., stock data for testing). Expects a <code>TickerData</code> payload.</li>
            </ul>

            <h3>Centralized Machine Learning (CML)</h3>
            <ul>
                <li><strong>POST /cml/clients/{client_id}/metrics</strong>: Submit evaluation metrics for a specific CML client. Expects a <code>ModelPerformance</code> payload.</li>
                <li><strong>GET /cml/clients/{client_id}/metrics</strong>: Retrieve evaluation metrics for a specific CML client.</li>
                <li><strong>POST /cml/clients/{client_id}/plot</strong>: Submit an evaluation plot for a specific CML client. Expects a <code>PlotData</code> payload.</li>
                <li><strong>GET /cml/clients/{client_id}/plots/{ticker}</strong>: Retrieve an evaluation plot for a specific ticker and CML client.</li>
            </ul>

            <h3>Global Evaluation</h3>
            <ul>
                <li><strong>GET /global-model/metrics</strong>: Retrieve evaluation metrics for the global model.</li>
                <li><strong>GET /global-model/plots/{ticker}</strong>: Retrieve an evaluation plot for a specific ticker for the global model.</li>
                <li><strong>GET /global-model/convergence-plots/{ticker}</strong>: Retrieve a convergence plot for the global model for a specific ticker.</li>
            </ul>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/clients", status_code=200)
async def register_client(client_request: RegisterClientRequest):
    try:
        client_id = client_request.client_id
        model_manager.register_client(client_request)
        logger.info("Client with client_id %s and EClientType %s successfully registered!", client_id,
                    client_request.client_type)
        return {"clientID": client_id}
    except ClientRegistrationException as e:
        logger.error("Client registration failed: %s", str(e))
        raise ClientRegistrationException(f"Client registration failed: {str(e)}")


@app.get("/clients", status_code=200)
async def display_registered_clients():
    try:
        clients = [
            {"client_id": client_id, **client_data}
            for client_id, client_data in model_manager.registered_clients.items()
        ]
        return {"clients": clients}
    except Exception as e:
        logger.error("Error retrieving clients: %s", str(e))
        return {"error": "Failed to retrieve clients"}


@app.get("/global-model/weights/{client_id}", status_code=200)
async def get_global_model_weights(client_id: str):
    try:
        weights_data = model_manager.get_global_model_weights(client_id)
        weights = weights_data["weights"]
        round = weights_data["round"]

        client_encryption_key = model_manager.client_encryption_keys.get(client_id)

        if not client_encryption_key:
            logger.error(
                "Unable to encrypt global model weights update from client [%s], because no encryption key was found for it!",
                client_id)
            raise ClientEncryptionKeyNotFoundException(
                f"Unable to encrypt global model weights for client [{client_id}], because no encryption key was found for it!")

        encryptor = Encryptor(client_encryption_key)
        serialized_weights = encryptor.serialize_model_weights(weights)
        encrypted_weights = encryptor.encrypt_weights(serialized_weights)

        return {"initial_weights": encrypted_weights, "round": round}
    except ClientRegistrationException as e:
        logger.error(f"Error fetching initial weights for client [{client_id}]: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/evaluation/data", status_code=201)
async def receive_model_evaluation_data(model_evaluation_data: TickerData):
    data_encryptor = Encryptor(config_parser.get_encryption_key())
    decrypted_model_evaluation_data = data_encryptor.decrypt_TickerData_to_StockData(model_evaluation_data)
    model_manager.model_evaluation_dataset = decrypted_model_evaluation_data


@app.post("/global-model/updates", status_code=200)
async def receive_model_update(update: ModelWeightsUpdate):
    client_id = update.client_id
    encrypted_weights = update.weights
    samples_amount = update.sample_amount
    round = update.round  # Get the round information

    try:
        model_manager.receive_model_weights(client_id, encrypted_weights, samples_amount, round)
    except ClientEncryptionKeyNotFoundException as e:
        logger.error(f"Error receiving model_weights update from client [{client_id}]: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

    logger.info("Model weights update received successfully")

    return {"status": "Model weights update received"}


@app.get("/global-model/ready/{client_id}")
async def check_global_model_status(client_id: str):
    return {"status": model_manager.is_global_model_ready(client_id)}


@app.post("/cml/clients/{client_id}/metrics", status_code=201)
async def receive_evaluation_metrics(client_id: str, metrics: ModelPerformance):
    try:
        model_manager.save_client_evaluation_metrics(client_id, metrics.ticker, metrics.metrics)
        return {"status": "Metrics received"}
    except ValueError as e:
        logger.error(f"ValueError while receiving metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error while receiving metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.get("/cml/clients/{client_id}/metrics")
async def get_evaluation_metrics(client_id: str):
    try:
        metrics_table = model_manager.get_metrics_table(client_id)
        return metrics_table
    except ValueError as e:
        logger.error(f"ValueError while fetching metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error while fetching metrics for client {client_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.post("/cml/clients/{client_id}/plots", status_code=201)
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


@app.get("/cml/clients/{client_id}/plots/{ticker}")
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


@app.get("/global-model/plots/{ticker}")
async def get_global_model_evaluation_plot(ticker: str):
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


@app.get("/global-model/metrics")
async def get_global_evaluation_metrics():
    try:
        metrics_table = model_manager.get_global_metrics()
        return metrics_table
    except ValueError as e:
        logger.error(f"ValueError while fetching metrics for global model: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error while fetching metrics for global model: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@app.get("/global-model/convergence-plots/{ticker}")
async def get_convergence_plot(ticker: str):
    try:
        image_base64 = model_manager.plot_convergence(ticker)
        return Response(content=base64.b64decode(image_base64), media_type="image/png")
    except ValueError as e:  # TODO Custom exceptions
        logger.error(f"ValueError while plotting performance data for global model, ticker {ticker}: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(
            f"Unexpected error while plotting performance data for global model, ticker {ticker}: {str(e)}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred")
