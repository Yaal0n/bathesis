import base64
from io import BytesIO

import numpy as np
from matplotlib import pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import matplotlib.dates as mdates

class LinearRegressionModel:
    def __init__(self):
        self.model = LinearRegression()

    def train_model(self, train_data):
        for ticker, (X_train, y_train) in train_data.items():
            self.model.fit(X_train, y_train)
        model_weights = self.model.coef_
        return model_weights

    def evaluate_model(self, test_data):
        evaluation_metrics = {}
        for ticker, (X_test, y_test) in test_data.items():
            predictions = self.model.predict(X_test)
            metrics = self.calculate_evaluation_metrics(y_test, predictions)
            evaluation_metrics[ticker] = metrics
        return evaluation_metrics

    def calculate_evaluation_metrics(self, y_true, y_pred):
        mae = mean_absolute_error(y_true, y_pred)
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_true, y_pred)
        return {'mae': mae, 'mse': mse, 'rmse': rmse, 'r2': r2}

    def predict_model(self, X):
        predictions = self.model.predict(X)
        return predictions

    def plot_evaluation(self, X_test, y_test, ticker, dates, scaler):
        predictions = self.predict_model(X_test)

        # Inverse transform
        y_test_denorm = scaler.inverse_transform(y_test)
        predictions_denorm = scaler.inverse_transform(predictions)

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

    def save_plot_to_base64(self, plot):
        buf = BytesIO()
        plot.savefig(buf, format='png')
        buf.seek(0)
        image_base64 = base64.b64encode(buf.read()).decode('utf-8')
        buf.close()
        return image_base64