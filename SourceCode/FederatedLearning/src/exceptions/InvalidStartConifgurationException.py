class InvalidStartConfigurationException(Exception):
    """Exception raised for errors when parsing start configuration parameters."""
    def __init__(self, message):
        self.message = message
        super().__init__(self.message)