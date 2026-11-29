import numpy as np
from sklearn.linear_model import LinearRegression


class StockPredictionModel:

    def __init__(self):
        self.model = LinearRegression()
        self.is_trained = False

    def train(self, stock_prices):

        prices = np.array(stock_prices, dtype=float)

        if len(prices) < 2:
            raise ValueError("At least 2 stock prices are required.")

        if not np.all(np.isfinite(prices)):
            raise ValueError("Stock prices must be valid numbers.")

        days = np.arange(len(prices)).reshape(-1, 1)

        self.model.fit(days, prices)

        self.is_trained = True

    def predict(self, day):

        if not self.is_trained:
            raise ValueError("Model is not trained yet.")

        if day < 0:
            raise ValueError("Day must be zero or greater.")

        future_day = np.array([[day]])

        prediction = self.model.predict(future_day)

        return float(prediction[0])
