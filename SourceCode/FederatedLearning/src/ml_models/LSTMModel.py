import numpy as np
import tensorflow as tf
from matplotlib import pyplot as plt
import matplotlib.dates as mdates
from tensorflow.keras import layers
import logging

from tensorflow.python.keras.callbacks import EarlyStopping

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

    # def train_model(self, train_data):
    #     self.compile(optimizer=self.optimizer, loss=self.criterion)
    #
    #     early_stopping = tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
    #
    #     for ticker, (X_train, y_train) in train_data.items():
    #         # Split the data into training and validation sets
    #         validation_split = 0.2
    #         val_size = int(len(X_train) * validation_split)
    #         train_size = len(X_train) - val_size
    #
    #         # Ensure datasets are repeated indefinitely
    #         train_dataset = tf.data.Dataset.from_tensor_slices((X_train[val_size:], y_train[val_size:])).batch(
    #             32).repeat()
    #         val_dataset = tf.data.Dataset.from_tensor_slices((X_train[:val_size], y_train[:val_size])).batch(
    #             32).repeat()
    #
    #         # Calculate steps per epoch
    #         steps_per_epoch = max(train_size // 32, 1)  # Ensure at least 1 step
    #         validation_steps = max(val_size // 32, 1)  # Ensure at least 1 step
    #
    #         self.fit(train_dataset, validation_data=val_dataset, epochs=self.epochs, steps_per_epoch=steps_per_epoch,
    #                  validation_steps=validation_steps, callbacks=[early_stopping])
    #
    #     model_weights = self.get_weights()
    #     return model_weights

    # def evaluate_model(self, test_data):
    #     evaluation_metrics = {}
    #     for ticker, (X_test, y_test) in test_data.items():
    #         predictions = self.predict(X_test)
    #         metrics = self.calculate_evaluation_metrics(y_test, predictions)
    #
    #         # Calculate the current loss
    #         loss = self.evaluate(X_test, y_test, verbose=1)
    #         logger.info(f'Evaluation loss for {ticker}: {loss}')
    #
    #         evaluation_metrics[ticker] = metrics
    #     return evaluation_metrics

    # def plot_evaluation(self, X_test, y_test, ticker, dates, scaler):
    #     logger.debug("Plotting global evaluation")
    #     predictions = self.predict(X_test)
    #
    #     # Log the shape of predictions
    #     logger.debug(f"Shape of predictions: {predictions.shape}")
    #
    #     # Extracting only the closing and opening prices for inverse transformation
    #     closing_opening_test = np.zeros((y_test.shape[0], 5))
    #     closing_opening_pred = np.zeros((predictions.shape[0], 5))
    #     closing_opening_test[:, :2] = y_test
    #     closing_opening_pred[:, :2] = predictions
    #
    #     # Inverse transform
    #     y_test_denorm = scaler.inverse_transform(closing_opening_test)[:, :2]
    #     predictions_denorm = scaler.inverse_transform(closing_opening_pred)[:, :2]
    #
    #     # Log the shape and values after inverse transformation
    #     logger.debug(f"Shape of y_test_denorm: {y_test_denorm.shape}")
    #     logger.debug(f"Values of y_test_denorm: {y_test_denorm}")
    #     logger.debug(f"Shape of predictions_denorm: {predictions_denorm.shape}")
    #     logger.debug(f"Values of predictions_denorm: {predictions_denorm}")
    #
    #     # Plotting
    #     plt.figure(figsize=(14, 7))
    #     plt.plot(dates, y_test_denorm[:, 0], color='blue', label='Actual Closing Price')
    #     plt.plot(dates, predictions_denorm[:, 0], color='red', linestyle='--', label='Predicted Closing Price')
    #     plt.plot(dates, y_test_denorm[:, 1], color='green', label='Actual Opening Price')
    #     plt.plot(dates, predictions_denorm[:, 1], color='orange', linestyle='--', label='Predicted Opening Price')
    #     plt.title(f'Stock Price Prediction for {ticker}')
    #     plt.xlabel('Date')
    #     plt.ylabel('Price')
    #     plt.legend()
    #
    #     # Format the x-axis to show only months and years
    #     plt.gca().xaxis.set_major_locator(mdates.MonthLocator())
    #     plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
    #
    #     plt.grid(True)
    #     plt.tight_layout()
    #     logger.debug("Plotting global evaluation END ")
    #     return plt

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
            plt.title(f'Stock Price Prediction for {ticker}')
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
