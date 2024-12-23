import numpy as np
import tensorflow as tf
from matplotlib import pyplot as plt
import matplotlib.dates as mdates
from tensorflow.keras import layers
import logging


import src.logging_config
from src.ml_models.MLModel import MLModel

src.logging_config.setup_logging()
logger = logging.getLogger('LSTMModel')


class LSTMModel(tf.keras.Model, MLModel):
    def __init__(self, input_size, hidden_size, num_layers, output_size, learning_rate, epochs):
        super(LSTMModel, self).__init__()
        # self.lstm_layers = [layers.LSTM(hidden_size, return_sequences=True, stateful=False) for _ in
        #                     range(num_layers - 1)]
        self.lstm_layers = [
            layers.LSTM(hidden_size, return_sequences=True, stateful=False, input_shape=(None, 5)) for _ in
            range(num_layers - 1)]
        self.lstm_layers.append(layers.LSTM(hidden_size, stateful=False))
        self.dense = layers.Dense(output_size)
        self.criterion = tf.keras.losses.MeanSquaredError()
        self.optimizer = tf.keras.optimizers.Adam(learning_rate=learning_rate)
        self.epochs = epochs
        timesteps = 5
        # Ensure the model is built before setting weights
        dummy_input = np.random.rand(1, timesteps, 5)
        self(dummy_input)  # Build the model by calling it with dummy input

    def call(self, x):
        for lstm in self.lstm_layers:
            x = lstm(x)
        x = self.dense(x)
        return x


    def plot_evaluation(self, X_test, y_test, ticker, dates, scaler):
        try:
            logger.debug("Plotting global evaluation")
            predictions = self.predict(X_test)

            # Log the shape of predictions
            # logger.debug(f"Shape of predictions: {predictions.shape}")
            # logger.debug(f"Shape of X_test: {X_test.shape}")
            # logger.debug(f"Shape of y_test: {y_test.shape}")

            # Extracting only the closing and opening prices for inverse transformation
            closing_opening_test = np.zeros((y_test.shape[0], 5))
            closing_opening_pred = np.zeros((predictions.shape[0], 5))
            closing_opening_test[:, :2] = y_test
            closing_opening_pred[:, :2] = predictions

            # Inverse transform
            y_test_denorm = scaler.inverse_transform(closing_opening_test)[:, :2]
            predictions_denorm = scaler.inverse_transform(closing_opening_pred)[:, :2]

            # Log the shape and values after inverse transformation
            # logger.debug(f"Shape of y_test_denorm: {y_test_denorm.shape}")
            # logger.debug(f"Values of y_test_denorm: {y_test_denorm}")
            # logger.debug(f"Shape of predictions_denorm: {predictions_denorm.shape}")
            # logger.debug(f"Values of predictions_denorm: {predictions_denorm}")

            # Plotting
            plt.figure(figsize=(14, 7))
            plt.plot(dates, y_test_denorm[:, 0], color='blue', label='Actual Closing Price')
            plt.plot(dates, predictions_denorm[:, 0], color='red', linestyle='--', label='Predicted Closing Price')
            plt.plot(dates, y_test_denorm[:, 1], color='green', label='Actual Opening Price')
            plt.plot(dates, predictions_denorm[:, 1], color='orange', linestyle='--', label='Predicted Opening Price')
            plt.title(f'Stock Price Prediction for {ticker} using LSTM Model')
            plt.xlabel('Date')
            plt.ylabel('Price')
            plt.legend()

            # Format the x-axis to show only months and years
            plt.gca().xaxis.set_major_locator(mdates.MonthLocator())
            plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))

            plt.grid(True)
            plt.tight_layout()
            logger.debug("Plotting global evaluation END")
            return plt
        except Exception as e:
            logger.error(f"Error in plot_evaluation for ticker {ticker}: {str(e)}")
            raise
