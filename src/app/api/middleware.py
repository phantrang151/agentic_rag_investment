from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from app.api.errors import unexpected_error_response
from app.core.context import RequestContext, bind_context
from app.core.ids import new_request_id, parse_request_id
from app.core.observability import observability

REQUEST_ID_HEADER = "X-Request-ID"


# get the request id from the request header,
# if not present generate a new one and set it in the response header
# bind the request id to the request context
# so that it can be accessed in the request handlers
# call_next is of type Callable
# it is a function that takes a Request and returns sth you can await to get a Response
async def request_id_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    header = request.headers.get(REQUEST_ID_HEADER)
    request_id = parse_request_id(header) or new_request_id()

    with (
        bind_context(RequestContext(request_id=request_id)),
        observability.measure(f"{request.method} {request.url.path}") as measurement,
    ):
        try:
            response = await call_next(request)
        except Exception as error:
            response = unexpected_error_response(error)
        measurement.result = str(response.status_code)

    response.headers[REQUEST_ID_HEADER] = str(request_id)
    return response
