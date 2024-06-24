import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from typing import List
from dotenv import load_dotenv

# Import classes from DataEncryptor and ServerDataManager using absolute imports
from src.DataHelper.DataEncryptor import Encryptor
from ServerDataManager import DataManager
from src.DataHelper.StockData import RegisterClientResponse, GetStockDataResponse, StockData

app = FastAPI()

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../encryptionKey.env'))

# Initialize Encryptor with a generated key
key = os.getenv('FERNET_KEY')
if not key:
    raise ValueError("FERNET_KEY environment variable is not set")
encryptor = Encryptor(key)

# Initialize DataManager
data_manager = DataManager()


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


@app.post("/{stock_ticker}/insertData", status_code=201)
async def insert_data(stock_ticker: str, encrypted_data_list: List[str]):
    try:
        decrypted_data_list = []
        print("WHOLE ENCRYPTED DATA: ", encrypted_data_list)
        for encrypted_data in encrypted_data_list:
            print("\n ENCRYPTED DATA: ", encrypted_data)
            decrypted_data = encryptor.decrypt(encrypted_data.encode())
            print("\n DECRYPTED DATA: ", decrypted_data)
            decrypted_data_list.append(decrypted_data)

        stock_data_list = [StockData.parse_raw(decrypted_data) for decrypted_data in decrypted_data_list]

        data_manager.insert_stock_data_for_ticker(stock_ticker, stock_data_list)

        return {"message": "Stock data inserted successfully."}
    except Exception as e:
        print(f"Error processing request: {e}")  # Use logging in real applications
        raise HTTPException(status_code=500, detail="Internal Server Error")

##UNFINISHED
@app.post("/registerClient", response_model=RegisterClientResponse)
async def register_client():
    client_id = data_manager.register_client()
    return {"clientID": client_id}


@app.get("/{client_id}/getStockData", response_model=GetStockDataResponse)
async def get_stock_data(client_id: str):
    try:
        encrypted_data = data_manager.get_stock_data_for_client(client_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    decrypted_data = {ticker: encryptor.decrypt(data) for ticker, data in encrypted_data.items()}
    return {"stock_data": decrypted_data}


@app.post("/{client_id}/addTicker/{ticker}")
async def add_ticker_to_client(client_id: str, ticker: str):
    try:
        data_manager.add_ticker_to_client(client_id, ticker)
        return {"message": f"Ticker {ticker} added to client {client_id}."}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
