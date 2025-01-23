from abc import ABC, abstractmethod

import numpy as np
import tensorflow as tf
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import logging
import src.logging_config

src.logging_config.setup_logging()
logger = logging.getLogger('MLModel')


class MLModel(ABC):
    def calculate_evaluation_metrics(self, y_true, y_pred, scaler):
        y_true_denorm = scaler.inverse_transform(y_true)
        y_pred_denorm = scaler.inverse_transform(y_pred)

        mae = mean_absolute_error(y_true_denorm, y_pred_denorm)
        mse = mean_squared_error(y_true_denorm, y_pred_denorm)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_true_denorm, y_pred_denorm)

        return {'mae': mae, 'rmse': rmse, 'r2': r2}

    def train_model(self, train_data):
        self.compile(optimizer=self.optimizer, loss=self.criterion)

        early_stopping = tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=20, restore_best_weights=True)

        for ticker, (X_train, y_train) in train_data.items():
            validation_split = 0.2
            train_size = int(len(X_train) * (1 - validation_split))
            val_size = len(X_train) - train_size

            train_dataset = tf.data.Dataset.from_tensor_slices((X_train[:train_size], y_train[:train_size])).batch(
                32).repeat()
            val_dataset = tf.data.Dataset.from_tensor_slices((X_train[train_size:], y_train[train_size:])).batch(
                32).repeat()

            steps_per_epoch = max(train_size // 32, 1)
            validation_steps = max(val_size // 32, 1)

            self.fit(train_dataset, validation_data=val_dataset, epochs=self.epochs, steps_per_epoch=steps_per_epoch,
                     validation_steps=validation_steps, callbacks=[early_stopping])

        model_weights = self.get_weights()
        return model_weights

    def evaluate_model(self, test_data, scaler):
        self.compile(optimizer=self.optimizer, loss=self.criterion)
        evaluation_metrics = {}

        for ticker, (X_test, y_test) in test_data.items():
            predictions = self.predict(X_test)
            metrics = self.calculate_evaluation_metrics(y_test, predictions, scaler)

            loss = self.evaluate(X_test, y_test, verbose=1)
            logger.info(f'Evaluation loss for {ticker}: {loss}')

            evaluation_metrics[ticker] = metrics
        return evaluation_metrics

    @abstractmethod
    def plot_evaluation(self, X_test, y_test, ticker, dates, scaler):
        pass
