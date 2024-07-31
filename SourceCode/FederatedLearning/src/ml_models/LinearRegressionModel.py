import numpy as np
from keras import Sequential, Input
from keras.src.layers import Dense
from matplotlib import pyplot as plt
import tensorflow as tf

import logging
import src.logging_config
import matplotlib.dates as mdates

from src.ml_models.MLModel import MLModel

src.logging_config.setup_logging()
logger = logging.getLogger('LinearRegressionModel')


class LinearRegressionModel(tf.keras.Model, MLModel):
    def __init__(self, input_size, output_size, learning_rate, epochs):
        super(LinearRegressionModel, self).__init__()
        self.model = Sequential([
            Input(shape=(input_size,)),
            Dense(output_size)
        ])
        self.criterion = tf.keras.losses.MeanSquaredError()
        self.optimizer = tf.keras.optimizers.Adam(learning_rate=learning_rate)
        self.epochs = epochs
        # Initialize model with dummy data
        dummy_input = np.random.rand(1, input_size)
        self(dummy_input)  # Build the model by calling it with dummy input

    def call(self, inputs):
        return self.model(inputs)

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

    # def train_model(self, train_data):
    #     self.compile(optimizer=self.optimizer, loss=self.criterion)
    #
    #     early_stopping = tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
    #
    #     for ticker, (X_train, y_train) in train_data.items():
    #         # Split the data into training and validation sets
    #         validation_split = 0.2
    #         train_size = int(len(X_train) * (1 - validation_split))
    #         val_size = len(X_train) - train_size
    #
    #         # Ensure datasets are repeated indefinitely
    #         train_dataset = tf.data.Dataset.from_tensor_slices((X_train[:train_size], y_train[:train_size])).batch(
    #             32).repeat()
    #         val_dataset = tf.data.Dataset.from_tensor_slices((X_train[train_size:], y_train[train_size:])).batch(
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



    def plot_evaluation(self, X_test, y_test, ticker, dates, scaler):
        # predictions = self.predict_model(X_test)
        predictions = self.predict(X_test)
        logger.debug("X_TEST FOR PREDICTIONS SHAPE: %s", X_test.shape)
        logger.debug("Y_TEST FOR PREDICTIONS SHAPE: %s", y_test.shape)
        logger.debug("PREDICTIONS FOR PREDICTIONS SHAPE: %s", predictions.shape)

        full_y_test_array = np.zeros((y_test.shape[0], 2))
        full_predictions_array = np.zeros((predictions.shape[0], 2))

        # Populate the arrays with y_test and predictions
        full_y_test_array[:, :2] = y_test
        full_predictions_array[:, :2] = predictions

        # Perform inverse transform on the 2-feature arrays
        y_test_denorm = scaler.inverse_transform(full_y_test_array)
        predictions_denorm = scaler.inverse_transform(full_predictions_array)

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
        return plt
