from yahoofinancials import YahooFinancials
import datetime as dt
import configparser
import os
from dotenv import load_dotenv
from src.DataHelper.StockData import StockData
import requests
from src.DataHelper.DataEncryptor import Encryptor


# Load environment variables from .env file
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../encryptionKey.env'))

# Initialize the config parser
config = configparser.ConfigParser()

# Read the .config file
config.read('startConfig.ini')

# Accessing General settings
tickers = config.get('Tickers', 'tickers').split(',')

# Create an empty list to store StockData objects
stock_data_list = []

# Define the date range for fetching historical data
end_date = (dt.date.today()).strftime('%Y-%m-%d')
beg_date = (dt.date.today() - dt.timedelta(10950)).strftime('%Y-%m-%d')
print(f"Date Range - Start: {beg_date}, End: {end_date}")

# Fetch the encryption key from environment variable
key = os.getenv('FERNET_KEY')
if not key:
    raise ValueError("FERNET_KEY environment variable is not set")

encryptor = Encryptor(key)

# Fetch historical price data for each stock and store in the list
for ticker in tickers:
    print(f"Fetching data for {ticker}")
    yahoo_financials = YahooFinancials(ticker)
    json_obj = yahoo_financials.get_historical_price_data(beg_date, end_date, "daily")

    # Extract the prices data
    prices = json_obj[ticker]['prices']
    print(f"Extracted prices data for {ticker}: {prices}")

    # Iterate through the prices and create StockData objects
    stock_data_list = []
    for price in prices:
        stock_data = StockData(
            date=price['formatted_date'],
            closing_price=price['close'],
            opening_price=price['open']
        )
        stock_data_list.append(stock_data)
        print(f"Created StockData object for {ticker} on {price['formatted_date']}: {stock_data}")

    encrypted_data_list = []

    for stock_data in stock_data_list:
        stock_data_json = stock_data.json()
        encrypted_stock_data = encryptor.encrypt(stock_data_json.encode())
        encrypted_data_list.append(encrypted_stock_data.decode())

    response = requests.post(
        f"http://127.0.0.1:8000/{ticker}/insertData",
        json=encrypted_data_list
    )

    if response.status_code == 201:
        print(f"Response from server: {response.json()}")
    else:
        print(f"Failed to insert data. Status code: {response.status_code}, Response: {response.text}")

