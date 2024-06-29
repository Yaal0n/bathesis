class StockDataInsertionException(Exception):
    """Exception raised for errors when inserting stock data into distribution server for a specific ticker."""
    def __init__(self, message):
        self.message = message
        super().__init__(self.message)

