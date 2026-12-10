"""HTTP helpers shared by the JSON API routes."""

from pydantic import BaseModel
from starlette.requests import Request
from starlette.responses import JSONResponse

from crtm_bot.telegram.context import BotData, CustomApplication


class ApiError(Exception):
    """Error that API handlers raise to produce a JSON error response.

    Attributes:
        status: HTTP status code returned to the client.
        code: Machine-readable error code.
        detail: Human-readable description of the error.
    """

    def __init__(self, status: int, code: str, detail: str) -> None:
        """Store the HTTP status, error code and description.

        Args:
            status: HTTP status code returned to the client.
            code: Machine-readable error code.
            detail: Human-readable description of the error.
        """
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail


def json_ok(model: BaseModel, status: int = 200) -> JSONResponse:
    """Serialize a Pydantic model into a JSON response.

    Args:
        model: Model whose fields are serialized using their aliases.
        status: HTTP status code of the response.

    Returns:
        A JSON response containing the serialized model.
    """
    return JSONResponse(
        model.model_dump(mode="json", by_alias=True),
        status_code=status,
    )


async def api_error_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    """Convert an ApiError into a JSON error response.

    Registered as an exception handler for ApiError in the Starlette app.

    Args:
        _request: Incoming HTTP request, unused.
        exc: Exception raised by a handler, expected to be an ApiError.

    Returns:
        A JSON response with the error code and detail and the status
        of the ApiError.

    Raises:
        TypeError: If 'exc' is not an ApiError.
    """
    if not isinstance(exc, ApiError):
        msg = f"Unsupported exception type: {type(exc).__name__}"
        raise TypeError(msg) from exc
    return JSONResponse(
        {"error": exc.code, "detail": exc.detail},
        status_code=exc.status,
    )


def ptb_of(request: Request) -> CustomApplication:
    """Return the Telegram application stored in the app state.

    Args:
        request: Incoming HTTP request.

    Returns:
        The Telegram application attached to the Starlette app.
    """
    ptb: CustomApplication = request.app.state.ptb
    return ptb


def bot_data_of(request: Request) -> BotData:
    """Return the shared bot data of the Telegram application.

    Args:
        request: Incoming HTTP request.

    Returns:
        The bot data dictionary shared by the Telegram handlers.
    """
    return ptb_of(request).bot_data
