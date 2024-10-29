from abc import ABC, abstractmethod

import numpy as np
import tensorflow as tf
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import logging
import src.logging_config

src.logging_config.setup_logging()
logger = logging.getLogger('MLModel')

class MLModel(ABC):
    def calculate_evaluation_metrics(self, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_true, y_pred)
        return {'mae': mae, 'mse': mse, 'rmse': rmse, 'r2': r2}

    def train_model(self, train_data):
        self.compile(optimizer=self.optimizer, loss=self.criterion)

        early_stopping = tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)

        for ticker, (X_train, y_train) in train_data.items():
            # Split the data into training and validation sets
            validation_split = 0.2
            train_size = int(len(X_train) * (1 - validation_split))
            val_size = len(X_train) - train_size

            # Ensure datasets are repeated indefinitely
            train_dataset = tf.data.Dataset.from_tensor_slices((X_train[:train_size], y_train[:train_size])).batch(
                32).repeat()
            val_dataset = tf.data.Dataset.from_tensor_slices((X_train[train_size:], y_train[train_size:])).batch(
                32).repeat()

            # Calculate steps per epoch
            steps_per_epoch = max(train_size // 32, 1)  # Ensure at least 1 step
            validation_steps = max(val_size // 32, 1)  # Ensure at least 1 step

            self.fit(train_dataset, validation_data=val_dataset, epochs=self.epochs, steps_per_epoch=steps_per_epoch,
                     validation_steps=validation_steps, callbacks=[early_stopping])

        model_weights = self.get_weights()
        return model_weights

    def evaluate_model(self, test_data):
        self.compile(optimizer=self.optimizer, loss=self.criterion)
        evaluation_metrics = {}
        for ticker, (X_test, y_test) in test_data.items():
            predictions = self.predict(X_test)
            metrics = self.calculate_evaluation_metrics(y_test, predictions)

            # Calculate the current loss
            loss = self.evaluate(X_test, y_test, verbose=1)
            logger.info(f'Evaluation loss for {ticker}: {loss}')

            evaluation_metrics[ticker] = metrics
        return evaluation_metrics

    # @abstractmethod
    # def evaluate_model(self, test_data):
    #     pass

    @abstractmethod
    def plot_evaluation(self, X_test, y_test, ticker, dates, scaler):
        pass