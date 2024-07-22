
import numpy as np
import tensorflow as tf
from matplotlib import pyplot as plt
import matplotlib.dates as mdates
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from tensorflow.keras import layers
import logging
import src.logging_config

src.logging_config.setup_logging()
logger = logging.getLogger('LSTMModel')


class LSTMModel(tf.keras.Model):
    def __init__(self, input_size, hidden_size, num_layers, output_size):
        super(LSTMModel, self).__init__()
        self.lstm_layers = [layers.LSTM(hidden_size, return_sequences=True, stateful=False) for _ in
                            range(num_layers - 1)]
        self.lstm_layers.append(layers.LSTM(hidden_size, stateful=False))
        self.dense = layers.Dense(output_size)

    def call(self, x):
        for lstm in self.lstm_layers:
            x = lstm(x)
        x = self.dense(x)
        return x

    def train_model(self, train_data, optimizer, criterion, epochs):
        self.compile(optimizer=optimizer, loss=criterion)

        for ticker, (X_train, y_train) in train_data.items():
            train_dataset = tf.data.Dataset.from_tensor_slices((X_train, y_train)).batch(90)

            for epoch in range(epochs):
                for step, (x_batch_train, y_batch_train) in enumerate(train_dataset):
                    with tf.GradientTape() as tape:
                        logits = self(x_batch_train, training=True)
                        loss_value = criterion(y_batch_train, logits)

                    grads = tape.gradient(loss_value, self.trainable_weights)
                    optimizer.apply_gradients(zip(grads, self.trainable_weights))

                    if step % 100 == 0:
                        logger.info(f"Training loss (for one batch) at step {step}: {loss_value:.4f}")
                        logger.info(f"Seen so far: {(step + 1) * 16} samples")
        model_weights = self.get_weights()
        return model_weights

    def calculate_evaluation_metrics(self, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_true, y_pred)
        return {'mae': mae, 'mse': mse, 'rmse': rmse, 'r2': r2}

    def evaluate_model(self, test_data):
        evaluation_metrics = {}
        for ticker, (X_test, y_test) in test_data.items():
            test_dataset = tf.data.Dataset.from_tensor_slices((X_test, y_test)).batch(16)
            results = self.evaluate(test_dataset, verbose=0)
            predictions = self.predict(X_test)

            metrics = self.calculate_evaluation_metrics(y_test, predictions)

            logger.info(f"Test loss for {ticker}: {results}")
            logger.info(
                f"Evaluation metrics for {ticker}: MAE={metrics['mae']}, MSE={metrics['mse']}, RMSE={metrics['rmse']}, R2={metrics['r2']}")

            evaluation_metrics[ticker] = {
                'loss': results,
                'mae': metrics['mae'],
                'mse': metrics['mse'],
                'rmse': metrics['rmse'],
                'r2': metrics['r2']
            }
        return evaluation_metrics

    def plot_evaluation(self, X_test, y_test, ticker, dates, scaler):
        predictions = self.predict(X_test)

        # Extracting only the closing and opening prices for inverse transformation
        closing_opening_test = np.zeros((y_test.shape[0], 5))
        closing_opening_pred = np.zeros((predictions.shape[0], 5))
        closing_opening_test[:, :2] = y_test
        closing_opening_pred[:, :2] = predictions

        # Inverse transform
        y_test_denorm = scaler.inverse_transform(closing_opening_test)[:, :2]
        predictions_denorm = scaler.inverse_transform(closing_opening_pred)[:, :2]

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

        # Format the x-axis to show only years
        plt.gca().xaxis.set_major_locator(mdates.YearLocator())
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

        plt.grid(True)
        return plt

    # def save_plot_to_base64(self, plot):
    #     buf = BytesIO()
    #     plot.savefig(buf, format='png')
    #     buf.seek(0)
    #     image_base64 = base64.b64encode(buf.read()).decode('utf-8')
    #     buf.close()
    #     return image_base64