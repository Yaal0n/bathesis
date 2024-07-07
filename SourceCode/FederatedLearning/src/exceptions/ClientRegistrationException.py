class ClientRegistrationException(Exception):
    """Exception raised for errors when registering client to server."""
    def __init__(self, message):
        self.message = message
        super().__init__(self.message)