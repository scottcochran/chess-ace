class AceError(Exception):
    """A problem to show to the user, with the HTTP status to send."""

    def __init__(self, message: str, status: int = 422) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
