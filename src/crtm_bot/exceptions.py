class ApiTokenRenewError(Exception):
    """Raised when renewing the API token renewal fails."""

    def __init__(self, message: str = "Failed to renew API token") -> None:
        super().__init__(message)
